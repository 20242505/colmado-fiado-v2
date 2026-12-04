# Guía del equipo

## Configurar la base de datos en Supabase

Desde la raíz del repositorio, vincula el proyecto escolar y aplica la migración con Supabase CLI 3.5.0.

~~~sh
npx supabase@3.5.0 link --project-ref <referencia-del-proyecto>
npx supabase@3.5.0 db push --remote
~~~

La migración conserva el modelo de clientes, ventas, abonos, compras y cierres. Inicializa los dos roles y la configuración básica. Para incorporar registros de una instalación anterior de SQL Server, exporta sus datos y revísalos antes de ejecutar una importación separada. La migración de esquema no transfiere datos de otra base ni crea cuentas de demostración.

En una conexión administrativa al proyecto ejecuta lo siguiente para crear un login de aplicación. En `psql`, `\password` solicita la contraseña sin escribirla en el comando.

~~~sql
CREATE ROLE colmado_app LOGIN;
GRANT colmado_runtime TO colmado_app;
\password colmado_app
~~~

En la ventana **Connect** de Supabase toma como base la URI del **Transaction pooler**. Usa `colmado_app.<referencia-del-proyecto>` como usuario y la contraseña de ese rol codificada para la URI. Guarda la conexión completa en `COLMADO_DATABASE_URL`. El esquema `colmado` se usa desde el servidor y queda fuera de los esquemas expuestos por la API de datos de Supabase.

## Crear el primer dueño

Configura `COLMADO_DATABASE_URL` en el entorno local y ejecuta el comando de creación del primer dueño del [README](../README.md). El acceso de usuarios usa contraseña y una cookie de sesión de FastAPI. Los hashes de contraseña y los hashes de sesión quedan en PostgreSQL.

## Publicar en Vercel

1. Importa el repositorio escolar con el preset **FastAPI** y usa la raíz del repositorio.
2. Configura `COLMADO_DATABASE_URL` como variable sensible del entorno que se desplegará. Usa una base separada para las vistas previas que necesiten datos.
3. Abre `/api/salud` en el despliegue y verifica el inicio de sesión, inventario y caja. Las páginas y la API se sirven en el mismo dominio.

## Trabajar en el repositorio

Crea una rama por cambio y compárala con `main` antes de integrarla. Propón los cambios de base como nuevas migraciones y usa bases independientes para desarrollo y producción. El archivo `.env` local y las contraseñas quedan fuera de Git.
