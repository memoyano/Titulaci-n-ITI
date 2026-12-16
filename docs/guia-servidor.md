# Guía de instalación del servidor SIGET-ITI

**Versión:** 1.0 · **Fecha:** 11/12/2026 · **Responsable:** Equipo de desarrollo

## 1. Objetivo

Dejar SIGET-ITI instalado en **una sola computadora** (el servidor), con **una sola base de datos**, para que los demás equipos de la red local (computadoras, tabletas y celulares) lo usen desde el navegador sin instalar nada.

```
   [Computadora servidor]  Python + SQL Server Express + SIGET-ITI + base siget_iti
          │  red local (Wi-Fi o cable)
   ┌──────┼───────────┐
 laptop   otra PC   celular / tableta   →  solo abren http://IP-del-servidor:8000
```

## 2. Qué incluye

Todo está en la carpeta `servidor` del proyecto:

| Archivo | Para qué sirve | Cuándo se usa |
| --- | --- | --- |
| `Instalar servidor.bat` | Prepara la computadora como servidor | Una vez |
| `Abrir firewall (administrador).bat` | Permite que entren otros equipos de la red | Una vez (pide permiso de administrador) |
| `Respaldar base.bat` | Guarda una copia `.bak` de la base | En la computadora de origen, para llevar los datos; en el servidor, cuando quiera |
| `Restaurar base.bat` | Reemplaza la base con un `.bak` | Al pasar datos de otra computadora |
| `Actualizar servidor.bat` | Baja la última versión de GitHub y la aplica | Cada vez que haya cambios en el código |

Además, el instalador crea dos **tareas de Windows**:

- **SIGET-ITI servidor:** inicia la aplicación cuando el usuario entra a Windows. Funciona en segundo plano, sin ventana.
- **SIGET-ITI respaldo diario:** guarda un respaldo todos los días a las 21:00. Si la computadora estaba apagada, lo hace al encenderla. Se conservan los 30 más recientes.

## 3. Requisitos de la computadora servidor

- Windows 10 u 11, encendida mientras se use la aplicación y conectada a la misma red que los demás equipos.
- Un usuario de Windows que se quede con la sesión iniciada. La aplicación arranca cuando ese usuario entra a Windows.
- Programas (el instalador revisa cada uno y, si falta alguno, muestra el enlace oficial de descarga):

| Programa | Detalle |
| --- | --- |
| Python 3.12 | Al instalar, marcar «Add python.exe to PATH» |
| SQL Server Express | Instalación «Básica»; crea la instancia `SQLEXPRESS` |
| ODBC Driver 17 for SQL Server | Versión x64 |
| Git | Para descargar el proyecto y actualizarlo |

## 4. Paso a paso

### Paso 1. Respaldar la base que tiene los datos buenos

En la computadora que tiene la información que quiere conservar:

1. Abra la carpeta del proyecto → `servidor`.
2. Doble clic en **Respaldar base.bat**.
3. Se crea un archivo `siget_iti_AAAAMMDD_HHMMSS.bak` en la carpeta `respaldos` del proyecto. Si ya hay actas firmadas subidas, se crea también `siget_iti_AAAAMMDD_HHMMSS.zip` con los PDF.
4. Copie el `.bak` y su `.zip` (si existe) al servidor, juntos en la misma carpeta (USB, carpeta compartida, etc.). Al restaurar el `.bak`, el sistema usa el `.zip` que esté a su lado; sin él, las actas firmadas no pasan al servidor.

> **Importante:** los archivos `.bak` y `.zip` contienen datos personales de estudiantes. No lo suba a GitHub ni lo comparta; la carpeta `respaldos` ya está excluida de Git.

Si esa computadora todavía no tiene la carpeta `servidor` (versión antigua), actualice primero el proyecto con `git pull`.

### Paso 2. Descargar el proyecto en el servidor

Instale los programas de la sección 3. Luego, en PowerShell:

```powershell
cd C:\
git clone -b anais https://github.com/AnySOlQ/SIGET-ITI.git
```

Use una carpeta fuera de OneDrive (por ejemplo `C:\SIGET-ITI`) para que la sincronización no interfiera.

### Paso 3. Instalar

1. Abra `C:\SIGET-ITI\servidor`.
2. Doble clic en **Instalar servidor.bat**.
3. El instalador:
   1. revisa los programas;
   2. crea el entorno de Python e instala las dependencias (necesita internet);
   3. genera la clave secreta del servidor y la guarda en las variables de Windows del usuario (no queda en ningún archivo);
   4. pregunta de dónde salen los datos:
      - **1 = Restaurar un respaldo .bak** (recomendado): escriba la ruta del archivo del paso 1 o arrástrelo a la ventana;
      - **2 = Base vacía:** al final pide crear el usuario administrador;
      - **3 = Mantener la base existente** (solo aparece si ya hay una);
   5. ofrece configurar Gmail. Si ya estaba configurado, lo mantiene. La contraseña de aplicación se escribe oculta y se guarda solo en las variables de Windows del usuario;
   6. crea las dos tareas de Windows;
   7. inicia el servidor y muestra las direcciones para entrar.

### Paso 4. Abrir el firewall

1. Doble clic en **Abrir firewall (administrador).bat**.
2. Acepte la ventana de Windows que pide permisos de administrador.
3. El script crea la regla **SIGET-ITI servidor** para el puerto 8000, solo en redes privadas o de dominio.
4. Si la red está marcada como **Pública**, pregunta si quiere cambiarla a **Privada**. Responda S solo si es una red de confianza (casa, laboratorio). En una red pública Windows bloquea el acceso.
5. Si existe la regla antigua «SIGET-ITI pruebas 8001», ofrece borrarla.

### Paso 5. Entrar desde otros equipos

En cualquier equipo de la misma red, abra el navegador en la dirección que mostró el instalador, por ejemplo:

```
http://192.168.100.72:8000
```

También funciona con el nombre de la computadora: `http://NOMBRE-DEL-EQUIPO:8000`.

> **Recomendación:** reserve una IP fija para el servidor en el router (o fíjela en Windows). Si la IP cambia, la aplicación sigue funcionando, pero los usuarios tendrán que usar la dirección nueva.

## 5. Uso diario

| Necesito… | Hago… |
| --- | --- |
| Encender el sistema | Encender la computadora servidor y entrar a Windows con el usuario del servidor |
| Saber si funciona | Abrir `http://127.0.0.1:8000` en el servidor |
| Aplicar cambios nuevos del código | Doble clic en **Actualizar servidor.bat** |
| Un respaldo ahora | Doble clic en **Respaldar base.bat** |
| Volver a un respaldo | Arrastrar el `.bak` sobre **Restaurar base.bat** y escribir SI |
| Ver qué pasó | Abrir `servidor\registros\servidor_AAAAMMDD.log` |

**Actualizar servidor.bat** hace, en orden: respaldo de seguridad → detiene el servidor → `git pull` → instala dependencias → migra la base → prepara estilos → inicia el servidor. Si `git pull` falla, vuelve a iniciar la versión anterior.

**Restaurar base.bat** guarda primero un respaldo de la base actual (`antes_de_restaurar_…bak`), así que siempre se puede volver atrás.

> **Copia externa:** una vez por semana, copie la carpeta `respaldos` a un USB o disco externo. Si el disco del servidor falla, los respaldos internos se pierden con él.

## 6. Cómo seguir programando

- **Desarrollo:** en su laptop, con su base de **pruebas** y `Iniciar SIGET-ITI.bat`, como siempre. Esa base es solo para probar.
- **Publicar cambios:** suba a GitHub (`git push`) y en el servidor ejecute **Actualizar servidor.bat**.
- **No mezclar bases:** los datos reales viven solo en el servidor. Si necesita datos reales para probar, haga un respaldo en el servidor y restáurelo en su laptop, nunca al revés.

## 7. Configuración técnica

| Variable de Windows (usuario) | Quién la define | Uso |
| --- | --- | --- |
| `SIGET_SECRET_KEY` | El instalador (aleatoria) | Clave secreta de Django |
| `SIGET_DEBUG=0` | `iniciar_servidor.ps1` en cada arranque | Modo servidor: sin páginas de depuración |
| `SIGET_HOSTS` | `iniciar_servidor.ps1` en cada arranque | IP y nombre actuales del equipo; si la IP cambia, se toma la nueva al reiniciar |
| `SIGET_PUERTO` | Opcional (por defecto 8000) | Puerto de la aplicación; si lo cambia, vuelva a ejecutar el script del firewall |
| `SIGET_EMAIL_*` | El instalador, si configura Gmail | Envío de correos |
| `SIGET_RESPALDOS` | Opcional | Otra carpeta para los respaldos |
| `SIGET_ARCHIVOS` | Opcional | Otra carpeta para las actas firmadas en PDF (por defecto `archivos` en el proyecto) |

- Servidor web: **waitress** (8 hilos), escucha en todas las interfaces.
- Archivos estáticos: **WhiteNoise**, desde la carpeta `staticfiles` que genera `collectstatic`.
- Respaldos: `manage.py respaldar_base` y `manage.py restaurar_base archivo.bak`. SQL Server escribe con su propia cuenta de servicio, por eso el archivo pasa un momento por `C:\Users\Public\Documents\SIGET-ITI-temporal` y de inmediato se mueve a `respaldos`. Al restaurar, los archivos de datos se ubican en la carpeta de datos del SQL Server del servidor, aunque el `.bak` venga de otra computadora.
- Actas firmadas: los PDF viven en la carpeta `archivos` (excluida de Git). Cada respaldo guarda un `.zip` de esa carpeta con el mismo nombre que el `.bak`; al restaurar, si el `.zip` está junto al `.bak`, reemplaza la carpeta `archivos` (las actas anteriores quedan en el `.zip` del respaldo `antes_de_restaurar_…`).
- La aplicación usa **HTTP** dentro de la red local; no está pensada para exponerse a internet.

## 8. Problemas frecuentes

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| En el servidor abre, en otros equipos no | Firewall o red Pública | Ejecute **Abrir firewall (administrador).bat**; verifique que la red sea Privada |
| «Bad Request (400)» | Se entró con una dirección no registrada | Use la IP o el nombre que muestra el instalador; si la IP cambió, cierre sesión en Windows y vuelva a entrar |
| No abre después de encender | No se inició sesión en Windows, o SQL Server no arrancó | Entre a Windows con el usuario del servidor; revise `servidor\registros` |
| La red de la institución no deja entrar | El área de TI bloquea el tráfico entre equipos | Solicite a TI que permita el puerto 8000 hacia la IP del servidor |
| `git pull` falla al actualizar | Se editaron archivos directamente en el servidor | No edite código en el servidor; descarte esos cambios (`git checkout -- .`) y vuelva a actualizar |
| No llegan correos | Gmail sin configurar o contraseña de aplicación vencida | `manage.py probar_correo --para su_correo --diagnostico` |

## 9. Qué está probado

En la computadora de desarrollo se probaron:

- respaldo y restauración en una base temporal (los datos coincidieron: 20 expedientes y 36 usuarios);
- arranque en modo servidor con waitress: respuesta 200 por `127.0.0.1` y por la IP de la red; archivos estáticos servidos; un nombre de host no permitido recibe 400;
- detención del servidor y respaldo diario en modo silencioso;
- las 105 pruebas automáticas.

**Pendiente de probar en la computadora servidor real:** el instalador completo (crea tareas de Windows), el script del firewall (requiere administrador) y la actualización con `git pull`.
