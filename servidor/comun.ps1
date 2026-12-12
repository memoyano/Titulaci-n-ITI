# ==============================================================
# SIGET-ITI - funciones compartidas por los scripts del servidor.
# No se ejecuta solo: lo cargan los demás scripts.
# ==============================================================

$RAIZ = Split-Path -Parent $PSScriptRoot
$PYTHON = Join-Path $RAIZ ".venv\Scripts\python.exe"
$SERVICIO_SQL = 'MSSQL$SQLEXPRESS'
$TAREA_SERVIDOR = "SIGET-ITI servidor"
$TAREA_RESPALDO = "SIGET-ITI respaldo diario"
$REGLA_FIREWALL = "SIGET-ITI servidor"

function Leer-Variable($nombre) {
    # Primero la del proceso; si no, la guardada para el usuario.
    $valor = [Environment]::GetEnvironmentVariable($nombre, "Process")
    if (-not $valor) {
        $valor = [Environment]::GetEnvironmentVariable($nombre, "User")
    }
    return $valor
}

function Guardar-Variable($nombre, $valor) {
    # Queda guardada para el usuario de Windows y en esta sesión.
    [Environment]::SetEnvironmentVariable($nombre, $valor, "User")
    [Environment]::SetEnvironmentVariable($nombre, $valor, "Process")
}

$PUERTO = Leer-Variable "SIGET_PUERTO"
if (-not $PUERTO) { $PUERTO = "8000" }

function Escribir-Titulo($texto) {
    Write-Host ""
    Write-Host "== $texto ==" -ForegroundColor Cyan
}

function Escribir-Ok($texto) { Write-Host "  [OK] $texto" -ForegroundColor Green }
function Escribir-Aviso($texto) { Write-Host "  [!] $texto" -ForegroundColor Yellow }
function Escribir-Info($texto) { Write-Host "      $texto" }

function Detener($texto) {
    Write-Host ""
    Write-Host "  [X] $texto" -ForegroundColor Red
    Write-Host ""
    if (-not $script:Silencioso) { Read-Host "Presione Enter para cerrar" | Out-Null }
    exit 1
}

function Ejecutar-Django {
    # Ejecuta manage.py con los argumentos dados y se detiene si falla.
    & $PYTHON (Join-Path $RAIZ "manage.py") @args
    if ($LASTEXITCODE -ne 0) {
        Detener "Falló: manage.py $($args -join ' ')"
    }
}

function Obtener-IPs {
    # Direcciones IPv4 de la red local (sin la de bucle ni APIPA).
    Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object {
            $_.IPAddress -notlike "127.*" -and
            $_.IPAddress -notlike "169.254.*" -and
            $_.PrefixOrigin -ne "WellKnown" -and
            $_.InterfaceAlias -notlike "vEthernet*"
        } |
        Select-Object -ExpandProperty IPAddress
}

function Verificar-SQL {
    $sql = Get-Service -Name $SERVICIO_SQL -ErrorAction SilentlyContinue
    if ($null -eq $sql) {
        Detener "No está instalado SQL Server Express (servicio $SERVICIO_SQL)."
    }
    if ($sql.Status -ne "Running") {
        try {
            Start-Service -Name $SERVICIO_SQL
            Escribir-Ok "SQL Server iniciado"
        } catch {
            Detener "SQL Server está detenido y no se pudo iniciar. Inícielo desde 'Servicios' de Windows."
        }
    } else {
        Escribir-Ok "SQL Server en ejecución"
    }
}

function Proceso-Servidor {
    # Proceso de SIGET-ITI que escucha en el puerto, si existe.
    $conexion = Get-NetTCPConnection -LocalPort $PUERTO -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($null -eq $conexion) { return $null }
    return Get-Process -Id $conexion.OwningProcess -ErrorAction SilentlyContinue
}

function Detener-Servidor {
    $tarea = Get-ScheduledTask -TaskName $TAREA_SERVIDOR -ErrorAction SilentlyContinue
    if ($tarea -and $tarea.State -eq "Running") {
        Stop-ScheduledTask -TaskName $TAREA_SERVIDOR
    }
    Start-Sleep -Seconds 1
    $proceso = Proceso-Servidor
    if ($proceso) {
        # Solo se detiene si es SIGET-ITI (waitress o manage.py). El
        # Python del .venv lanza al Python instalado, por eso se mira
        # la línea de comandos y no la ruta del programa.
        $linea = (Get-CimInstance Win32_Process -Filter "ProcessId=$($proceso.Id)").CommandLine
        if ($linea -match "waitress|manage\.py") {
            Stop-Process -Id $proceso.Id -Force
            Start-Sleep -Seconds 1
        } else {
            Detener "El puerto $PUERTO lo usa otro programa ($($proceso.ProcessName)). Ciérrelo o cambie SIGET_PUERTO."
        }
    }
    Escribir-Ok "Servidor detenido"
}

function Iniciar-Servidor {
    $tarea = Get-ScheduledTask -TaskName $TAREA_SERVIDOR -ErrorAction SilentlyContinue
    if ($null -eq $tarea) {
        Escribir-Aviso "No existe la tarea '$TAREA_SERVIDOR'. Ejecute primero 'Instalar servidor.bat'."
        return
    }
    Start-ScheduledTask -TaskName $TAREA_SERVIDOR
    Escribir-Info "Esperando a que el servidor responda..."
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            $r = Invoke-WebRequest -Uri "http://127.0.0.1:$PUERTO/login/" -UseBasicParsing -TimeoutSec 3
            if ($r.StatusCode -eq 200) {
                Escribir-Ok "Servidor funcionando"
                Mostrar-Direcciones
                return
            }
        } catch { }
    }
    Escribir-Aviso "El servidor no respondió. Revise la carpeta servidor\registros."
}

function Mostrar-Direcciones {
    Write-Host ""
    Write-Host "  Abra SIGET-ITI desde cualquier equipo de la red con:" -ForegroundColor White
    foreach ($ip in Obtener-IPs) {
        Write-Host "     http://${ip}:$PUERTO" -ForegroundColor Green
    }
    Write-Host "     http://$($env:COMPUTERNAME):$PUERTO" -ForegroundColor Green
    Write-Host "  En esta misma computadora: http://127.0.0.1:$PUERTO"
}
