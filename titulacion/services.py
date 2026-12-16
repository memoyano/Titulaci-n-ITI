"""
Capa de lógica de negocio de SIGET-ITI.

Aquí viven las operaciones que cambian datos del proceso
de titulación. Las vistas solo validan la entrada, verifican
permisos y llaman a estos servicios.

Cada servicio:
- se ejecuta dentro de una transacción,
- vuelve a leer los registros desde la base de datos,
- lanza ValidationError cuando una regla no se cumple.
"""

import calendar
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from titulacion.models import (
    ActaFirmada,
    ActaGrado,
    AsignacionTutor,
    Convocatoria,
    Estudiante,
    Expediente,
    HistorialExpediente,
    PerfilDocente,
    VerificacionAptitud,
)
from titulacion.notificaciones import (
    notificar_cambio,
    notificar_credenciales,
    notificar_credenciales_docente,
)


# ==========================================
# CONVOCATORIAS
# ==========================================

def crear_convocatoria(convocatoria):

    # Toda convocatoria nueva nace cerrada
    # hasta que Titulación la habilite.
    convocatoria.activa = False
    convocatoria.save()

    return convocatoria


@transaction.atomic
def alternar_convocatoria(convocatoria):

    convocatoria = Convocatoria.objects.select_for_update().get(
        pk=convocatoria.pk
    )

    convocatoria.activa = not convocatoria.activa
    convocatoria.save(update_fields=["activa"])

    return convocatoria


def convocatorias_disponibles(estudiante):

    hoy = timezone.localdate()

    return Convocatoria.objects.filter(
        activa=True,
        fecha_inicio__lte=hoy,
        fecha_fin__gte=hoy,
    ).exclude(
        expedientes__estudiante=estudiante
    ).order_by("-fecha_inicio")


# ==========================================
# ETAPA 1: REGISTRO DEL ESTUDIANTE
# ==========================================

def hay_convocatoria_vigente():

    hoy = timezone.localdate()

    return Convocatoria.objects.filter(
        activa=True,
        fecha_inicio__lte=hoy,
        fecha_fin__gte=hoy,
    ).exists()


def cedula_valida(cedula):
    """Valida una cédula ecuatoriana: 10 dígitos, provincia
    01-24 (o 30 para registros en el exterior), tercer dígito
    menor a 6 y dígito verificador por módulo 10."""

    if len(cedula) != 10 or not cedula.isdigit():
        return False

    provincia = int(cedula[:2])

    if not (1 <= provincia <= 24 or provincia == 30) or int(cedula[2]) >= 6:
        return False

    suma = 0

    for posicion, digito in enumerate(cedula[:9]):
        valor = int(digito) * (2 if posicion % 2 == 0 else 1)
        suma += valor - 9 if valor > 9 else valor

    return (10 - suma % 10) % 10 == int(cedula[9])


@transaction.atomic
def registrar_estudiante(datos, url_ingreso=""):
    """El estudiante se registra en la convocatoria vigente.
    Su usuario y su contraseña temporal son su número de
    identificación; debe cambiar la contraseña al ingresar."""

    if not hay_convocatoria_vigente():
        raise ValidationError(
            "No hay una convocatoria de titulación abierta."
        )

    identificacion = datos["cedula"].strip().upper()

    if (
        datos["tipo_identificacion"] == "CEDULA"
        and not cedula_valida(identificacion)
    ):
        raise ValidationError("El número de cédula no es válido.")

    if (
        Estudiante.objects.filter(cedula=identificacion).exists()
        or User.objects.filter(username=identificacion).exists()
    ):
        raise ValidationError(
            "Ya existe una cuenta con este número de identificación. "
            "Ingresa con tu usuario o pide ayuda a la Unidad de Titulación."
        )

    usuario = User(
        username=identificacion,
        first_name=datos["nombres"].strip(),
        last_name=datos["apellidos"].strip(),
        email=datos["correo"],
        is_active=True,
    )
    usuario.set_password(identificacion)
    usuario.save()

    grupo, _ = Group.objects.get_or_create(name="ESTUDIANTE")
    usuario.groups.add(grupo)

    estudiante = Estudiante.objects.create(
        usuario=usuario,
        tipo_identificacion=datos["tipo_identificacion"],
        cedula=identificacion,
        nombres=usuario.first_name,
        apellidos=usuario.last_name,
        carrera=datos["carrera"].strip(),
        nivel=datos["nivel"],
        correo=datos["correo"],
        correo_institucional=datos.get("correo_institucional", ""),
        celular=datos.get("celular", "").strip(),
        debe_cambiar_clave=True,
    )

    notificar_credenciales(estudiante, url_ingreso)

    return estudiante


def perfil_con_clave_temporal(usuario):
    """Perfil (estudiante o docente) que todavía usa la contraseña
    temporal, o None si el usuario ya la cambió."""

    for relacion in ("perfil_estudiante", "perfil_docente"):

        perfil = getattr(usuario, relacion, None)

        if perfil is not None and perfil.debe_cambiar_clave:
            return perfil

    return None


def cambiar_clave_temporal(perfil):

    perfil.debe_cambiar_clave = False
    perfil.save(update_fields=["debe_cambiar_clave"])


# ==========================================
# EXPEDIENTES
# ==========================================

# Observación del historial cuando el PIG entra con su plan aprobado.
OBSERVACION_PLAN_PIG = "Plan aprobado en la asignatura Emprendimiento 1."


@transaction.atomic
def inscribir_estudiante(estudiante, convocatoria, modalidad, tema=""):
    """Etapa 2: el estudiante elige su opción de titulación.

    En el PIG el plan ya llega aprobado desde Emprendimiento 1:
    el estudiante escribe su tema y el expediente pasa de
    inmediato a PLAN_APROBADO. En el Complexivo el tema lo
    registra después el Coordinador (lo asigna el instituto)."""

    tema = (tema or "").strip()

    if modalidad == "PIG" and not tema:
        raise ValidationError(
            "Escribe el tema de tu plan aprobado en Emprendimiento 1."
        )

    # Volver a validar: la convocatoria pudo cerrarse
    # entre que se mostró el formulario y se envió.
    convocatoria = Convocatoria.objects.select_for_update().get(
        pk=convocatoria.pk
    )

    if not estudiante.puede_iniciar_titulacion:
        raise ValidationError(
            "La titulación se inicia desde tercer nivel; "
            f"estás matriculado en nivel {estudiante.nivel}."
        )

    hoy = timezone.localdate()

    if (
        not convocatoria.activa
        or convocatoria.fecha_inicio > hoy
        or convocatoria.fecha_fin < hoy
    ):
        raise ValidationError(
            "La convocatoria ya no está "
            "disponible para inscripciones."
        )

    if Expediente.objects.filter(
        estudiante=estudiante,
        convocatoria=convocatoria,
    ).exists():
        raise ValidationError(
            "Ya tienes una inscripción en esta convocatoria."
        )

    try:
        with transaction.atomic():
            expediente = Expediente.objects.create(
                estudiante=estudiante,
                convocatoria=convocatoria,
                modalidad=modalidad,
                estado="OPCION_SELECCIONADA",
                observaciones="",
            )

    except IntegrityError:
        raise ValidationError(
            "Ya existe una inscripción para esta convocatoria."
        )

    notificar_cambio(
        HistorialExpediente.objects.create(
            expediente=expediente,
            estado_anterior="",
            estado_nuevo="OPCION_SELECCIONADA",
            usuario=estudiante.usuario,
            observacion="Selección de la opción de titulación.",
        )
    )

    if modalidad == "PIG":
        expediente.tema = tema
        expediente.save(update_fields=["tema"])

        cambiar_estado(
            expediente,
            "PLAN_APROBADO",
            usuario=estudiante.usuario,
            observacion=OBSERVACION_PLAN_PIG,
        )

    return expediente


def cambiar_estado(expediente, nuevo_estado, usuario=None, observacion=""):
    """Único punto por donde cambia el estado de un expediente:
    valida la transición, guarda el historial y programa
    el correo informativo para el estudiante."""

    cambio = expediente.cambiar_estado(
        nuevo_estado,
        usuario=usuario,
        observacion=observacion,
    )

    notificar_cambio(cambio)

    return cambio


def _bloquear(expediente):

    # Se lee desde la base de datos para validar
    # la transición contra el estado real guardado.
    return Expediente.objects.select_for_update().get(
        pk=expediente.pk
    )


@transaction.atomic
def registrar_tema(expediente, tema, usuario):
    """Etapa 3: el Coordinador registra el tema que el instituto
    asigna al Complexivo (el expediente pasa a PLAN_APROBADO), o
    corrige el tema ya registrado de cualquier expediente mientras
    el proceso no termine. El plan nunca se niega."""

    expediente = _bloquear(expediente)
    tema = (tema or "").strip()

    if not tema:
        raise ValidationError(
            "Debes registrar el tema del trabajo de titulación."
        )

    if expediente.finalizado:
        raise ValidationError(
            "El proceso de este expediente ya terminó; "
            "no se puede cambiar el tema."
        )

    if expediente.estado == "OPCION_SELECCIONADA":

        expediente.tema = tema
        expediente.save(update_fields=["tema"])

        cambiar_estado(
            expediente,
            "PLAN_APROBADO",
            usuario=usuario,
            observacion=(
                "Tema asignado por el instituto."
                if expediente.modalidad == "COMPLEXIVO"
                else OBSERVACION_PLAN_PIG
            ),
        )

        return expediente

    anterior = expediente.tema

    if anterior == tema:
        return expediente

    # Corrección: no cambia el estado; queda constancia en las
    # observaciones administrativas del expediente.
    quien = (usuario.get_full_name().strip() or usuario.username) if usuario else "el sistema"
    nota = (
        f"{timezone.localtime():%d/%m/%Y %H:%M} · Tema corregido por "
        f"{quien}. Antes: «{anterior or 'sin tema'}»."
    )

    expediente.tema = tema
    expediente.observaciones = (
        f"{expediente.observaciones}\n{nota}".strip()
    )
    expediente.save(update_fields=["tema", "observaciones"])

    return expediente


@transaction.atomic
def declarar_idoneidad(expediente, requisitos, usuario, observaciones=""):
    """Etapa 4: la Unidad de Titulación marca los requisitos.
    El estudiante es idóneo solo si cumple todos.

    requisitos: dict con los campos de VerificacionAptitud
    (los cinco checks y, opcionalmente, las horas)."""

    expediente = _bloquear(expediente)

    if expediente.estado != "PLAN_APROBADO":
        raise ValidationError(
            "La idoneidad solo se declara cuando el plan "
            "está aprobado y aún no se ha declarado."
        )

    if not expediente.tiene_acta_seleccion_firmada:
        raise ValidationError(
            "Falta el acta de selección firmada. El estudiante debe "
            "subirla antes de que se declare la idoneidad."
        )

    observaciones = (observaciones or "").strip()

    verificacion = VerificacionAptitud(
        expediente=expediente,
        observaciones=observaciones,
        verificado_por=usuario,
        **{
            campo: requisitos.get(campo)
            for campo in CAMPOS_APTITUD
            if campo in requisitos
        },
    )

    pendientes = verificacion.requisitos_pendientes

    if pendientes and not observaciones:
        raise ValidationError(
            "Indica qué requisito no cumple el estudiante."
        )

    verificacion.save()

    expediente.observaciones = observaciones
    expediente.save(update_fields=["observaciones"])

    # El resumen viaja en el historial y en el correo.
    resumen = (
        "Requisitos pendientes: " + "; ".join(pendientes) + "."
        if pendientes
        else "Cumple todos los requisitos."
    )

    cambiar_estado(
        expediente,
        "NO_IDONEO" if pendientes else "IDONEO",
        usuario=usuario,
        observacion=f"{resumen} {observaciones}".strip(),
    )

    return expediente


# ==========================================
# ACTAS FIRMADAS
# ==========================================

# Estados en los que el estudiante puede subir o reemplazar el acta de
# selección firmada: después de inscribirse y antes de la idoneidad.
ESTADOS_SUBIDA_ACTA_SELECCION = ["OPCION_SELECCIONADA", "PLAN_APROBADO"]


def validar_pdf(archivo):
    """Solo PDF, de hasta ACTA_FIRMADA_MAXIMO_MB. Se revisa el contenido,
    no solo la extensión."""

    if not archivo:
        raise ValidationError("Selecciona el PDF del acta firmada.")

    maximo = settings.ACTA_FIRMADA_MAXIMO_MB

    if not archivo.name.lower().endswith(".pdf"):
        raise ValidationError("El acta firmada debe subirse en formato PDF.")

    if archivo.size > maximo * 1024 * 1024:
        raise ValidationError(f"El archivo supera el máximo de {maximo} MB.")

    archivo.seek(0)
    cabecera = archivo.read(5)
    archivo.seek(0)

    if cabecera != b"%PDF-":
        raise ValidationError(
            "El archivo no es un PDF válido. Escanea el acta y guárdala como PDF."
        )


def puede_subir_acta_seleccion(expediente):
    return expediente.estado in ESTADOS_SUBIDA_ACTA_SELECCION


def puede_subir_acta_grado(expediente):
    return (
        expediente.estado == "GRADUADO"
        and ActaGrado.objects.filter(expediente=expediente).exists()
    )


@transaction.atomic
def subir_acta_firmada(expediente, tipo, archivo, usuario):
    """Guarda una nueva versión del acta firmada. Si ya había una, la
    nueva pasa a ser la vigente y la anterior queda en el historial."""

    expediente = _bloquear(expediente)

    if tipo == ActaFirmada.SELECCION:
        if not puede_subir_acta_seleccion(expediente):
            raise ValidationError(
                "El acta de selección firmada se sube antes de la "
                "declaración de idoneidad."
            )
    elif tipo == ActaFirmada.GRADO:
        if not puede_subir_acta_grado(expediente):
            raise ValidationError(
                "El acta de grado firmada se sube cuando el acta de "
                "grado ya está registrada."
            )
    else:
        raise ValidationError("Tipo de acta no válido.")

    validar_pdf(archivo)

    return ActaFirmada.objects.create(
        expediente=expediente,
        tipo=tipo,
        archivo=archivo,
        nombre_original=archivo.name[:255],
        subida_por=usuario,
    )


CAMPOS_APTITUD = [
    "malla_cumplida",
    "practicas_cumplidas",
    "horas_practicas",
    "vinculacion_cumplida",
    "horas_vinculacion",
    "idioma_a2",
    "sin_deudas",
]


# ==========================================
# TUTORES
# ==========================================

def validar_expediente_para_tutor(expediente):

    if (
        expediente.modalidad != "PIG"
        or expediente.estado != "IDONEO"
    ):
        raise ValidationError(
            "La gestión de tutor requiere un expediente PIG "
            "en estado IDÓNEO."
        )


def tiene_solicitud_tutor(expediente):

    return AsignacionTutor.objects.filter(
        expediente=expediente
    ).exists()


@transaction.atomic
def proponer_tutor(expediente, tutor, justificacion):

    expediente = Expediente.objects.select_for_update().get(
        pk=expediente.pk
    )

    validar_expediente_para_tutor(expediente)

    if tiene_solicitud_tutor(expediente):
        raise ValidationError(
            "Ya existe una solicitud para este expediente."
        )

    return AsignacionTutor.objects.create(
        expediente=expediente,
        tutor_propuesto=tutor,
        justificacion_propuesta=(
            (justificacion or "").strip() if tutor else ""
        ),
        estado="PENDIENTE" if tutor else "SIN_PROPUESTA",
        fecha_propuesta=timezone.now(),
    )


@transaction.atomic
def asignar_tutor(expediente, tutor, asignado_por, observaciones, fecha_limite):
    """Etapa 5 (PIG): la Unidad asigna el tutor y la fecha
    límite de entrega (por defecto, seis meses)."""

    expediente = Expediente.objects.select_for_update().get(
        pk=expediente.pk
    )

    _validar_fecha_futura(fecha_limite, "La fecha límite")

    registro, _ = (
        AsignacionTutor.objects
        .select_for_update()
        .get_or_create(
            expediente=expediente,
            defaults={"estado": "SIN_PROPUESTA"},
        )
    )

    if registro.estado == "ASIGNADO":
        raise ValidationError(
            "Este expediente ya tiene un tutor asignado."
        )

    validar_expediente_para_tutor(expediente)

    registro.tutor_asignado = tutor
    registro.asignado_por = asignado_por
    registro.fecha_asignacion = timezone.now()
    registro.justificacion = (observaciones or "").strip()
    registro.estado = "ASIGNADO"
    registro.save()

    expediente.fecha_limite = fecha_limite
    expediente.save(update_fields=["fecha_limite"])

    # Con tutor oficial, el proyecto
    # pasa a la etapa de desarrollo.
    cambiar_estado(
        expediente,
        "EN_DESARROLLO",
        usuario=asignado_por,
        observacion=(
            f"Tutor asignado: {_nombre(tutor)}. "
            f"Fecha límite de entrega: {fecha_limite:%d/%m/%Y}."
        ),
    )

    return registro


# ==========================================
# ETAPA 5: COMPLEXIVO
# ==========================================

@transaction.atomic
def registrar_nota_teorico(expediente, nota, usuario):
    """La Unidad registra la nota del examen teórico.
    1.ª oportunidad desde IDONEO, 2.ª desde SEGUNDA_OPORTUNIDAD."""

    expediente = _bloquear(expediente)
    nota = _validar_nota(nota)

    if expediente.modalidad != "COMPLEXIVO":
        raise ValidationError(
            "Solo el examen complexivo tiene componente teórico."
        )

    if expediente.estado == "IDONEO":
        oportunidad = "1.ª"
        si_reprueba = "SEGUNDA_OPORTUNIDAD"
    elif expediente.estado == "SEGUNDA_OPORTUNIDAD":
        oportunidad = "2.ª"
        si_reprueba = "REPROBADO"
    else:
        raise ValidationError(
            "La nota del teórico ya fue registrada."
        )

    expediente.nota_teorico = nota
    expediente.save(update_fields=["nota_teorico"])

    cambiar_estado(
        expediente,
        "TEORICO_APROBADO" if _aprueba(nota) else si_reprueba,
        usuario=usuario,
        observacion=f"Nota del examen teórico ({oportunidad} oportunidad): {nota}.",
    )

    return expediente


@transaction.atomic
def asignar_asesor(expediente, asesor, fecha_limite, usuario):
    """La Unidad asigna el asesor del componente práctico
    y la fecha de su exposición."""

    expediente = _bloquear(expediente)

    if expediente.estado != "TEORICO_APROBADO":
        raise ValidationError(
            "El asesor se asigna cuando el componente teórico "
            "está aprobado."
        )

    _validar_docente(asesor, "El asesor")
    _validar_fecha_futura(fecha_limite, "La fecha del componente práctico")

    expediente.asesor = asesor
    expediente.fecha_limite = fecha_limite
    expediente.save(update_fields=["asesor", "fecha_limite"])

    cambiar_estado(
        expediente,
        "ASESOR_ASIGNADO",
        usuario=usuario,
        observacion=(
            f"Asesor del componente práctico: {_nombre(asesor)}. "
            f"Fecha: {fecha_limite:%d/%m/%Y}."
        ),
    )

    return expediente


# ==========================================
# ETAPA 5: PRÓRROGAS DEL PIG
# ==========================================

MESES_PRORROGA = 3

SIGUIENTE_PRORROGA = {
    "EN_DESARROLLO": "PRORROGA_1",
    "PRORROGA_1": "PRORROGA_2",
}


def fecha_prorroga_sugerida(expediente):
    """Cada prórroga corre desde la fecha límite vigente."""

    if not expediente.fecha_limite:
        return None

    return sumar_meses(expediente.fecha_limite, MESES_PRORROGA)


@transaction.atomic
def registrar_prorroga(expediente, nueva_fecha, usuario, observacion=""):
    """El estudiante no entregó a tiempo y le quedan prórrogas:
    la Unidad registra la nueva fecha límite."""

    expediente = _bloquear(expediente)

    siguiente = SIGUIENTE_PRORROGA.get(expediente.estado)

    if expediente.modalidad != "PIG" or not siguiente:
        raise ValidationError(
            "El expediente no tiene prórrogas disponibles."
        )

    if expediente.fecha_limite and nueva_fecha <= expediente.fecha_limite:
        raise ValidationError(
            "La fecha de la prórroga debe ser posterior "
            f"a la fecha límite vigente ({expediente.fecha_limite:%d/%m/%Y})."
        )

    expediente.fecha_limite = nueva_fecha
    expediente.save(update_fields=["fecha_limite"])

    numero = 1 if siguiente == "PRORROGA_1" else 2

    cambiar_estado(
        expediente,
        siguiente,
        usuario=usuario,
        observacion=(
            f"Prórroga {numero}: nueva fecha límite "
            f"{nueva_fecha:%d/%m/%Y}. {(observacion or '').strip()}"
        ).strip(),
    )

    return expediente


OBSERVACION_SIN_PRORROGAS = (
    "No entregó el proyecto dentro del plazo ni de las dos "
    "prórrogas permitidas."
)


@transaction.atomic
def reprobar_por_plazo(expediente, usuario, observacion=""):
    """Venció la prórroga 2 sin entrega: la Unidad registra
    reprobado con una observación."""

    expediente = _bloquear(expediente)

    if expediente.estado != "PRORROGA_2":
        raise ValidationError(
            "Solo se reprueba por plazo cuando ya se usó la "
            "segunda prórroga."
        )

    cambiar_estado(
        expediente,
        "REPROBADO",
        usuario=usuario,
        observacion=(observacion or "").strip() or OBSERVACION_SIN_PRORROGAS,
    )

    return expediente


# ==========================================
# ETAPA 6: CALIFICACIONES DEL PIG
# ==========================================

@transaction.atomic
def registrar_nota_tutor(expediente, nota, usuario):
    """El tutor notifica que se cumplió la fecha y registra la
    nota final de su rúbrica; la Unidad recibe el aviso."""

    expediente = _bloquear(expediente)
    nota = _validar_nota(nota)

    if expediente.estado not in Expediente.PLAZO_PIG:
        raise ValidationError(
            "La nota del tutor ya fue registrada o el proyecto "
            "no está en desarrollo."
        )

    if expediente.fecha_limite and timezone.localdate() > expediente.fecha_limite:
        raise ValidationError(
            "La fecha límite de entrega venció "
            f"({expediente.fecha_limite:%d/%m/%Y}). La Unidad debe "
            "registrar una prórroga o el resultado."
        )

    expediente.nota_tutor = nota
    expediente.save(update_fields=["nota_tutor"])

    cambiar_estado(
        expediente,
        "APROBADO_TUTOR" if _aprueba(nota) else "REPROBADO",
        usuario=usuario,
        observacion=(
            "Entrega dentro de la fecha establecida. "
            f"Nota final del tutor: {nota}."
        ),
    )

    return expediente


@transaction.atomic
def asignar_lectores(expediente, especialista, metodologico, usuario):

    expediente = _bloquear(expediente)

    if expediente.estado != "APROBADO_TUTOR":
        raise ValidationError(
            "Los lectores se asignan cuando el tutor aprobó el proyecto."
        )

    _validar_docente(especialista, "El lector especialista")
    _validar_docente(metodologico, "El lector metodológico")

    if especialista == metodologico:
        raise ValidationError(
            "El lector especialista y el metodológico deben ser "
            "docentes distintos."
        )

    tutor = getattr(
        AsignacionTutor.objects.filter(expediente=expediente).first(),
        "tutor_asignado",
        None,
    )

    if tutor in (especialista, metodologico):
        raise ValidationError(
            "El tutor del proyecto no puede ser su lector."
        )

    expediente.lector_especialista = especialista
    expediente.lector_metodologico = metodologico
    expediente.save(
        update_fields=["lector_especialista", "lector_metodologico"]
    )

    cambiar_estado(
        expediente,
        "EN_LECTURA",
        usuario=usuario,
        observacion=(
            f"Lector especialista: {_nombre(especialista)}. "
            f"Lector metodológico: {_nombre(metodologico)}."
        ),
    )

    return expediente


@transaction.atomic
def registrar_nota_lector(expediente, nota, usuario):
    """Cada lector registra la nota final de su rúbrica. Cuando
    están las dos, el proyecto se aprueba si ambas son ≥ 7."""

    expediente = _bloquear(expediente)
    nota = _validar_nota(nota)

    if expediente.estado != "EN_LECTURA":
        raise ValidationError("El proyecto no está en revisión de lectores.")

    if usuario == expediente.lector_especialista:
        campo = "nota_lector_especialista"
    elif usuario == expediente.lector_metodologico:
        campo = "nota_lector_metodologico"
    else:
        raise ValidationError("No eres lector de este proyecto.")

    if getattr(expediente, campo) is not None:
        raise ValidationError("Ya registraste tu nota.")

    setattr(expediente, campo, nota)
    expediente.save(update_fields=[campo])

    especialista = expediente.nota_lector_especialista
    metodologico = expediente.nota_lector_metodologico

    if especialista is None or metodologico is None:
        return expediente

    cambiar_estado(
        expediente,
        (
            "APROBADO_LECTORES"
            if _aprueba(especialista) and _aprueba(metodologico)
            else "REPROBADO"
        ),
        usuario=usuario,
        observacion=(
            f"Nota del lector especialista: {especialista}. "
            f"Nota del lector metodológico: {metodologico}."
        ),
    )

    return expediente


# ==========================================
# ETAPA 7: TRIBUNAL Y FECHA DE DEFENSA
# ==========================================

@transaction.atomic
def registrar_tribunal(expediente, miembros, fecha_defensa, usuario):
    """PIG y complexivo se unen aquí: la Unidad registra el
    tribunal y la fecha de la defensa."""

    expediente = _bloquear(expediente)

    if expediente.estado not in ("APROBADO_LECTORES", "ASESOR_ASIGNADO"):
        raise ValidationError(
            "El tribunal se registra cuando el trabajo está listo "
            "para la defensa."
        )

    miembros = list(miembros)

    if not miembros:
        raise ValidationError("Selecciona al menos un miembro del tribunal.")

    for miembro in miembros:
        _validar_docente(miembro, "Cada miembro del tribunal")

    _validar_fecha_futura(fecha_defensa, "La fecha de defensa")

    expediente.fecha_defensa = fecha_defensa
    expediente.save(update_fields=["fecha_defensa"])
    expediente.tribunal.set(miembros)

    cambiar_estado(
        expediente,
        "DEFENSA_PROGRAMADA",
        usuario=usuario,
        observacion=(
            f"Fecha de defensa: {fecha_defensa:%d/%m/%Y}. Tribunal: "
            + ", ".join(_nombre(miembro) for miembro in miembros)
            + "."
        ),
    )

    return expediente


# ==========================================
# ETAPA 8: ACTA DE GRADO
# ==========================================

def calcular_nota_grado(nota_malla, nota_trabajo, nota_defensa):

    promedio = (nota_malla + nota_trabajo + nota_defensa) / 3

    return promedio.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@transaction.atomic
def registrar_acta_grado(expediente, nota_malla, nota_defensa, usuario):
    """En la fecha de defensa la Secretaría digita la nota de la
    malla y la de la defensa; la nota del trabajo ya está en el
    sistema. Se promedian las tres."""

    expediente = _bloquear(expediente)

    if expediente.estado != "DEFENSA_PROGRAMADA":
        raise ValidationError(
            "El acta se genera cuando la defensa está programada."
        )

    if expediente.fecha_defensa and timezone.localdate() < expediente.fecha_defensa:
        raise ValidationError(
            "El acta se registra en la fecha de defensa "
            f"({expediente.fecha_defensa:%d/%m/%Y})."
        )

    nota_malla = _validar_nota(nota_malla)
    nota_defensa = _validar_nota(nota_defensa)
    nota_trabajo = expediente.nota_trabajo

    if nota_trabajo is None:
        raise ValidationError(
            "Falta la nota del trabajo (teórico o tutor) en el expediente."
        )

    acta = ActaGrado.objects.create(
        expediente=expediente,
        nota_malla=nota_malla,
        nota_trabajo=nota_trabajo,
        nota_defensa=nota_defensa,
        nota_grado=calcular_nota_grado(nota_malla, nota_trabajo, nota_defensa),
        registrada_por=usuario,
    )

    cambiar_estado(
        expediente,
        "GRADUADO",
        usuario=usuario,
        observacion=f"Acta de grado registrada. Nota de grado: {acta.nota_grado}.",
    )

    return acta


# ==========================================
# VALIDACIONES COMUNES
# ==========================================

def _validar_nota(nota):

    try:
        nota = Decimal(str(nota)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError):
        raise ValidationError("La nota debe ser un número.")

    if not Decimal("0") <= nota <= Decimal("10"):
        raise ValidationError("La nota debe estar entre 0 y 10.")

    return nota


def _aprueba(nota):
    return nota >= Expediente.NOTA_MINIMA


def _validar_fecha_futura(fecha, nombre):

    if not fecha:
        raise ValidationError(f"{nombre} es obligatoria.")

    if fecha < timezone.localdate():
        raise ValidationError(f"{nombre} no puede estar en el pasado.")


def _validar_docente(usuario, nombre):

    if not usuario or not usuario.groups.filter(name="TUTOR").exists():
        raise ValidationError(f"{nombre} debe ser un docente registrado.")


def _nombre(usuario):
    return usuario.get_full_name().strip() or usuario.username


def sumar_meses(fecha, meses):
    """Suma meses a una fecha; si el día no existe en el mes
    destino (p. ej. 31 de abril), usa el último día del mes."""

    mes = fecha.month - 1 + meses
    anio = fecha.year + mes // 12
    mes = mes % 12 + 1

    return fecha.replace(
        year=anio,
        month=mes,
        day=min(fecha.day, calendar.monthrange(anio, mes)[1]),
    )


# ==========================================
# DOCENTES
# ==========================================

@transaction.atomic
@transaction.atomic
def registrar_docente(datos, url_ingreso=""):
    """Crea la cuenta del docente. Igual que el estudiante, su primera
    contraseña es su usuario, la recibe por correo y debe cambiarla
    al ingresar."""

    usuario = User(
        username=datos["username"],
        first_name=datos["first_name"],
        last_name=datos["last_name"],
        email=datos["email"],
        is_active=True,
    )
    usuario.set_password(datos["username"])
    usuario.save()

    grupo, _ = Group.objects.get_or_create(name="TUTOR")
    usuario.groups.add(grupo)

    perfil = PerfilDocente.objects.create(
        usuario=usuario,
        carrera=datos["carrera"],
        especialidad=datos["especialidad"],
        titulo_academico=datos["titulo_academico"],
        disponible=datos["disponible"],
        debe_cambiar_clave=True,
    )

    notificar_credenciales_docente(perfil, url_ingreso)

    return perfil


@transaction.atomic
def actualizar_docente(docente, datos):

    usuario = docente.usuario

    usuario.first_name = datos["first_name"]
    usuario.last_name = datos["last_name"]
    usuario.email = datos["email"]
    usuario.save(
        update_fields=["first_name", "last_name", "email"]
    )

    docente.carrera = datos["carrera"]
    docente.especialidad = datos["especialidad"]
    docente.titulo_academico = datos["titulo_academico"]
    docente.disponible = datos["disponible"]
    docente.save(
        update_fields=[
            "carrera",
            "especialidad",
            "titulo_academico",
            "disponible",
        ]
    )

    return docente
