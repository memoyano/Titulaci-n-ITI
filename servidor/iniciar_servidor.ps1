# ==============================================================
# SIGET-ITI - arranca la aplicación en modo servidor.
#
# Lo ejecuta la tarea programada "SIGET-ITI servidor" al iniciar
# sesión en Windows. Usa waitress (servidor web para Windows) y
# guarda lo que pasa en servidor\registros\servidor_AAAAMMDD.log.
# ==============================================================

$ErrorActionPreference = "Stop"
$script:Silencioso = $true
. (Join-Path $PSScriptRoot "comun.ps1")
Set-Location -Path $RAIZ

$carpetaRegistros = Join-Path $PSScriptRoot "registros"
New-Item -ItemType Directory -Force -Path $carpetaRegistros | Out-Null
$registro = Join-Path $carpetaRegistros ("servidor_{0:yyyyMMdd}.log" -f (Get-Date))

function Registrar($texto) {
    Add-Content -Path $registro -Value ("{0:yyyy-MM-dd HH:mm:ss}  {1}" -f (Get-Date), $texto) -Encoding UTF8
}

if (Proceso-Servidor) {
    Registrar "El puerto $PUERTO ya está en uso; no se inicia otra copia."
    exit 0
}

# SQL Server puede tardar en arrancar después de encender el equipo.
for ($i = 0; $i -lt 60; $i++) {
    $sql = Get-Service -Name $SERVICIO_SQL -ErrorAction SilentlyContinue
    if ($sql -and $sql.Status -eq "Running") { break }
    Start-Sleep -Seconds 5
}

# Modo servidor: sin depuración y con las direcciones actuales.
$env:SIGET_DEBUG = "0"
$hosts = @(Obtener-IPs) + @($env:COMPUTERNAME)
$extra = Leer-Variable "SIGET_HOSTS"
if ($extra) { $hosts += $extra.Split(",") }
$env:SIGET_HOSTS = ($hosts | Where-Object { $_ } | Select-Object -Unique) -join ","

# Con "Stop", PowerShell 5.1 corta al primer mensaje que waitress
# escribe en la salida de errores (ahí escribe su registro normal).
$ErrorActionPreference = "Continue"

Registrar "Iniciando SIGET-ITI en el puerto $PUERTO (hosts: $env:SIGET_HOSTS)"

# cmd escribe la salida tal cual (UTF-8) en el registro.
$env:PYTHONIOENCODING = "utf-8"
cmd /c "`"$PYTHON`" manage.py collectstatic --noinput >> `"$registro`" 2>&1"

# Bloquea mientras el servidor esté en marcha.
cmd /c "`"$PYTHON`" -m waitress --listen=*:$PUERTO --threads=8 config.wsgi:application >> `"$registro`" 2>&1"

Registrar "El servidor se detuvo (código $LASTEXITCODE)."
