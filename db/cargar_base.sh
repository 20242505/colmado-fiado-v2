#!/usr/bin/env bash
# =====================================================================
# Carga la base de datos: primero schema.sql y luego seed.sql.
# Uso (desde la raíz del repositorio):   bash db/cargar_base.sh
#
# Usa la variable DATABASE_URL (cadena ADO.NET de Azure SQL). Si no está
# definida, la lee del archivo .env de la raíz del repositorio.
# Necesita sqlcmd (Mac: brew install sqlcmd).
#
# CUIDADO: borra TODAS las tablas y datos y los reemplaza por los de
# ejemplo. La base es compartida: avise al grupo antes de ejecutarlo.
# =====================================================================
set -euo pipefail

CARPETA_DB="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(dirname "$CARPETA_DB")"

# 1. Obtener DATABASE_URL (variable de entorno o archivo .env).
if [ -z "${DATABASE_URL:-}" ] && [ -f "$RAIZ/.env" ]; then
    DATABASE_URL="$(grep -E '^DATABASE_URL=' "$RAIZ/.env" | head -n 1 | cut -d '=' -f 2- | tr -d '"'"'"'\r')"
fi
if [ -z "${DATABASE_URL:-}" ]; then
    echo "ERROR: falta DATABASE_URL."
    echo "Defínala con:  export DATABASE_URL=\"Server=tcp:SERVIDOR.database.windows.net,1433;Initial Catalog=colmado;User ID=USUARIO;Password=CLAVE;Encrypt=True;\""
    echo "o cree el archivo .env (copie .env.example). Vea docs/guia_equipo.md."
    exit 1
fi

# 2. Sacar una parte de la cadena "Clave=Valor;..." (sin distinguir mayúsculas).
parte() {
    local nombre
    for nombre in "$@"; do
        local valor
        valor="$(echo "$DATABASE_URL" | tr ';' '\n' | grep -i "^[[:space:]]*$nombre[[:space:]]*=" | head -n 1 | cut -d '=' -f 2- | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' || true)"
        if [ -n "$valor" ]; then echo "$valor"; return; fi
    done
}
SERVIDOR="$(parte "Server" "Data Source" "Address")"
BASE="$(parte "Initial Catalog" "Database")"
USUARIO="$(parte "User ID" "UID" "User")"
CLAVE="$(parte "Password" "PWD")"
if [ -z "$SERVIDOR" ] || [ -z "$BASE" ] || [ -z "$USUARIO" ] || [ -z "$CLAVE" ]; then
    echo "ERROR: DATABASE_URL debe tener Server, Initial Catalog, User ID y Password."
    exit 1
fi
NOMBRE_SERVIDOR="$(echo "${SERVIDOR#tcp:}" | cut -d ',' -f 1 | cut -d '\' -f 1 | tr '[:upper:]' '[:lower:]')"

# 3. Verificar que sqlcmd esté instalado.
if ! command -v sqlcmd >/dev/null 2>&1; then
    echo "ERROR: no se encontró sqlcmd. Mac: brew install sqlcmd. Vea 'Requisitos e instalación' en README.md."
    exit 1
fi

# 4. Pedir confirmación (sin mostrar la contraseña).
echo "Se va a BORRAR y RECARGAR la base '$BASE' en: $SERVIDOR"
echo "Todos los datos actuales (los que usa todo el equipo) se reemplazarán por los de ejemplo."
read -r -p "Escriba SI para continuar: " RESPUESTA
if [ "$RESPUESTA" != "SI" ]; then
    echo "Cancelado. No se cambió nada."
    exit 0
fi

# La clave va por variable de entorno (SQLCMDPASSWORD), no en la línea de comandos.
export SQLCMDPASSWORD="$CLAVE"
# -b: detenerse ante el primer error   -I: identificadores entre comillas   -f 65001: archivos en UTF-8
COMUNES=(-S "$SERVIDOR" -U "$USUARIO" -b -I -f 65001)
case "$NOMBRE_SERVIDOR" in
    localhost|127.0.0.1|.|"(local)")
        COMUNES+=(-C)   # SQL Server local (Docker): confiar en su certificado autofirmado
        # 5. Solo en local: crear la base si no existe (en Azure se crea desde el portal).
        sqlcmd "${COMUNES[@]}" -d master -Q "IF DB_ID(N'$BASE') IS NULL CREATE DATABASE [$BASE];"
        ;;
esac

# 6. Ejecutar los scripts.
echo "Cargando schema.sql..."
sqlcmd "${COMUNES[@]}" -d "$BASE" -i "$CARPETA_DB/schema.sql"
echo "Cargando seed.sql..."
sqlcmd "${COMUNES[@]}" -d "$BASE" -i "$CARPETA_DB/seed.sql"

echo "Listo. Total fiado en la calle (debe ser 3915.00):"
sqlcmd "${COMUNES[@]}" -d "$BASE" -h -1 -Q "SET NOCOUNT ON; SELECT SUM(saldo) FROM vista_saldos_clientes;"
unset SQLCMDPASSWORD
