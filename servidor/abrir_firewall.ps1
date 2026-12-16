# ==============================================================
# SIGET-ITI - permite que otros equipos de la red entren al
# servidor. Necesita permisos de administrador: el .bat los pide
# (Windows mostrará su ventana de confirmación).
#
#  - Crea la regla de entrada "SIGET-ITI servidor" para el puerto
#    de la aplicación, solo en redes privadas o de dominio.
#  - Si la red está marcada como "Pública", ofrece cambiarla a
#    "Privada" (en una red pública Windows bloquea la regla).
# ==============================================================

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "comun.ps1")

Write-Host "=============================================" -ForegroundColor DarkCyan
Write-Host "   SIGET-ITI - Permitir acceso desde la red" -ForegroundColor White
Write-Host "=============================================" -ForegroundColor DarkCyan

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).
    IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    # Se vuelve a abrir con permisos de administrador; Windows
    # pide la confirmación y este script continúa en esa ventana.
    try {
        Start-Process -FilePath (Join-Path $PSHOME "powershell.exe") -Verb RunAs -ArgumentList @(
            "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$PSCommandPath`""
        )
    } catch {
        Detener "Se necesitan permisos de administrador y no se concedieron."
    }
    exit 0
}

Escribir-Titulo "1. Regla del firewall (puerto $PUERTO)"
$regla = Get-NetFirewallRule -DisplayName $REGLA_FIREWALL -ErrorAction SilentlyContinue
if ($regla) {
    Remove-NetFirewallRule -DisplayName $REGLA_FIREWALL
}
New-NetFirewallRule -DisplayName $REGLA_FIREWALL -Direction Inbound -Action Allow `
    -Protocol TCP -LocalPort $PUERTO -Profile Private, Domain | Out-Null
Escribir-Ok "Regla '$REGLA_FIREWALL' creada para el puerto $PUERTO"

$vieja = Get-NetFirewallRule -DisplayName "SIGET-ITI pruebas 8001" -ErrorAction SilentlyContinue
if ($vieja) {
    $r = Read-Host "  Existe la regla antigua 'SIGET-ITI pruebas 8001'. ¿Borrarla? (S/N)"
    if ($r.Trim().ToUpper() -eq "S") {
        Remove-NetFirewallRule -DisplayName "SIGET-ITI pruebas 8001"
        Escribir-Ok "Regla antigua borrada"
    }
}

Escribir-Titulo "2. Tipo de red"
$publicas = Get-NetConnectionProfile | Where-Object { $_.NetworkCategory -eq "Public" }
if (-not $publicas) {
    Escribir-Ok "La red es privada o de dominio"
} else {
    foreach ($red in $publicas) {
        Escribir-Aviso "La red '$($red.Name)' está marcada como Pública: los demás equipos no podrán entrar."
        $r = Read-Host "  ¿Cambiarla a Privada? Hágalo solo si es una red de confianza (casa, laboratorio). (S/N)"
        if ($r.Trim().ToUpper() -eq "S") {
            Set-NetConnectionProfile -InterfaceIndex $red.InterfaceIndex -NetworkCategory Private
            Escribir-Ok "Red '$($red.Name)' cambiada a Privada"
        }
    }
}

Mostrar-Direcciones
Write-Host ""
Read-Host "Presione Enter para cerrar" | Out-Null
