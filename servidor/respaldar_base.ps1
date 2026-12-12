# ==============================================================
# SIGET-ITI - guarda un respaldo (.bak) de la base de datos.
#
# Sirve en cualquier computadora con SIGET-ITI instalado:
#  - en la computadora de origen, para llevar los datos al servidor;
#  - en el servidor, lo ejecuta cada día la tarea
#    "SIGET-ITI respaldo diario" (con -Silencioso).
# El respaldo queda en la carpeta "respaldos" del proyecto y se
# conservan los 30 más recientes.
# ==============================================================

param([switch]$Silencioso)

$ErrorActionPreference = "Stop"
$script:Silencioso = $Silencioso
. (Join-Path $PSScriptRoot "comun.ps1")
Set-Location -Path $RAIZ

if (-not $Silencioso) {
    Write-Host "=============================================" -ForegroundColor DarkCyan
    Write-Host "   SIGET-ITI - Respaldo de la base de datos" -ForegroundColor White
    Write-Host "=============================================" -ForegroundColor DarkCyan
}

if (-not (Test-Path $PYTHON)) { Detener "No se encontró el entorno de Python (.venv)." }
Verificar-SQL

Escribir-Titulo "Guardando respaldo"
Ejecutar-Django respaldar_base --conservar 30

if (-not $Silencioso) {
    Write-Host ""
    Escribir-Info "Para llevarlo al servidor, copie ese archivo .bak (USB, carpeta"
    Escribir-Info "compartida, etc.) y en el servidor arrástrelo sobre 'Restaurar base.bat'."
    Escribir-Aviso "El archivo contiene datos personales de estudiantes: guárdelo con cuidado."
    Write-Host ""
    Read-Host "Presione Enter para cerrar" | Out-Null
}
