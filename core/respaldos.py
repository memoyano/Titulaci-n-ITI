"""Respaldo y restauración de la base de SQL Server.

SQL Server escribe y lee los archivos .bak con su propia cuenta de
servicio (NT Service\\MSSQL$SQLEXPRESS), que no tiene permiso sobre
las carpetas del usuario. Por eso se usa una carpeta temporal en
"Documentos públicos": el respaldo se escribe ahí y de inmediato se
mueve a la carpeta "respaldos" del proyecto (y al restaurar, al revés).

Las actas firmadas en PDF no están dentro de la base: viven en la
carpeta "archivos" (MEDIA_ROOT). Cada respaldo guarda también un .zip
de esa carpeta con el mismo nombre que el .bak, y la restauración lo
usa si lo encuentra junto al .bak.
"""

import os
import shutil
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import CommandError

CARPETA_TEMPORAL = Path(
    os.environ.get("PUBLIC", r"C:\Users\Public")
) / "Documents" / "SIGET-ITI-temporal"

CARPETA_RESPALDOS = Path(
    os.environ.get("SIGET_RESPALDOS", settings.BASE_DIR / "respaldos")
)


def _datos_conexion():

    base = settings.DATABASES["default"]

    if base["ENGINE"] != "mssql":
        raise CommandError(
            "Los respaldos solo funcionan con SQL Server."
        )

    return base


def conectar_master():
    """Conexión a la base "master" en modo autocommit: BACKUP y
    RESTORE no pueden ejecutarse dentro de una transacción."""

    import pyodbc

    base = _datos_conexion()
    servidor = base["HOST"]

    if base.get("PORT"):
        servidor = f"{servidor},{base['PORT']}"

    partes = [
        f"DRIVER={{{base['OPTIONS']['driver']}}}",
        f"SERVER={servidor}",
        "DATABASE=master",
    ]

    if base.get("USER"):
        partes += [f"UID={base['USER']}", f"PWD={base['PASSWORD']}"]
    else:
        partes.append("Trusted_Connection=yes")

    return pyodbc.connect(";".join(partes), autocommit=True)


def _ejecutar(cursor, sql, *parametros):
    cursor.execute(sql, *parametros)
    # BACKUP/RESTORE devuelven mensajes de avance; hay que leerlos
    # todos para que la orden termine.
    while cursor.nextset():
        pass


def nombre_base():
    return _datos_conexion()["NAME"]


def base_existe(cursor, nombre):
    cursor.execute("SELECT DB_ID(?)", nombre)
    return cursor.fetchone()[0] is not None


def respaldar(conservar=30, prefijo="siget_iti"):
    """Crea respaldos/<prefijo>_AAAAMMDD_HHMMSS.bak y borra los más
    antiguos si hay más de "conservar" archivos con ese prefijo."""

    nombre = nombre_base()
    CARPETA_TEMPORAL.mkdir(parents=True, exist_ok=True)
    CARPETA_RESPALDOS.mkdir(parents=True, exist_ok=True)

    archivo = f"{prefijo}_{datetime.now():%Y%m%d_%H%M%S}.bak"
    temporal = CARPETA_TEMPORAL / archivo
    destino = CARPETA_RESPALDOS / archivo

    with conectar_master() as conexion:
        cursor = conexion.cursor()

        if not base_existe(cursor, nombre):
            raise CommandError(f"No existe la base de datos {nombre}.")

        # COPY_ONLY: no altera la cadena de respaldos de SQL Server.
        _ejecutar(
            cursor,
            f"BACKUP DATABASE [{nombre}] TO DISK = ? "
            "WITH INIT, COPY_ONLY, NAME = ?",
            str(temporal),
            f"SIGET-ITI {datetime.now():%d/%m/%Y %H:%M}",
        )

    shutil.move(str(temporal), str(destino))

    respaldar_archivos(destino)

    if conservar:
        antiguos = sorted(CARPETA_RESPALDOS.glob(f"{prefijo}_*.bak"))
        for viejo in antiguos[:-conservar]:
            viejo.unlink()
            viejo.with_suffix(".zip").unlink(missing_ok=True)

    return destino


def zip_de(respaldo):
    """Ruta del .zip de archivos que acompaña a un .bak."""

    return Path(respaldo).with_suffix(".zip")


def respaldar_archivos(respaldo):
    """Comprime la carpeta de actas firmadas junto al .bak.
    Devuelve la ruta del .zip, o None si no hay archivos."""

    carpeta = Path(settings.MEDIA_ROOT)

    if not carpeta.is_dir() or not any(carpeta.rglob("*")):
        return None

    base = str(zip_de(respaldo).with_suffix(""))
    return Path(shutil.make_archive(base, "zip", root_dir=carpeta))


def restaurar_archivos(respaldo):
    """Reemplaza la carpeta de actas firmadas con el .zip que acompaña
    al .bak. Si el respaldo no trae .zip, no toca los archivos."""

    archivo_zip = zip_de(respaldo)

    if not archivo_zip.is_file():
        return False

    carpeta = Path(settings.MEDIA_ROOT)

    if carpeta.exists():
        shutil.rmtree(carpeta)

    carpeta.mkdir(parents=True, exist_ok=True)
    shutil.unpack_archive(str(archivo_zip), str(carpeta), "zip")

    return True


def restaurar(archivo):
    """Reemplaza la base actual con el contenido de "archivo".

    Antes guarda un respaldo de seguridad de la base actual (si
    existe). Los archivos de datos se ubican en la carpeta de datos
    de este SQL Server, aunque el .bak venga de otra computadora."""

    archivo = Path(archivo)

    if not archivo.is_file():
        raise CommandError(f"No se encontró el archivo {archivo}.")

    nombre = nombre_base()
    seguridad = None

    with conectar_master() as conexion:
        cursor = conexion.cursor()
        existe = base_existe(cursor, nombre)

    if existe:
        seguridad = respaldar(conservar=0, prefijo="antes_de_restaurar")

    CARPETA_TEMPORAL.mkdir(parents=True, exist_ok=True)
    temporal = CARPETA_TEMPORAL / "restaurar.bak"
    shutil.copy(str(archivo), str(temporal))

    try:
        with conectar_master() as conexion:
            cursor = conexion.cursor()

            cursor.execute(
                "SELECT CAST(SERVERPROPERTY('InstanceDefaultDataPath') "
                "AS nvarchar(400))"
            )
            carpeta_datos = cursor.fetchone()[0]

            cursor.execute("RESTORE FILELISTONLY FROM DISK = ?", str(temporal))
            archivos = [(fila[0], fila[2]) for fila in cursor.fetchall()]
            while cursor.nextset():
                pass

            movimientos = []
            parametros = []
            for logico, tipo in archivos:
                extension = "_log.ldf" if tipo == "L" else ".mdf"
                movimientos.append("MOVE ? TO ?")
                parametros += [
                    logico,
                    os.path.join(carpeta_datos, f"{nombre}{extension}"),
                ]

            if existe:
                # Desconecta a quien esté usando la base.
                _ejecutar(
                    cursor,
                    f"ALTER DATABASE [{nombre}] "
                    "SET SINGLE_USER WITH ROLLBACK IMMEDIATE",
                )

            try:
                _ejecutar(
                    cursor,
                    f"RESTORE DATABASE [{nombre}] FROM DISK = ? "
                    f"WITH REPLACE, {', '.join(movimientos)}",
                    str(temporal),
                    *parametros,
                )
            finally:
                if base_existe(cursor, nombre):
                    _ejecutar(
                        cursor,
                        f"ALTER DATABASE [{nombre}] SET MULTI_USER",
                    )
    finally:
        temporal.unlink(missing_ok=True)

    # La base ya quedó restaurada; ahora las actas firmadas.
    # (El respaldo de seguridad ya guardó las actuales en su .zip.)
    restaurar_archivos(archivo)

    return seguridad
