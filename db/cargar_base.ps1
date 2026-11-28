# =====================================================================
# Carga la base de datos: primero schema.sql y luego seed.sql.
# Uso (desde la raíz del repositorio, en PowerShell):
#     powershell -ExecutionPolicy Bypass -File db\cargar_base.ps1
#
# Usa la variable DATABASE_URL (cadena ADO.NET de Azure SQL). Si no está
# definida, la lee del archivo .env de la raíz del repositorio.
# Necesita sqlcmd (winget install sqlcmd).
#
# CUIDADO: borra TODAS las tablas y datos y los reemplaza por los de
# ejemplo. La base es compartida: avise al grupo antes de ejecutarlo.
# =====================================================================
$ErrorActionPreference = 'Stop'

$carpetaDb = $PSScriptRoot
$raiz = Split-Path $carpetaDb -Parent

# 1. Obtener DATABASE_URL (variable de entorno o archivo .env).
$cadena = $env:DATABASE_URL
$archivoEnv = Join-Path $raiz '.env'
if ([string]::IsNullOrWhiteSpace($cadena) -and (Test-Path $archivoEnv)) {
    $linea = Get-Content $archivoEnv | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1
    if ($linea) { $cadena = ($linea -replace '^DATABASE_URL=', '').Trim().Trim('"', "'") }
}
if ([string]::IsNullOrWhiteSpace($cadena)) {
    Write-Host 'ERROR: falta DATABASE_URL.' -ForegroundColor Red
    Write-Host 'Defínala con:  $env:DATABASE_URL = "Server=tcp:SERVIDOR.database.windows.net,1433;Initial Catalog=colmado;User ID=USUARIO;Password=CLAVE;Encrypt=True;"'
    Write-Host 'o cree el archivo .env (copie .env.example). Vea docs/guia_equipo.md.'
    exit 1
}

# 2. Separar la cadena "Clave=Valor;Clave=Valor;..." en sus partes.
$partes = @{}
foreach ($par in $cadena -split ';') {
    $i = $par.IndexOf('=')
    if ($i -gt 0) { $partes[$par.Substring(0, $i).Trim().ToLower()] = $par.Substring($i + 1).Trim() }
}
function Get-Parte([string[]]$nombres) {
    foreach ($n in $nombres) { if ($partes.ContainsKey($n)) { return $partes[$n] } }
    return $null
}
$servidor = Get-Parte 'server', 'data source', 'address', 'addr'
$baseDatos = Get-Parte 'initial catalog', 'database'
$usuario = Get-Parte 'user id', 'uid', 'user'
$clave = Get-Parte 'password', 'pwd'
if (-not $servidor -or -not $baseDatos -or -not $usuario -or -not $clave) {
    Write-Host 'ERROR: DATABASE_URL debe tener Server, Initial Catalog, User ID y Password.' -ForegroundColor Red
    exit 1
}
$nombreServidor = (($servidor -replace '^tcp:', '') -split '[,\\]')[0].ToLower()
$esLocal = @('localhost', '127.0.0.1', '.', '(local)') -contains $nombreServidor

# 3. Verificar que sqlcmd esté instalado.
if (-not (Get-Command sqlcmd -ErrorAction SilentlyContinue)) {
    Write-Host 'ERROR: no se encontró sqlcmd. Instálelo con:  winget install sqlcmd   (y abra otra terminal).' -ForegroundColor Red
    exit 1
}

# 4. Pedir confirmación (sin mostrar la contraseña).
Write-Host "Se va a BORRAR y RECARGAR la base '$baseDatos' en: $servidor" -ForegroundColor Yellow
Write-Host 'Todos los datos actuales (los que usa todo el equipo) se reemplazarán por los de ejemplo.'
$respuesta = Read-Host 'Escriba SI para continuar'
if ($respuesta -cne 'SI') {
    Write-Host 'Cancelado. No se cambió nada.'
    exit 0
}

# La clave va por variable de entorno (SQLCMDPASSWORD), no en la línea de comandos.
$env:SQLCMDPASSWORD = $clave
# -b: detenerse ante el primer error   -I: identificadores entre comillas   -f 65001: archivos en UTF-8
$comunes = @('-S', $servidor, '-U', $usuario, '-b', '-I', '-f', '65001')
if ($esLocal) { $comunes += '-C' }   # SQL Server local (Docker): confiar en su certificado autofirmado

try {
    # 5. Solo en local: crear la base si no existe (en Azure se crea desde el portal).
    if ($esLocal) {
        & sqlcmd @comunes -d master -Q "IF DB_ID(N'$baseDatos') IS NULL CREATE DATABASE [$baseDatos];"
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear la base local.' }
    }

    # 6. Ejecutar los scripts.
    foreach ($archivo in 'schema.sql', 'seed.sql') {
        Write-Host "Cargando $archivo..."
        & sqlcmd @comunes -d $baseDatos -i (Join-Path $carpetaDb $archivo)
        if ($LASTEXITCODE -ne 0) { throw "Error al cargar $archivo. Revise el mensaje de arriba." }
    }

    Write-Host 'Listo. Total fiado en la calle (debe ser 3915.00):' -ForegroundColor Green
    & sqlcmd @comunes -d $baseDatos -h -1 -Q 'SET NOCOUNT ON; SELECT SUM(saldo) FROM vista_saldos_clientes;'
}
catch {
    Write-Host "ERROR: $_" -ForegroundColor Red
    exit 1
}
finally {
    Remove-Item Env:SQLCMDPASSWORD -ErrorAction SilentlyContinue
}
