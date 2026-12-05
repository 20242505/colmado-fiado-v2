# Instalación y despliegue de Mi Colmado

## Supabase

Usa un proyecto separado para pruebas. Desde la rama que se va a ejecutar, consulta las migraciones y comprueba el proyecto vinculado antes de aplicar cambios.

~~~sh
npx supabase@3.5.0 link --project-ref <referencia-del-proyecto>
npx supabase@3.5.0 migration list --remote
npx supabase@3.5.0 db push --remote
~~~

En una conexión administrativa, crea un usuario de aplicación con permisos limitados. En `psql`, `\password` solicita la contraseña de forma interactiva.

~~~sql
CREATE ROLE colmado_app LOGIN;
GRANT colmado_runtime TO colmado_app;
\password colmado_app
~~~

En **Connect** toma la URI del pooler de Supabase. Usa `colmado_app.<referencia-del-proyecto>` como usuario y la contraseña de ese rol codificada para la URI. Guarda la conexión en `COLMADO_DATABASE_URL`. El servidor usa el esquema privado `colmado`.

## Cuenta de propietario y ejecución local

Sigue el [arranque local del README](../README.md#ejecutar-en-local). Crea la primera cuenta desde la terminal y gestiona las cuentas de Caja e Inventario desde la app. Mantén las conexiones y contraseñas en el entorno local o en los secretos de Vercel.

## Vercel y GitHub

Vercel está conectado al repositorio escolar con FastAPI en la raíz. La rama `main` actualiza el dominio principal. La rama `feature/erp-financiero-v3` actualiza la [vista previa V3](https://colmado-fiado-v2-git-feature-erp-financiero-v3-20242505.vercel.app/) y usa su propia base de pruebas.

1. Configura `COLMADO_DATABASE_URL` como secreto para el entorno que se va a desplegar.
2. Verifica `/api/salud`, el inicio de sesión y una operación de inventario o caja en ese entorno.
3. Para promover un cambio de esquema, consulta el [plan de migración de la V3](https://github.com/20242505/colmado-fiado-v2/blob/feature/erp-financiero-v3/docs/erp-v3/MIGRATION_PLAN.md).

El historial de scripts SQL se mantiene en [supabase/migrations](../supabase/migrations).
