# Guía del equipo

Cómo trabajamos los cuatro al mismo tiempo: repositorio privado en GitHub, base de datos SQL Server en Docker (compartida por Live Share) y Live Share para programar juntos.

Antes de empezar, cada uno instala lo de la sección **Requisitos e instalación** del [README](../README.md).

---

## 1. Crear el repositorio privado e invitar al equipo

Lo hace **una sola persona** (Eddian), que ya tiene el proyecto con su primer commit.

1. Entrar a https://github.com e iniciar sesión.
2. Arriba a la derecha: **+ → New repository**.
3. Nombre: `colmado-fiado`. Marcar **Private**. **No** marcar «Add a README», ni `.gitignore`, ni licencia (ya los tenemos).
4. Clic en **Create repository**.
5. En la terminal, dentro de la carpeta `colmado-fiado`, conectar y subir (cambiar `TU_USUARIO`):
   ```powershell
   git remote add origin https://github.com/TU_USUARIO/colmado-fiado.git
   ```
   ```powershell
   git push -u origin main
   ```
6. Invitar a los compañeros: en el repositorio, **Settings → Collaborators → Add people**, escribir el usuario de GitHub de Miguel, Ian y Pedro, uno por uno.
7. Cada compañero acepta la invitación desde el correo o desde https://github.com/notifications.

> Con la herramienta `gh` todo esto se hace con comandos: ver el final de esta guía.

## 2. Clonar el repositorio

Cada compañero, una sola vez:

1. Abrir una terminal en la carpeta donde quiere guardar el proyecto (por ejemplo, Documentos).
2. Clonar (con el usuario de quien creó el repo):
   ```powershell
   git clone https://github.com/USUARIO_DE_EDDIAN/colmado-fiado.git
   ```
3. Entrar y abrir en VS Code:
   ```powershell
   cd colmado-fiado
   ```
   ```powershell
   code .
   ```
4. La primera vez, configurar su nombre para los commits (si nunca lo hizo):
   ```powershell
   git config --global user.name "Su Nombre"
   ```
   ```powershell
   git config --global user.email "su_correo_de_github@ejemplo.com"
   ```

## 3. Base de datos: SQL Server en Docker + Live Share

No hay base en la nube. Cada uno tiene **SQL Server 2022 en Docker** en su computadora, y cuando trabajamos juntos **Eddian comparte su base por Live Share** para que todos vean los mismos datos en vivo.

| Situación | Qué base usa cada uno |
|---|---|
| Trabajas solo | Tu propio SQL Server en Docker, con los datos de ejemplo. |
| Sesión de Live Share con Eddian | La base de Eddian, por el puerto 1433 que él comparte. Todos ven y cambian los mismos datos. |

La conexión (`DATABASE_URL` en `.env`) es **la misma en los dos casos**: `Server=localhost,1433;...`. Live Share hace que el `localhost,1433` del invitado llegue a la computadora de Eddian.

**3.1 Instalar y levantar SQL Server (cada uno, una sola vez)**

1. Instalar **Docker Desktop** (https://www.docker.com/products/docker-desktop/) y abrirlo. Esperar a que diga *Engine running*.
2. En la raíz del repositorio:
   ```powershell
   docker compose up -d
   ```
   La primera vez descarga SQL Server (~1.5 GB) y tarda unos minutos. Después arranca en segundos.
3. Crear el `.env` (ya trae la conexión local):
   ```powershell
   Copy-Item .env.example .env
   ```
4. Cargar las tablas y los datos de ejemplo (necesita `sqlcmd`):
   ```powershell
   powershell -ExecutionPolicy Bypass -File db\cargar_base.ps1
   ```
   Mac/Linux: `bash db/cargar_base.sh`. Pide escribir `SI`, crea la base `colmado`, ejecuta `schema.sql` y `seed.sql`, y al final muestra `3915.00`.

Cada día, antes de trabajar: abrir Docker Desktop. El contenedor `colmado_sqlserver` vuelve a arrancar solo; si no, `docker compose up -d`. Los datos se guardan aunque apagues la computadora.

**3.2 Trabajar juntos con la base de Eddian (Live Share)**

5. Eddian abre Docker Desktop, inicia Live Share y en **Shared Servers → Share Server…** comparte el puerto **1433** (además de 5001 y 5500 si hace falta; ver paso 5).
6. Cada invitado, **antes** de unirse, apaga su propio SQL Server para liberar su puerto 1433:
   ```powershell
   docker compose stop
   ```
   Si no lo apaga, Live Share le asigna otro puerto (lo muestra en la lista de servidores compartidos) y habría que cambiar `1433` en su `.env`.
7. El invitado se une a la sesión y corre su servicio (por ejemplo el de Miguel en el 5002) con el mismo `.env`: ahora usa la base de Eddian.
8. Al terminar la sesión, el invitado vuelve a su base con `docker compose up -d`.

> Los datos compartidos existen solo en la computadora de Eddian. Si Eddian no está conectado, cada uno trabaja con su copia local, y lo que cambie ahí **no** llega a la base de Eddian. Los cambios de estructura (tablas) siempre se hacen en `db/schema.sql` y se suben a git, para que todos recarguen igual.

> Para ver las tablas desde VS Code: extensión **SQL Server (mssql)** → **Add Connection** → pegar la misma cadena de `.env`.

## 4. Definir la variable `DATABASE_URL`

Los servicios leen la conexión de la variable de entorno `DATABASE_URL`. Hay tres formas; la más cómoda es la A.

**A. Archivo `.env` (recomendado, sirve en Windows y Mac).**

1. En la raíz del repositorio, copiar el ejemplo:
   - Windows: `Copy-Item .env.example .env`
   - Mac/Linux: `cp .env.example .env`
2. Abrir `.env` y dejar la línea así: `DATABASE_URL=` seguido de la cadena real que te pasaron (todo en una sola línea, sin comillas).
3. Listo. El servicio de fiado y los scripts de carga leen `.env` solos. Git **no** sube este archivo (está en `.gitignore`).
4. Los servicios en Python pueden leerlo con `python-dotenv` (ya está en `requirements.txt`). Ojo: pyodbc y JDBC usan otro formato de cadena; tomen de `DATABASE_URL` el servidor, la base, el usuario y la clave.

**B. Solo para la terminal actual.**

- Windows (PowerShell):
  ```powershell
  $env:DATABASE_URL = "Server=localhost,1433;Initial Catalog=colmado;User ID=sa;Password=Colmado_Local_2026;TrustServerCertificate=True;"
  ```
- Mac/Linux:
  ```bash
  export DATABASE_URL="Server=localhost,1433;Initial Catalog=colmado;User ID=sa;Password=Colmado_Local_2026;TrustServerCertificate=True;"
  ```
Se pierde al cerrar la terminal.

**C. Permanente en la computadora.**

- Windows (luego cerrar y abrir VS Code y las terminales):
  ```powershell
  [Environment]::SetEnvironmentVariable("DATABASE_URL", "Server=localhost,1433;Initial Catalog=colmado;User ID=sa;Password=Colmado_Local_2026;TrustServerCertificate=True;", "User")
  ```
- Mac (zsh): agregar la línea `export DATABASE_URL="..."` al final de `~/.zshrc` y abrir una terminal nueva.

Comprobar que quedó definida:
- Windows: `echo $env:DATABASE_URL`
- Mac/Linux: `echo $DATABASE_URL`

## 5. Trabajar en tiempo real con Live Share

**El anfitrión** (quien tiene el código corriendo):

1. Instalar la extensión **Live Share** en VS Code y abrir la carpeta `colmado-fiado`.
2. Clic en **Live Share** en la barra azul de abajo (o en la vista Live Share de la izquierda). Iniciar sesión con GitHub o Microsoft la primera vez.
3. Se copia un enlace de invitación. Enviarlo por WhatsApp a los compañeros.
4. Correr lo que se quiere mostrar:
   - Servicio de fiado: `dotnet run --project Fiado.Api --launch-profile http` (desde `servicios/fiado/`).
   - Servicio de inventario: `.\venv\Scripts\python.exe -m uvicorn app.main:app --port 5002` (desde `servicios/inventario_ventas_proveedores/`).
   - Front end: clic derecho en un `.html` de `frontend/` → **Open with Live Server**.
5. Compartir los puertos: en la vista **Live Share**, sección **Shared Servers**, clic en **Share Server…** y escribir `1433` (base de datos). Repetir con `5001` (fiado) y `5500` (front). Para los otros servicios: `5002` y `5003`.
6. Al terminar, clic en **Stop collaboration session**.

**El invitado:**

1. Abrir el enlace. Se abre VS Code (o el navegador) con el código del anfitrión.
2. Ve y edita los mismos archivos en tiempo real, con el cursor de cada uno identificado por nombre.
3. Los puertos compartidos aparecen en **su propia computadora**: abre en su navegador `http://localhost:5001/swagger` y `http://localhost:5500/frontend/clientes.html` y ve lo que corre en la máquina del anfitrión.
4. Los cambios hechos en Live Share se guardan en la computadora del **anfitrión**; es él quien hace el commit.

## 6. Flujo de git para el día a día

1. **Antes de empezar**, traer lo último:
   ```powershell
   git pull
   ```
2. **Editar solo tu carpeta** (ver la tabla de roles del README).
3. **Commits pequeños**, uno por cada cosa terminada, con mensaje en español que diga qué hiciste:
   ```powershell
   git add frontend/clientes.html frontend/css/clientes.css
   ```
   ```powershell
   git commit -m "Agrega formulario de registro de cliente"
   ```
   Mejor `git add` con los archivos tuyos que `git add .`, para no subir algo ajeno por error.
4. **Antes de subir**, traer los cambios de los demás y poner los tuyos encima:
   ```powershell
   git pull --rebase
   ```
   ```powershell
   git push
   ```
5. **Si aparece un conflicto** (git dice `CONFLICT` en un archivo):
   1. No te asustes; no se perdió nada.
   2. Abre el archivo en VS Code. Verás bloques marcados con `<<<<<<<`, `=======` y `>>>>>>>`, con botones **Accept Current / Accept Incoming / Accept Both**.
   3. Si el archivo **no es tuyo**, elige la versión del compañero y avísale.
   4. Deja el archivo como debe quedar, guárdalo y continúa:
      ```powershell
      git add nombre_del_archivo
      ```
      ```powershell
      git rebase --continue
      ```
   5. Si te enredas, vuelve a como estabas antes del `pull` y pide ayuda en el grupo:
      ```powershell
      git rebase --abort
      ```
   Como cada uno edita solo su carpeta, los conflictos deberían ser raros.

## 7. Reglas de oro

1. **Nunca subir contraseñas ni el archivo `.env`.** La conexión real solo va en tu `.env` local. Hoy solo contiene la clave de desarrollo de Docker, pero si algún día se usa una base en la nube, su contraseña real tampoco puede llegar a GitHub.
2. **No recargar el seed sin avisar al grupo.** `cargar_base` borra todo y reemplaza los datos que todos están usando.
3. **Avisar en el grupo cuando cambie el esquema de la base** (`db/schema.sql`). Los cambios al esquema los hace Eddian, actualizando también `docs/modelo_datos.md`.
4. Editar solo tu carpeta; si necesitas algo en un archivo ajeno, pídeselo a su dueño.
5. `git pull` antes de empezar y `git pull --rebase` antes de `git push`.

## 8. Aviso sobre la base compartida

La base compartida vive en la computadora de Eddian: **solo está disponible mientras él tenga Docker Desktop abierto y la sesión de Live Share activa**. Si se desconecta, los servicios de los invitados empiezan a fallar con `A network-related or instance-specific error`: hay que esperar a que vuelva o pasar a la base local (`docker compose up -d`).

La primera vez que se levanta SQL Server en Docker tarda unos 20 segundos en aceptar conexiones; si el script o el servicio fallan justo después de `docker compose up -d`, espera y repite.

---

## Anexo: crear y subir el repositorio con `gh`

Si tienes instalada la herramienta GitHub CLI (`gh --version`), desde la carpeta `colmado-fiado`:

```powershell
gh auth login
```
```powershell
gh repo create colmado-fiado --private --source=. --remote=origin --push
```

Invitar a cada compañero (cambiar `TU_USUARIO` y `USUARIO_COMPANERO`):

```powershell
gh api -X PUT repos/TU_USUARIO/colmado-fiado/collaborators/USUARIO_COMPANERO -f permission=push
```
