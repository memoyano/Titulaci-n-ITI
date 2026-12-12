# ==============================================================
# SIGET-ITI - reemplaza la base de datos con un respaldo (.bak).
#
# Uso: arrastre el archivo .bak sobre "Restaurar base.bat",
# o ejecútelo y escriba la ruta del archivo.
# Antes de reemplazar, guarda un respaldo de la base actual en
# la carpeta "respaldos" (antes_de_restaurar_...bak).
# ==============================================================

param([string]$Archivo = "")

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "comun.ps1")
Set-Location -Path $RAIZ

Write-Host "=============================================" -ForegroundColor DarkCyan
Write-Host "   SIGET-ITI - Restaurar la base de datos" -ForegroundColor White
Write-Host "=============================================" -ForegroundColor DarkCyan

if (-not (Test-Path $PYTHON)) { Detener "No se encontró el entorno de Python (.venv). Ejecute primero 'Instalar servidor.bat'." }
Verificar-SQL

if (-not $Archivo) {
    Write-Host ""
    $Archivo = Read-Host "Ruta del archivo .bak (puede arrastrarlo a esta ventana)"
}
$Archivo = $Archivo.Trim().Trim('"')
if (-not (Test-Path $Archivo -PathType Leaf)) { Detener "No se encontró el archivo: $Archivo" }

Write-Host ""
Escribir-Aviso "Se reemplazarán TODOS los datos de SIGET-ITI de esta computadora"
Escribir-Aviso "con el contenido de: $Archivo"
$respuesta = Read-Host "Escriba SI para continuar"
if ($respuesta.Trim().ToUpper() -ne "SI") { Detener "Restauración cancelada. No se cambió nada." }

Escribir-Titulo "1. Deteniendo el servidor"
Detener-Servidor

Escribir-Titulo "2. Restaurando"
Ejecutar-Django restaurar_base $Archivo --confirmar

Escribir-Titulo "3. Actualizando la estructura de la base"
Ejecutar-Django migrate --noinput

Escribir-Titulo "4. Iniciando el servidor"
Iniciar-Servidor

Write-Host ""
Read-Host "Presione Enter para cerrar" | Out-Null
