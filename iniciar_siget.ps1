# ==============================================================
# SIGET-ITI: deja todo listo para probar la aplicación.
#
# Se ejecuta con doble clic en "Iniciar SIGET-ITI.bat".
#   1. Verifica el entorno de Python y SQL Server.
#   2. Configura el envío de correos (Gmail real o modo prueba).
#   3. Aplica migraciones pendientes.
#   4. Levanta el servidor y abre el navegador.
#
# La clave de Gmail nunca se escribe en este archivo: se pide
# en pantalla (oculta) o se lee de las variables de Windows.
# ==============================================================

#
# Opcional desde una consola:
#   .\iniciar_siget.ps1 -Correo prueba     (sin preguntar, modo prueba)
#   .\iniciar_siget.ps1 -Puerto 8001       (otro puerto)
# ==============================================================

param(
    [int]$Puerto = 8000,
    [ValidateSet("", "gmail", "prueba")]
    [string]$Correo = ""
)

$ErrorActionPreference = "Stop"
$Host.UI.RawUI.WindowTitle = "SIGET-ITI - servidor de pruebas"
Set-Location -Path $PSScriptRoot

$PUERTO = $Puerto
$URL = "http://127.0.0.1:$PUERTO"
$PYTHON = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$VARIABLES_CORREO = @(
    "SIGET_EMAIL_SERVIDOR",
    "SIGET_EMAIL_USUARIO",
    "SIGET_EMAIL_REMITENTE",
    "SIGET_EMAIL_CLAVE"
)

function Escribir-Titulo($texto) {
    Write-Host ""
    Write-Host "== $texto ==" -ForegroundColor Cyan
}

function Escribir-Ok($texto) { Write-Host "  [OK] $texto" -ForegroundColor Green }
function Escribir-Aviso($texto) { Write-Host "  [!] $texto" -ForegroundColor Yellow }

function Detener($texto) {
    Write-Host ""
    Write-Host "  [X] $texto" -ForegroundColor Red
    Write-Host ""
    Read-Host "Presione Enter para cerrar"
    exit 1
}

Write-Host "=============================================" -ForegroundColor DarkCyan
Write-Host "   SIGET-ITI - Preparar ambiente de pruebas" -ForegroundColor White
Write-Host "=============================================" -ForegroundColor DarkCyan

# --------------------------------------------------------------
# 1. Entorno
# --------------------------------------------------------------
Escribir-Titulo "1. Verificando el entorno"

if (-not (Test-Path $PYTHON)) {
    Detener "No se encontró el entorno virtual (.venv). Créelo con: py -3.12 -m venv .venv ; .venv\Scripts\pip install -r requirements.txt"
}
Escribir-Ok "Entorno de Python encontrado"

$sql = Get-Service -Name 'MSSQL$SQLEXPRESS' -ErrorAction SilentlyContinue
if ($null -eq $sql) {
    Escribir-Aviso "No se encontró el servicio de SQL Server Express (MSSQL`$SQLEXPRESS)."
} elseif ($sql.Status -ne "Running") {
    Escribir-Aviso "SQL Server está detenido. Intentando iniciarlo..."
    try {
        Start-Service -Name 'MSSQL$SQLEXPRESS'
        Escribir-Ok "SQL Server iniciado"
    } catch {
        Detener "No se pudo iniciar SQL Server. Inícielo desde 'Servicios' de Windows (puede requerir permisos de administrador)."
    }
} else {
    Escribir-Ok "SQL Server en ejecución"
}

$enUso = Get-NetTCPConnection -LocalPort $PUERTO -State Listen -ErrorAction SilentlyContinue
if ($enUso) {
    Escribir-Aviso "Ya hay un servidor usando el puerto $PUERTO. Se abre el navegador con ese servidor."
    Start-Process $URL
    Write-Host ""
    Read-Host "Presione Enter para cerrar esta ventana"
    exit 0
}

# --------------------------------------------------------------
# 2. Correos
# --------------------------------------------------------------
Escribir-Titulo "2. Envío de correos"

# Lee lo guardado en Windows (por si se guardó en otra ventana).
foreach ($nombre in $VARIABLES_CORREO) {
    $guardado = [Environment]::GetEnvironmentVariable($nombre, "User")
    if ($guardado) { Set-Item -Path "Env:$nombre" -Value $guardado }
}

if ($Correo -eq "prueba") {
    foreach ($nombre in $VARIABLES_CORREO) { Remove-Item "Env:$nombre" -ErrorAction SilentlyContinue }
    Escribir-Ok "Modo prueba: los correos quedarán en la carpeta 'correos_enviados'"
} elseif ($env:SIGET_EMAIL_SERVIDOR -and $env:SIGET_EMAIL_CLAVE -and $Correo -ne "gmail") {
    Escribir-Ok "Correos REALES por Gmail con la cuenta $($env:SIGET_EMAIL_USUARIO) (configuración guardada)"
} else {
    Write-Host "  ¿Cómo quiere manejar los correos?"
    Write-Host "    1 = Enviar correos reales por Gmail (sigueitit@gmail.com)"
    Write-Host "    2 = Modo prueba: los correos se guardan en la carpeta 'correos_enviados'"
    do {
        $opcion = (Read-Host "  Escriba 1 o 2 y presione Enter").Trim()
    } while ($opcion -ne "1" -and $opcion -ne "2")

    if ($opcion -eq "1") {
        $env:SIGET_EMAIL_SERVIDOR = "smtp.gmail.com"
        $env:SIGET_EMAIL_USUARIO = "sigueitit@gmail.com"
        $env:SIGET_EMAIL_REMITENTE = "SIGET-ITI <sigueitit@gmail.com>"

        $segura = Read-Host "  Pegue la contraseña de aplicación de Gmail (no se verá)" -AsSecureString
        $puntero = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($segura)
        try {
            $env:SIGET_EMAIL_CLAVE = [Runtime.InteropServices.Marshal]::PtrToStringAuto($puntero)
        } finally {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($puntero)
        }
        if (-not $env:SIGET_EMAIL_CLAVE) { Detener "No se ingresó la contraseña." }

        Write-Host "  Probando la conexión con Gmail..."
        & $PYTHON manage.py probar_correo --diagnostico --para $env:SIGET_EMAIL_USUARIO
        if ($LASTEXITCODE -ne 0) {
            Detener "Gmail rechazó la conexión. Revise la contraseña de aplicación (no es la clave normal de Gmail)."
        }
        Escribir-Ok "Conexión con Gmail correcta"

        $guardar = Read-Host "  ¿Guardar esta configuración para no volver a pedirla? (S/N)"
        if ($guardar -match "^[sS]") {
            foreach ($nombre in $VARIABLES_CORREO) {
                [Environment]::SetEnvironmentVariable($nombre, (Get-Item "Env:$nombre").Value, "User")
            }
            Escribir-Ok "Configuración guardada en su usuario de Windows"
        }
    } else {
        foreach ($nombre in $VARIABLES_CORREO) { Remove-Item "Env:$nombre" -ErrorAction SilentlyContinue }
        Escribir-Ok "Modo prueba: los correos quedarán en la carpeta 'correos_enviados'"
    }
}

# --------------------------------------------------------------
# 3. Base de datos
# --------------------------------------------------------------
Escribir-Titulo "3. Base de datos"

& $PYTHON manage.py migrate --noinput
if ($LASTEXITCODE -ne 0) {
    Detener "No se pudo conectar a la base de datos o aplicar las migraciones."
}
Escribir-Ok "Base de datos al día"

# --------------------------------------------------------------
# 4. Servidor
# --------------------------------------------------------------
Escribir-Titulo "4. Iniciando el servidor"
Write-Host "  Dirección: $URL" -ForegroundColor White
Write-Host "  Para detenerlo: presione Ctrl+C o cierre esta ventana." -ForegroundColor White
Write-Host ""

# Abre el navegador cuando el servidor ya esté escuchando.
Start-Process powershell -WindowStyle Hidden -ArgumentList @(
    "-NoProfile", "-Command",
    "for (`$i = 0; `$i -lt 30; `$i++) { if (Get-NetTCPConnection -LocalPort $PUERTO -State Listen -ErrorAction SilentlyContinue) { Start-Process '$URL'; break }; Start-Sleep -Seconds 1 }"
)

& $PYTHON manage.py runserver $PUERTO

Write-Host ""
Read-Host "El servidor se detuvo. Presione Enter para cerrar"
