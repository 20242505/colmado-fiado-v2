# Guía del equipo

Cómo trabajamos los cuatro al mismo tiempo: repositorio privado en GitHub, base de datos SQL Server compartida en la nube (Azure SQL) y Live Share para programar juntos.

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

## 3. Crear la base de datos en la nube (Azure SQL) y cargarla

Lo hace **una sola persona** (Eddian). Se usa la **oferta gratis de Azure SQL Database**.

**3.1 Cuenta de Azure**

1. Entrar a https://azure.microsoft.com/free/students/ y activar **Azure for Students** con el correo del ITLA (no pide tarjeta). Si no funciona, la cuenta gratis normal también sirve, pero pide tarjeta.

**3.2 Crear la base**

2. Entrar a https://portal.azure.com, buscar **SQL databases** y clic en **+ Create** (Crear).
3. Si aparece el aviso **«Want to try Azure SQL Database for free?»**, clic en **Apply offer** (Aplicar oferta). Así la base no cuesta nada.
4. Pestaña **Basics**:
   - **Resource group:** *Create new* → `colmado-rg`.
   - **Database name:** `colmado`.
   - **Server:** *Create new*:
     - **Server name:** un nombre único, por ejemplo `colmado-equipo-itla` (quedará `colmado-equipo-itla.database.windows.net`).
     - **Location:** *East US 2* (o la más cercana que ofrezca).
     - **Authentication method:** *Use SQL authentication*. Escribir un **usuario administrador** (por ejemplo `colmadoadmin`) y una **contraseña fuerte**. Guardarla en un lugar seguro: Azure no la vuelve a mostrar.
   - **Behavior when free limit reached:** *Auto-pause the database until next month* (así nunca cobra).
5. Pestaña **Networking**:
   - **Connectivity method:** *Public endpoint*.
   - **Add current client IP address:** *Yes* (permite tu propia computadora).
6. Clic en **Review + create** y luego **Create**. Tarda unos minutos.

**3.3 Permitir a los compañeros (firewall)**

Azure solo deja entrar a las IP autorizadas. Cada compañero que vaya a **correr un servicio** necesita su IP en la lista (quien solo ve por Live Share no la necesita).

7. Cada compañero busca su IP pública en https://www.whatismyip.com y te la envía. (También aparece en el error `Client with IP address 'X.X.X.X' is not allowed`).
8. En el portal: abrir el **servidor** SQL (no la base) → **Security → Networking** → **Firewall rules** → **+ Add a firewall rule**. Nombre (por ejemplo `miguel`), **Start IP** y **End IP** iguales a la IP del compañero. Clic en **Save**.
9. Si el internet de alguien cambia de IP (pasa con muchas compañías de internet al reiniciar el módem), hay que actualizar su regla.

**3.4 Copiar la cadena de conexión**

10. Abrir la **base** `colmado` → **Settings → Connection strings** → pestaña **ADO.NET (SQL authentication)**. Copiar la cadena. Tiene esta forma:
    ```
    Server=tcp:colmado-equipo-itla.database.windows.net,1433;Initial Catalog=colmado;Persist Security Info=False;User ID=colmadoadmin;Password={your_password};MultipleActiveResultSets=False;Encrypt=True;TrustServerCertificate=False;Connection Timeout=30;
    ```
11. Reemplazar `{your_password}` por la contraseña real (sin las llaves `{ }`).
12. Guardar esa cadena en el archivo `.env` (paso 4 de esta guía). **No** pegarla en ningún archivo del repositorio.

**3.5 Cargar el esquema y los datos de ejemplo**

13. Con el script (necesita `sqlcmd` instalado). Desde la raíz del repositorio:
   - Windows:
     ```powershell
     powershell -ExecutionPolicy Bypass -File db\cargar_base.ps1
     ```
   - Mac/Linux:
     ```bash
     bash db/cargar_base.sh
     ```
   El script pide escribir `SI`, ejecuta `schema.sql` y luego `seed.sql`, y al final muestra `3915.00` (el total fiado en la calle del seed).
14. Pasar la cadena a los compañeros **por mensaje privado** (WhatsApp, por ejemplo), nunca por el repositorio ni por un chat público.

> Para un proyecto de clase, los cuatro usan el mismo usuario administrador. Si se filtra la contraseña, cámbiala en el **servidor** → **Reset password** y pasa la cadena nueva.
>
> Para ver las tablas desde VS Code: extensión **SQL Server (mssql)** → **Add Connection** → pegar la misma cadena.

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
  $env:DATABASE_URL = "Server=tcp:SERVIDOR.database.windows.net,1433;Initial Catalog=colmado;User ID=USUARIO;Password=CLAVE;Encrypt=True;"
  ```
- Mac/Linux:
  ```bash
  export DATABASE_URL="Server=tcp:SERVIDOR.database.windows.net,1433;Initial Catalog=colmado;User ID=USUARIO;Password=CLAVE;Encrypt=True;"
  ```
Se pierde al cerrar la terminal.

**C. Permanente en la computadora.**

- Windows (luego cerrar y abrir VS Code y las terminales):
  ```powershell
  [Environment]::SetEnvironmentVariable("DATABASE_URL", "Server=tcp:SERVIDOR.database.windows.net,1433;Initial Catalog=colmado;User ID=USUARIO;Password=CLAVE;Encrypt=True;", "User")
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
   - Front end: clic derecho en un `.html` de `front/` → **Open with Live Server**.
5. Compartir los puertos: en la vista **Live Share**, sección **Shared Servers**, clic en **Share Server…** y escribir `5001` (fiado). Repetir con `5500` (front). Para los otros servicios: `5002` y `5003`.
6. Al terminar, clic en **Stop collaboration session**.

**El invitado:**

1. Abrir el enlace. Se abre VS Code (o el navegador) con el código del anfitrión.
2. Ve y edita los mismos archivos en tiempo real, con el cursor de cada uno identificado por nombre.
3. Los puertos compartidos aparecen en **su propia computadora**: abre en su navegador `http://localhost:5001/swagger` y `http://localhost:5500/front/clientes.html` y ve lo que corre en la máquina del anfitrión.
4. Los cambios hechos en Live Share se guardan en la computadora del **anfitrión**; es él quien hace el commit.

## 6. Flujo de git para el día a día

1. **Antes de empezar**, traer lo último:
   ```powershell
   git pull
   ```
2. **Editar solo tu carpeta** (ver la tabla de roles del README).
3. **Commits pequeños**, uno por cada cosa terminada, con mensaje en español que diga qué hiciste:
   ```powershell
   git add front/clientes.html front/css/clientes.css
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

1. **Nunca subir contraseñas ni el archivo `.env`.** La conexión real solo va en tu `.env` local. Si por error se sube, avisar de inmediato: hay que cambiar la contraseña en Azure (servidor SQL → **Reset password**).
2. **No recargar el seed sin avisar al grupo.** `cargar_base` borra todo y reemplaza los datos que todos están usando.
3. **Avisar en el grupo cuando cambie el esquema de la base** (`db/schema.sql`). Los cambios al esquema los hace Eddian, actualizando también `docs/modelo_datos.md`.
4. Editar solo tu carpeta; si necesitas algo en un archivo ajeno, pídeselo a su dueño.
5. `git pull` antes de empezar y `git pull --rebase` antes de `git push`.

## 8. Aviso sobre la base gratis

En la oferta gratis de Azure SQL, la base **se pausa sola cuando nadie la usa** por un rato. La primera conexión después de eso puede tardar **hasta un minuto** (a veces la primera petición falla con `Database ... is not currently available` y la siguiente funciona). Es normal: el servicio de fiado reintenta solo; si usas otra herramienta, espera y repite.

La oferta gratis incluye un límite de uso al mes. Si se llega al límite, la base se pausa hasta el mes siguiente (por eso se eligió *Auto-pause* al crearla): no cobra, pero deja de responder. Se puede ver el consumo en la página de la base, en **Overview**.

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
