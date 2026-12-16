# ==============================================================
# SIGET-ITI - trae la última versión desde GitHub y la aplica.
#
#  1. Respalda la base (por si algo sale mal).
#  2. Detiene el servidor.
#  3. Descarga los cambios de la rama actual (git pull).
#  4. Instala dependencias nuevas, migra la base y prepara estilos.
#  5. Vuelve a iniciar el servidor.
# ==============================================================

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "comun.ps1")
Set-Location -Path $RAIZ

Write-Host "=============================================" -ForegroundColor DarkCyan
Write-Host "   SIGET-ITI - Actualizar el servidor" -ForegroundColor White
Write-Host "=============================================" -ForegroundColor DarkCyan

if (-not (Test-Path $PYTHON)) { Detener "No se encontró el entorno de Python (.venv). Ejecute primero 'Instalar servidor.bat'." }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Detener "No está instalado Git." }

Verificar-SQL

Escribir-Titulo "1. Respaldo de seguridad"
Ejecutar-Django respaldar_base --conservar 30

Escribir-Titulo "2. Deteniendo el servidor"
Detener-Servidor

Escribir-Titulo "3. Descargando cambios"
$rama = (git rev-parse --abbrev-ref HEAD).Trim()
Escribir-Info "Rama: $rama"
git pull --ff-only
if ($LASTEXITCODE -ne 0) {
    Iniciar-Servidor
    Detener "No se pudieron bajar los cambios (¿hay archivos modificados en el servidor?). El servidor sigue con la versión anterior."
}

Escribir-Titulo "4. Dependencias, base de datos y estilos"
& $PYTHON -m pip install --disable-pip-version-check -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Detener "Falló la instalación de dependencias." }
Ejecutar-Django migrate --noinput
Ejecutar-Django collectstatic --noinput

Escribir-Titulo "5. Iniciando el servidor"
Iniciar-Servidor

Write-Host ""
Read-Host "Presione Enter para cerrar" | Out-Null
