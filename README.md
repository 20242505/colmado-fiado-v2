# Sistema para colmados (fiado y reposición inteligente)

Proyecto final de **Análisis y Diseño de Sistemas** — Tecnólogo en Desarrollo de Software, ITLA (República Dominicana).

Un sistema que le da al colmadero control sobre el **fiado**, el **inventario** y el **dinero del día**. No es un punto de venta más: le da estabilidad económica, capacidad de planificar y menos pérdidas.

## Problemas que resuelve

| # | Problema real del colmadero | Cómo lo resuelve el sistema |
|---|---|---|
| 1 | **El fiado vive en una libreta:** se pierden apuntes y nadie sabe cuánto hay en la calle. | Saldo, historial y límite de crédito por cliente, con aviso de atrasos y total fiado en la calle. |
| 2 | **Se agota lo que más se vende:** el colmadero se entera cuando el cliente lo pide. | Alerta de reposición (existencia ≤ mínima) y sugerencia de qué pedir. |
| 3 | **No saben cuánto ganan:** el dinero del negocio se mezcla con el de la casa. | Cierre diario con ventas, gastos (separando negocio y casa), fiado y ganancia. |
| 4 | **Dependen de estar siempre presentes.** | Un empleado atiende con permisos limitados (fía dentro del límite) y el dueño revisa el cierre sin estar. |
| 5 | **Pedidos y deudas con proveedores de memoria.** | Registro de compras, pagos y recordatorios por fecha de vencimiento. |

**Actores:** Dueño (principal), Empleado/cajero. **Interesados:** Cliente con fiado, Proveedor, Familia del dueño.

**Fuera de alcance por ahora:** facturación con NCF/DGII, pagos electrónicos, varias sucursales, apps móviles.

## Equipo y roles

| Integrante | Área | Lenguaje | Carpetas y archivos que le tocan |
|---|---|---|---|
| **Eddian Hernández** | Back end: fiado y clientes + diseño de la base de datos | C# (ASP.NET Core + EF Core) | `db/` (todo), `servicios/fiado/`, `docker-compose.yml`, `.env.example`, `docs/modelo_datos.md`, `docs/casos_de_uso_fiado.md`, `docs/reglas_fiado.md`, `docs/api_fiado.md`, `docs/guia_equipo.md`, este `README.md` |
| **Miguel Ángel** | Back end: inventario, ventas de contado y proveedores | Python o Java (a elegir) | `servicios/inventario_ventas_proveedores/`, `docs/casos_de_uso_inventario_ventas_proveedores.md` |
| **Ian Lara** | Front end: fiado/clientes y caja; diagrama de casos de uso | HTML + CSS + JS | `frontend/clientes.html`, `frontend/estado_cuenta.html`, `frontend/venta_caja.html`, sus `frontend/css/*.css`, `docs/diagrama_casos_de_uso.md` |
| **Pedro Eusebio** | Front end: inventario, cierre, login y usuarios; presentación del avance | HTML + CSS + JS | `frontend/inventario.html`, `frontend/cierre_diario.html`, `frontend/login.html`, `frontend/usuarios.html`, sus `frontend/css/*.css` y `frontend/js/*.js`, `docs/casos_de_uso_cierre_y_usuarios.md` |
| **Pedro Eusebio** | Back end: cierre diario, gastos y login/usuarios | Python (FastAPI) | `servicios/cierre_usuarios/` |

## Puertos fijos

| Pieza | Puerto | URL |
|---|---|---|
| Servicio de fiado (C#) | **5001** | `http://localhost:5001/swagger` |
| Servicio de inventario, ventas y proveedores | **5002** | `http://localhost:5002` |
| Servicio de cierre diario y usuarios | **5003** | `http://localhost:5003` |
| Front end (Live Server de VS Code) | **5500** | `http://localhost:5500/frontend/login.html` |

## Estructura de carpetas

```
colmado-fiado/
├── README.md
├── .env.example                    Ejemplo FALSO de DATABASE_URL (copiar como .env)
├── .gitignore                      Excluye .env, bin/, obj/, venv/, target/...
├── docker-compose.yml              Base local opcional, para trabajar sin internet (Eddian)
├── db/                             (Eddian)
│   ├── schema.sql                  Esquema completo de TODO el sistema (fuente de verdad)
│   ├── seed.sql                    Datos de ejemplo: 10 clientes, 30 productos, ventas y abonos
│   ├── cargar_base.ps1             Carga schema + seed en la base de DATABASE_URL (Windows)
│   └── cargar_base.sh              Lo mismo para Mac/Linux
├── docs/
│   ├── guia_equipo.md              GitHub, SQL Server en Docker, DATABASE_URL, Live Share y flujo de git (Eddian)
│   ├── modelo_datos.md             Diagrama ER (Mermaid) + diccionario de datos (Eddian)
│   ├── casos_de_uso_fiado.md       6 casos de uso de fiado (Eddian)
│   ├── reglas_fiado.md             Reglas de negocio y decisiones (Eddian)
│   ├── api_fiado.md                Endpoints del servicio de fiado (Eddian)
│   ├── diagrama_casos_de_uso.md    (Ian)
│   ├── casos_de_uso_inventario_ventas_proveedores.md   (Miguel)
│   └── casos_de_uso_cierre_y_usuarios.md               (Pedro)
├── frontend/
│   ├── clientes.html  estado_cuenta.html  venta_caja.html          (Ian)
│   ├── inventario.html  cierre_diario.html  login.html  usuarios.html   (Pedro)
│   ├── css/  un .css por página, mismo nombre (base.css lo comparten las de Pedro)
│   └── js/   app.js común y un .js por página de Pedro
└── servicios/
    ├── fiado/                      (Eddian) C#, puerto 5001
    │   ├── Fiado.slnx
    │   ├── Fiado.Api/
    │   │   ├── Program.cs              Configuración: BD, CORS, Swagger
    │   │   ├── Modelos/Entidades.cs    Entidades EF Core = tablas de schema.sql
    │   │   ├── Datos/                  DbContext y lectura de DATABASE_URL
    │   │   ├── Dtos/Dtos.cs            Formato JSON de entrada y salida
    │   │   ├── Servicios/              Lógica de negocio (ServicioFiado, ServicioClientes...)
    │   │   └── Controladores/          Rutas HTTP
    │   └── Fiado.Pruebas/              Pruebas xUnit
    ├── inventario_ventas_proveedores/  (Miguel) Python, puerto 5002
    └── cierre_usuarios/                (Pedro) Python, puerto 5003: login, usuarios, gastos y cierre
```

## Arquitectura

```
   frontend/ (HTML + CSS + JS, Live Server :5500)
          │  HTTP / JSON
          ▼
 ┌─────────────────┐  ┌───────────────────────────────┐  ┌──────────────────────┐
 │ servicios/fiado │  │ servicios/inventario_ventas_  │  │ servicios/cierre_    │
 │ C# :5001        │  │ proveedores :5002 (Python)    │  │ usuarios :5003       │
 └────────┬────────┘  └───────────────┬───────────────┘  └──────────┬───────────┘
          └───────────────────────────┼─────────────────────────────┘
                                      ▼  DATABASE_URL
                     SQL Server 2022 en Docker (puerto 1433); en equipo se comparte por Live Share
                     esquema: db/schema.sql
```

- **SQL Server 2022 en Docker.** Cada uno tiene el suyo para trabajar solo; cuando trabajan juntos, Eddian comparte su puerto **1433** por Live Share y todos usan la misma base, con los mismos datos en vivo. Todas las tablas están en `db/schema.sql`. Ningún servicio crea tablas por su cuenta; si alguien necesita un cambio, se pide a Eddian y se actualiza `schema.sql` y `docs/modelo_datos.md`.
- **La conexión nunca va en el código:** cada servicio la lee de la variable de entorno `DATABASE_URL` (o del archivo `.env`, que git no sube). Contiene una cadena **ADO.NET** (`Server=localhost,1433;Initial Catalog=colmado;User ID=sa;Password=...;TrustServerCertificate=True;`). C# la usa tal cual; los servicios en Python (pyodbc) o Java (JDBC) deben armar su propia cadena con esos mismos datos.
- **Un servicio REST por módulo**, cada uno en su carpeta, en su lenguaje y en su puerto fijo.
- **Front en HTML, CSS y JavaScript** (sin frameworks). Las páginas llaman a las APIs con `fetch` y JSON. Todas están conectadas a sus servicios. Toda página exige iniciar sesión (`login.html`); la sesión dice quién hace cada operación.

## Requisitos e instalación

### Herramientas

| Herramienta | Para qué sirve | Quién la necesita | Versión mínima | Verificar |
|---|---|---|---|---|
| Git | Control de versiones y GitHub | Todos | 2.40 | `git --version` |
| VS Code | Editor, Live Share y Live Server | Todos | 1.90 | `code --version` |
| .NET SDK | Compilar y correr el servicio de fiado | Eddian (y quien quiera correr fiado) | **10.0.403** (la usada en el proyecto) | `dotnet --version` |
| Python + pip | Servicio en Python (si se elige) | Miguel / responsable de cierre | 3.11 | `python --version` (Mac: `python3 --version`) |
| JDK + Maven | Servicio en Java (si se elige) | Miguel / responsable de cierre | JDK 17, Maven 3.9 | `java -version` y `mvn -version` |
| `sqlcmd` (cliente de SQL Server) | Cargar la base con el script y consultarla | Quien cargue la base (al menos Eddian) | 1.8 (la versión nueva, «go-sqlcmd») | `sqlcmd --version` |
| ODBC Driver 18 for SQL Server | Que Python (pyodbc) se conecte a SQL Server (si no está, los servicios usan el driver «SQL Server» que trae Windows) | Servicios en Python | 18 | Windows: aparece en «Orígenes de datos ODBC» → Controladores |
| Docker Desktop | Correr SQL Server 2022 (la base de datos) | Todos los que corran un servicio (al menos Eddian) | 4.30 | `docker --version` |

Descargas:
- Git: https://git-scm.com/downloads
- VS Code: https://code.visualstudio.com/
- .NET SDK 10: https://dotnet.microsoft.com/download
- Python: https://www.python.org/downloads/ (en Windows marcar «Add python.exe to PATH»)
- JDK 17 (Temurin): https://adoptium.net/ y Maven: https://maven.apache.org/download.cgi
- `sqlcmd`: en Windows `winget install sqlcmd` (luego abrir otra terminal); en Mac `brew install sqlcmd`. Más info: https://learn.microsoft.com/sql/tools/sqlcmd/go-sqlcmd-utility
- ODBC Driver 18 (solo Python): https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server
- Docker Desktop: https://www.docker.com/products/docker-desktop/

### Extensiones de VS Code

| Extensión | Para qué |
|---|---|
| **Live Share** (Microsoft) | Programar juntos en tiempo real y compartir puertos |
| **Live Server** (Ritwick Dey) | Servir el front end en `http://localhost:5500` |
| **C# Dev Kit** (Microsoft) | Trabajar con el servicio de fiado |
| **Python** (Microsoft) | Si el servicio se hace en Python |
| **Extension Pack for Java** (Microsoft) | Si el servicio se hace en Java |
| **SQL Server (mssql)** (Microsoft) | Opcional: ver tablas y hacer consultas a SQL Server desde VS Code |

### Verificar la instalación

```powershell
git --version
```
```powershell
dotnet --version
```
```powershell
python --version
```
(En Mac/Linux: `python3 --version`)
```powershell
java -version
```
```powershell
mvn -version
```
```powershell
sqlcmd --version
```

Cada uno solo necesita lo de su parte: los de front end, Git + VS Code + extensiones; Eddian, además .NET y `sqlcmd`; Miguel, Python (+ ODBC Driver 18) **o** JDK + Maven.

### Dependencias de cada servicio

**Servicio de fiado (C#)** — desde `servicios/fiado/`:

```powershell
dotnet restore
```

Paquetes (tomados de los `.csproj`):

| Proyecto | Paquete | Versión |
|---|---|---|
| Fiado.Api | Microsoft.EntityFrameworkCore | 10.0.15 |
| Fiado.Api | Microsoft.EntityFrameworkCore.SqlServer | 10.0.15 |
| Fiado.Api | Swashbuckle.AspNetCore (Swagger) | 11.0.1 |
| Fiado.Pruebas | Microsoft.EntityFrameworkCore.InMemory | 10.0.15 |
| Fiado.Pruebas | Microsoft.NET.Test.Sdk | 17.14.1 |
| Fiado.Pruebas | xunit | 2.9.3 |
| Fiado.Pruebas | xunit.runner.visualstudio | 3.1.4 |

**Servicios en Python** (`requirements.txt`: fastapi, uvicorn, sqlalchemy, pyodbc, python-dotenv; pyodbc necesita el ODBC Driver 18 instalado). Desde la carpeta del servicio:

Windows (PowerShell):
```powershell
python -m venv venv
```
```powershell
.\venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements.txt
```

Mac/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Servicios en Java** (`pom.xml`: Spring Boot web + data-jpa + driver de SQL Server `mssql-jdbc`). Desde la carpeta del servicio:

```powershell
mvn install
```

> En `servicios/inventario_ventas_proveedores/` y `servicios/cierre_usuarios/` están los dos archivos (Python y Java). Cuando el responsable elija lenguaje, borra el que no use.

## Arranque rápido

Para ver todo funcionando en tu computadora:

1. **Levantar SQL Server** (con Docker Desktop abierto), desde la raíz:
   ```powershell
   docker compose up -d
   ```
   La primera vez descarga ~1.5 GB. SQL Server tarda unos 20 segundos en aceptar conexiones.
2. **Definir `DATABASE_URL`.** Copia `.env.example` como `.env` en la raíz (ya trae la conexión local):
   ```powershell
   Copy-Item .env.example .env
   ```
   Otras formas de definirla: [docs/guia_equipo.md](docs/guia_equipo.md), paso 4.
3. **Cargar la base (la primera vez, o para volver a los datos de ejemplo).** Desde la raíz:
   ```powershell
   powershell -ExecutionPolicy Bypass -File db\cargar_base.ps1
   ```
   En Mac/Linux: `bash db/cargar_base.sh`. Pide escribir `SI` porque borra y reemplaza los datos. Al final debe mostrar `3915.00`.
4. **Correr el servicio de fiado** desde `servicios/fiado/`:
   ```powershell
   dotnet run --project Fiado.Api --launch-profile http
   ```
   Abre `http://localhost:5001/swagger` y prueba `GET /api/clientes`. Debe listar los 10 clientes del seed.
5. **Correr el servicio de inventario** (lo usa la caja para el catálogo de productos) desde `servicios/inventario_ventas_proveedores/`, con el `venv` ya creado (ver arriba):
   ```powershell
   .\venv\Scripts\python.exe -m uvicorn app.main:app --port 5002
   ```
   El puerto va siempre en el comando: sin `--port 5002`, uvicorn usa el 8000 y el front no lo encuentra. Abre `http://localhost:5002/docs` para ver sus endpoints.
6. **Correr el servicio de cierre y usuarios** (login, usuarios, gastos, cierre) desde `servicios/cierre_usuarios/`, con su `venv`:
   ```powershell
   .\venv\Scripts\python.exe -m uvicorn app.main:app --port 5003
   ```
   Usuarios de prueba (están en `db/seed.sql`): **rafael / rafael123** (dueño) y **kelvin / kelvin123** (empleado).
7. **Abrir el front end:** en VS Code, abre la carpeta `colmado-fiado`, clic derecho sobre `frontend/login.html` → **Open with Live Server**. Se abre en `http://localhost:5500/frontend/login.html` (o `127.0.0.1:5500`, que también está permitido en CORS).
8. **Compartir por Live Share:** el anfitrión (Eddian) inicia Live Share, abre **Live Share → Shared Servers → Share Server…** y comparte el puerto **1433** (base de datos), el **5001** (fiado), el **5002** (inventario), el **5003** (cierre y usuarios) y el **5500** (front). Los invitados apagan antes su propio SQL Server (`docker compose stop`) y luego usan `localhost:1433`, `http://localhost:5001/swagger` y `http://localhost:5500/...` como si corrieran en su propia computadora. Detalle en [docs/guia_equipo.md](docs/guia_equipo.md), pasos 3.2 y 5.

**Pruebas del servicio de fiado** (no necesitan base de datos, usan una en memoria). Desde `servicios/fiado/`:

```powershell
dotnet test
```

Para borrar la base de tu computadora por completo: `docker compose down -v` (luego `docker compose up -d` y cargar de nuevo).

## Problemas comunes

| Síntoma | Causa | Solución |
|---|---|---|
| `ERROR AL ARRANCAR EL SERVICIO DE FIADO ... Falta la variable de entorno DATABASE_URL` | No existe `.env` ni la variable | Crea `.env` desde `.env.example`, o define la variable (guía, paso 4). Si la definiste con `$env:` en otra ventana, no aplica: se define por ventana. |
| `Failed to bind to address http://127.0.0.1:5001: address already in use` | Otro programa (u otra copia del servicio) usa el puerto | Cierra la otra terminal con `Ctrl+C`. En Windows, para ver quién lo usa: `netstat -ano | findstr :5001`. |
| `A network-related or instance-specific error occurred` / `Login timeout expired` | SQL Server no está corriendo: Docker Desktop cerrado, contenedor detenido, o (en Live Share) Eddian se desconectó | Abre Docker Desktop y ejecuta `docker compose up -d`. Si apenas arrancó, espera 20 segundos. En Live Share, pide a Eddian que comparta de nuevo el puerto 1433. |
| `Bind for 0.0.0.0:1433 failed: port is already allocated` | Otro SQL Server ya usa el puerto 1433 (por ejemplo uno instalado en Windows) | Detén el otro SQL Server, o cambia en `docker-compose.yml` `"1433:1433"` por `"1434:1433"` y en `.env` `localhost,1434`. |
| Error de certificado (`The certificate chain was issued by an authority that is not trusted`) | La cadena no apunta a `localhost` y el servidor no tiene certificado válido | Usa la cadena de `.env.example` (`Server=localhost,1433;...`). El servicio solo confía en el certificado de SQL Server cuando es local. |
| `Login failed for user 'sa'` | Clave distinta a la de `docker-compose.yml`, o la base `colmado` todavía no existe | Copia de nuevo `.env.example` y corre `db\cargar_base.ps1` (crea la base). |
| En el navegador: `blocked by CORS policy` | La página no se abrió desde Live Server en el puerto 5500 | Abre la página con Live Server (`localhost:5500` o `127.0.0.1:5500`), no haciendo doble clic en el archivo. |
| `sqlcmd: no se reconoce como comando` | Falta `sqlcmd` o la terminal se abrió antes de instalarlo | `winget install sqlcmd` y abre una terminal nueva. |
| El script `.ps1` no deja ejecutarse | Política de ejecución de Windows | Ejecútalo con `powershell -ExecutionPolicy Bypass -File db\cargar_base.ps1`. |

## Trabajo en equipo

Repositorio privado en GitHub, una carpeta por persona, SQL Server en Docker compartido por Live Share para programar juntos. Todo el paso a paso (crear el repo, invitar, SQL Server en Docker, `DATABASE_URL`, Live Share, flujo de git y reglas de oro) está en **[docs/guia_equipo.md](docs/guia_equipo.md)**.

## Convenciones del equipo

1. **Todo en español:** tablas, columnas, variables, comentarios y documentación.
2. **Base de datos:** nombres en minúsculas con guion bajo (`detalle_venta`, `id_cliente`), montos en `DECIMAL(12,2)`, textos en `NVARCHAR`, fechas en UTC. `db/schema.sql` (T-SQL de SQL Server) es la única fuente de verdad.
3. **Una carpeta por módulo** (`servicios/<modulo>/`), cada uno con su propio servicio REST y su puerto fijo.
4. **No editar archivos de otros.** Si necesitas algo en un archivo ajeno, pídeselo a su responsable.
5. **Rutas REST** con prefijo `/api/`, en minúsculas y con guion (`/api/clientes/{id}/estado-cuenta`).
6. **Errores** en JSON con `{ "codigo", "mensaje" }` (ver `docs/api_fiado.md`).
7. **Conexión a la base** siempre por `DATABASE_URL`; nunca contraseñas en el código ni en git.
8. **Casos de uso** con el formato de la profesora: actor principal; interesados y objetivos (mínimo 5); precondiciones; postcondiciones; escenario principal numerado; flujos alternativos.

## Casos de uso por módulo

| Módulo | Caso de uso | Responsable |
|---|---|---|
| Usuarios | CU-U01 Iniciar sesión | Pedro |
| Usuarios | CU-U02 Gestionar usuarios | Pedro |
| Fiado | CU-F01 Registrar cliente | **Eddian** (servicio) / Ian (pantalla) |
| Fiado | CU-F02 Fiar una venta — *incluye* Verificar límite de crédito; *se extiende a* Rechazar por límite excedido | **Eddian** / Ian |
| Fiado | CU-F03 Registrar abono de fiado | **Eddian** / Ian |
| Fiado | CU-F04 Consultar estado de cuenta del cliente | **Eddian** / Ian |
| Fiado | CU-F05 Definir límite de crédito | **Eddian** / Ian |
| Fiado | CU-F06 Ver clientes con atraso y enviar recordatorio | **Eddian** / Ian |
| Ventas e inventario | Registrar venta de contado — *incluye* Actualizar inventario | Miguel / Ian (caja) |
| Ventas e inventario | Gestionar productos y precios | Miguel / Pedro |
| Ventas e inventario | Consultar alertas de reposición | Miguel / Pedro |
| Proveedores | Registrar compra a proveedor | Miguel |
| Proveedores | Registrar pago a proveedor | Miguel |
| Reportes | CU-C01 Registrar gasto | Pedro |
| Reportes | CU-C02 Realizar cierre diario — *incluye* Calcular ganancia | Pedro |

Detalle: [`docs/casos_de_uso_fiado.md`](docs/casos_de_uso_fiado.md), [`docs/casos_de_uso_inventario_ventas_proveedores.md`](docs/casos_de_uso_inventario_ventas_proveedores.md) y [`docs/casos_de_uso_cierre_y_usuarios.md`](docs/casos_de_uso_cierre_y_usuarios.md). Guía para explicar el proyecto: [`docs/guia_defensa.md`](docs/guia_defensa.md).
