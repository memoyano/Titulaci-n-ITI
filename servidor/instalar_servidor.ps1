# ==============================================================
# SIGET-ITI - deja esta computadora como SERVIDOR de la aplicación.
#
# Se ejecuta UNA vez, con doble clic en "Instalar servidor.bat",
# desde la carpeta del proyecto ya descargado de GitHub.
#
#  1. Revisa los programas necesarios (Python, Git, SQL Server, ODBC).
#  2. Crea el entorno de Python e instala las dependencias.
#  3. Genera la clave secreta del servidor (no se guarda en Git).
#  4. Prepara la base de datos: restaurar un respaldo o crear una vacía.
#  5. Configura el correo (opcional).
#  6. Crea las tareas de Windows: arranque automático y respaldo diario.
#  7. Inicia el servidor.
#
# Después, ejecute "Abrir firewall (administrador).bat" para que
# los demás equipos de la red puedan entrar.
# ==============================================================

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "comun.ps1")
Set-Location -Path $RAIZ
$Host.UI.RawUI.WindowTitle = "SIGET-ITI - instalar servidor"

Write-Host "=============================================" -ForegroundColor DarkCyan
Write-Host "   SIGET-ITI - Instalación del servidor" -ForegroundColor White
Write-Host "=============================================" -ForegroundColor DarkCyan

# --------------------------------------------------------------
# 1. Programas necesarios
# --------------------------------------------------------------
Escribir-Titulo "1. Programas necesarios"
$faltan = @()

$pythonBase = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    try {
        & py -3.12 -c "import sys" 2>$null
        if ($LASTEXITCODE -eq 0) { $pythonBase = @("py", "-3.12") }
    } catch { }
}
if ($pythonBase) { Escribir-Ok "Python 3.12" }
else { $faltan += "Python 3.12 (marque 'Add python.exe to PATH'): https://www.python.org/downloads/release/python-31210/" }

if (Get-Command git -ErrorAction SilentlyContinue) { Escribir-Ok "Git" }
else { Escribir-Aviso "Git no está instalado: lo necesitará para 'Actualizar servidor.bat'. https://git-scm.com/download/win" }

if (Get-Service -Name $SERVICIO_SQL -ErrorAction SilentlyContinue) { Escribir-Ok "SQL Server Express" }
else { $faltan += "SQL Server Express (instancia SQLEXPRESS, instalación 'Básica'): https://www.microsoft.com/es-es/sql-server/sql-server-downloads" }

$odbc = Get-OdbcDriver -Name "ODBC Driver 17 for SQL Server" -ErrorAction SilentlyContinue
if ($odbc) { Escribir-Ok "ODBC Driver 17 for SQL Server" }
else { $faltan += "ODBC Driver 17 for SQL Server (x64): https://learn.microsoft.com/es-es/sql/connect/odbc/download-odbc-driver-for-sql-server" }

if ($faltan.Count -gt 0) {
    Write-Host ""
    Write-Host "  Instale lo siguiente y vuelva a ejecutar este instalador:" -ForegroundColor Yellow
    foreach ($f in $faltan) { Write-Host "   - $f" }
    Detener "Faltan programas."
}

Verificar-SQL

# --------------------------------------------------------------
# 2. Entorno de Python
# --------------------------------------------------------------
Escribir-Titulo "2. Entorno de Python y dependencias"
if (-not (Test-Path $PYTHON)) {
    & $pythonBase[0] $pythonBase[1] -m venv (Join-Path $RAIZ ".venv")
    if ($LASTEXITCODE -ne 0) { Detener "No se pudo crear el entorno .venv." }
    Escribir-Ok "Entorno .venv creado"
}
& $PYTHON -m pip install --disable-pip-version-check -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Detener "Falló la instalación de dependencias (¿hay internet?)." }
Escribir-Ok "Dependencias instaladas"

# --------------------------------------------------------------
# 3. Clave secreta del servidor
# --------------------------------------------------------------
Escribir-Titulo "3. Clave secreta"
if (Leer-Variable "SIGET_SECRET_KEY") {
    Escribir-Ok "Ya existe (se mantiene)"
} else {
    $clave = (& $PYTHON -c "import secrets; print(secrets.token_urlsafe(50))").Trim()
    Guardar-Variable "SIGET_SECRET_KEY" $clave
    Escribir-Ok "Generada y guardada en las variables de Windows de este usuario"
}

# --------------------------------------------------------------
# 4. Base de datos
# --------------------------------------------------------------
Escribir-Titulo "4. Base de datos"
$existe = (& $PYTHON manage.py shell -c "from core import respaldos as r; c = r.conectar_master().cursor(); print(r.base_existe(c, r.nombre_base()))" | Select-Object -Last 1).Trim()

Write-Host "  ¿De dónde salen los datos?"
Write-Host "   1 = Restaurar un respaldo .bak traído de otra computadora (recomendado)"
Write-Host "   2 = Empezar con una base vacía"
if ($existe -eq "True") {
    Write-Host "   3 = Mantener la base que ya existe en esta computadora"
}
do {
    $opcion = (Read-Host "  Elija una opción").Trim()
} until ($opcion -eq "1" -or $opcion -eq "2" -or ($opcion -eq "3" -and $existe -eq "True"))

if ($opcion -eq "1") {
    $archivo = (Read-Host "  Ruta del archivo .bak (puede arrastrarlo a esta ventana)").Trim().Trim('"')
    if (-not (Test-Path $archivo -PathType Leaf)) { Detener "No se encontró el archivo: $archivo" }
    Detener-Servidor
    Ejecutar-Django restaurar_base $archivo --confirmar
    Escribir-Ok "Respaldo restaurado"
} elseif ($opcion -eq "2") {
    if ($existe -eq "True") {
        Escribir-Aviso "Ya existe una base. No se borra: se usará la existente."
    } else {
        Ejecutar-Django shell -c "from core import respaldos as r; r.conectar_master().cursor().execute('CREATE DATABASE [' + r.nombre_base() + ']')"
        Escribir-Ok "Base vacía creada"
    }
}

Ejecutar-Django migrate --noinput
Escribir-Ok "Estructura de la base al día"
Ejecutar-Django collectstatic --noinput
Escribir-Ok "Estilos e imágenes preparados"

if ($opcion -eq "2" -and $existe -ne "True") {
    Write-Host ""
    Escribir-Info "Cree el usuario administrador (se usa para entrar la primera vez):"
    & $PYTHON manage.py createsuperuser
}

# --------------------------------------------------------------
# 5. Correo
# --------------------------------------------------------------
Escribir-Titulo "5. Correo"
if (Leer-Variable "SIGET_EMAIL_SERVIDOR") {
    Escribir-Ok "Gmail ya configurado ($(Leer-Variable 'SIGET_EMAIL_USUARIO')); se mantiene"
} else {
    Write-Host "  Sin configurar, los correos se guardan como archivos en 'correos_enviados'."
    $r = (Read-Host "  ¿Configurar Gmail ahora? (S/N)").Trim().ToUpper()
    if ($r -eq "S") {
        $cuenta = (Read-Host "  Cuenta de Gmail").Trim()
        $segura = Read-Host "  Contraseña de aplicación de Gmail (no se mostrará)" -AsSecureString
        $plano = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
            [Runtime.InteropServices.Marshal]::SecureStringToBSTR($segura))
        Guardar-Variable "SIGET_EMAIL_SERVIDOR" "smtp.gmail.com"
        Guardar-Variable "SIGET_EMAIL_USUARIO" $cuenta
        Guardar-Variable "SIGET_EMAIL_REMITENTE" "SIGET-ITI <$cuenta>"
        Guardar-Variable "SIGET_EMAIL_CLAVE" ($plano -replace "\s", "")
        $plano = $null
        Escribir-Ok "Correo guardado en las variables de Windows de este usuario"
        & $PYTHON manage.py probar_correo --para $cuenta --diagnostico
    }
}

# --------------------------------------------------------------
# 6. Tareas de Windows
# --------------------------------------------------------------
Escribir-Titulo "6. Arranque automático y respaldo diario"
$usuario = "$env:USERDOMAIN\$env:USERNAME"
$powershell = Join-Path $PSHOME "powershell.exe"
$ajustes = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
$principal = New-ScheduledTaskPrincipal -UserId $usuario -LogonType Interactive -RunLevel Limited

$accionServidor = New-ScheduledTaskAction -Execute $powershell -WorkingDirectory $RAIZ `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$(Join-Path $PSScriptRoot 'iniciar_servidor.ps1')`""
Register-ScheduledTask -TaskName $TAREA_SERVIDOR -Force `
    -Description "Inicia SIGET-ITI en modo servidor al iniciar sesión." `
    -Action $accionServidor -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $usuario) `
    -Settings $ajustes -Principal $principal | Out-Null
Escribir-Ok "Tarea '$TAREA_SERVIDOR': inicia SIGET-ITI cuando $usuario entra a Windows"

$accionRespaldo = New-ScheduledTaskAction -Execute $powershell -WorkingDirectory $RAIZ `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$(Join-Path $PSScriptRoot 'respaldar_base.ps1')`" -Silencioso"
Register-ScheduledTask -TaskName $TAREA_RESPALDO -Force `
    -Description "Respaldo diario de la base de SIGET-ITI (se guardan 30)." `
    -Action $accionRespaldo -Trigger (New-ScheduledTaskTrigger -Daily -At "21:00") `
    -Settings $ajustes -Principal $principal | Out-Null
Escribir-Ok "Tarea '$TAREA_RESPALDO': todos los días a las 21:00 (o al encender, si estaba apagada)"

# --------------------------------------------------------------
# 7. Iniciar
# --------------------------------------------------------------
Escribir-Titulo "7. Iniciando el servidor"
Detener-Servidor
Iniciar-Servidor

Write-Host ""
Write-Host "  Último paso: haga doble clic en 'Abrir firewall (administrador).bat'" -ForegroundColor Yellow
Write-Host "  para que los demás equipos de la red puedan entrar." -ForegroundColor Yellow
Write-Host ""
Read-Host "Presione Enter para cerrar" | Out-Null
