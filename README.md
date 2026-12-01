# Notification API — Take Home Challenge

API REST para gestionar notificaciones de usuarios autenticados y simular su envío mediante Email, SMS y Push Notification.


[![CI/CD Pipeline](https://github.com/cristianferrarys/challenge_api/actions/workflows/ci-cd.yml/badge.svg?branch=master)](https://github.com/cristianferrarys/challenge_api/actions/workflows/ci-cd.yml)
![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-Async-D71F00)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Pytest](https://img.shields.io/badge/Testing-Pytest-0A9EDC?logo=pytest&logoColor=white)
![Ruff](https://img.shields.io/badge/Code%20Quality-Ruff-D7FF64?logo=ruff&logoColor=black)

![Tests](https://img.shields.io/badge/Tests-30%20passed-brightgreen)

## Características

- Registro e inicio de sesión con JWT y contraseñas protegidas mediante Argon2.
- CRUD de notificaciones con aislamiento por usuario.
- Validación y simulación de envío por canal mediante Strategy y Registry.
- PostgreSQL, SQLAlchemy asíncrono y migraciones Alembic.
- Docker multi-stage, Docker Compose, health checks y datos de demostración.
- Pruebas HTTP de integración con PostgreSQL, Pytest y cobertura.
- Pipeline GitHub Actions para calidad, pruebas, construcción y publicación de imágenes en GHCR.

## Stack tecnológico

Python 3.10, FastAPI, Pydantic, SQLAlchemy 2, asyncpg, PostgreSQL 16, Alembic, PyJWT, pwdlib/Argon2, Pytest, HTTPX, Ruff, Docker y GitHub Actions.

## Arquitectura

Arquitectura en capas con inversión de dependencias. Los routers delegan en servicios; los servicios coordinan reglas de negocio, transacciones, repositorios y estrategias. Las interfaces ABC y FastAPI Depends permiten sustituir implementaciones.

```mermaid
flowchart TD
    A[Cliente REST] --> B[FastAPI routers]
    B --> C[Servicios]
    D[Dependency Injection] -.-> C
    C --> E[Repositorios]
    E --> F[(PostgreSQL)]
    C --> G[Strategy Registry]
    G --> H[Email]
    G --> I[SMS]
    G --> J[Push]
```

```text
app/
  api/           # Endpoints REST y health checks
  core/          # Configuración, base de datos y excepciones
  enums/         # Canales disponibles
  models/        # Modelos SQLAlchemy
  repositories/  # Contratos e implementaciones de persistencia
  schemas/       # Validación y serialización Pydantic
  services/      # Reglas de negocio y transacciones
  strategies/    # Validación y simulación por canal
  scripts/       # Seed de desarrollo
  dependencies.py
  auth.py
  main.py
alembic/         # Migraciones versionadas
tests/e2e/       # Pruebas HTTP de integración
.github/workflows/ # CI/CD
```

### Decisiones técnicas

- **Strategy y Registry:** cada canal implementa `validate()` y `send()`. El servicio selecciona la estrategia sin condicionales específicos por canal. Incorporar un canal requiere implementar y registrar una estrategia, ampliar el enum y migrar la base de datos, sin cambiar los canales existentes.
- **Repository y Service Layer:** separan consultas y reglas de negocio. Los servicios gestionan transacciones con `session.begin()`; los repositorios realizan `flush()`.
- **Seguridad:** JWT con expiración, verificación de firma y claims; hashing Argon2 ejecutado fuera del event loop; respuestas sin contraseña; consultas de notificaciones filtradas por usuario. Los recursos de otros usuarios responden 404.
- **Persistencia:** UUID, restricción única de email, clave foránea e índice por usuario, enum de canales y migraciones como fuente de verdad del esquema.
- **Envío simulado:** se realiza al crear la notificación; actualizar valida el estado resultante sin reenviar. No se utilizan proveedores externos.
- **Alcance:** arquitectura en capas, no Clean Architecture estricta; se acepta el acoplamiento de los servicios a SQLAlchemy para mantener la solución sencilla.

## Instalación con Docker (recomendada)

Requisitos: Docker Engine, Docker Compose v2 y GNU Make (opcional). Puertos locales 5432 y 8000 disponibles.

Desde la raíz del repositorio:

```bash
make setup
```

Sin GNU Make, copiar `.env.example` a `.env` y `.env.test.example` a `.env.test`.

**Importante:** en la versión entregada de los archivos de ejemplo, las bases figuran como `base` y `db_test`. Antes de ejecutar comandos locales, ajustar ambas URLs según la tabla de configuración de abajo. Verificar también que `.coveragerc` esté presente en el repositorio: el Dockerfile de testing lo requiere y no está incluido en el ZIP revisado.

Generar una clave con `openssl rand -hex 32` y reemplazar `SECRET_KEY` en `.env`. Verificar que las URLs locales sean las indicadas en la sección de configuración. No publicar archivos `.env` reales.

```bash
make build
make up
make ps
```

Compose inicia PostgreSQL, ejecuta migraciones y levanta la API. Los servicios de migración deben finalizar con código 0.

- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Liveness: http://localhost:8000/health/live
- Readiness: http://localhost:8000/health/ready

Para detener los servicios conservando datos: `make down` (o `docker compose down`).

## Configuración

| Variable | Desarrollo local | Testing local |
|---|---|---|
| APP_ENV | development | testing |
| DATABASE_URL | postgresql+asyncpg://challenge:123456@localhost:5432/challenge_db | postgresql+asyncpg://challenge_test:test_password@localhost:5432/challenge_test |
| SECRET_KEY | Clave aleatoria propia | Clave exclusiva de pruebas |
| ALGORITHM | HS256 | HS256 |
| ACCESS_TOKEN_EXPIRE_MINUTES | 30 | 30 |

Las credenciales mostradas son exclusivamente locales. Compose sobrescribe el host de la base por `postgres`. `init.sql` se ejecuta únicamente al inicializar un volumen nuevo. No eliminar volúmenes existentes para aplicar migraciones.

## Ejecución local sin contenedor de API

```bash
python3.10 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt -r requirements-dev.txt
docker compose up -d postgres
APP_ENV=development python -m alembic upgrade head
uvicorn app.main:app --reload
```

Se requieren los archivos de entorno preparados previamente. No ejecutar simultáneamente otra API en el puerto 8000.

## Endpoints

| Método | Ruta | Autenticación | Resultado exitoso |
|---|---|---|---|
| POST | /users | No | 201 |
| POST | /auth/token | No | 200 |
| GET | /users/me | Bearer | 200 |
| PATCH | /users/me | Bearer | 200 |
| POST | /notifications | Bearer | 201 |
| GET | /notifications | Bearer | 200 |
| GET | /notifications/{noti_id} | Bearer | 200 |
| PUT | /notifications/{noti_id} | Bearer | 200 |
| DELETE | /notifications/{noti_id} | Bearer | 204 |
| GET | /health/live | No | 200 |
| GET | /health/ready | No | 200 (503 si falla la dependencia) |

El login recibe formulario OAuth2 con `username` (email) y `password`. Los endpoints privados reciben `Authorization: Bearer <token>`.

### Ejemplo de registro y login

```bash
curl -X POST http://localhost:8000/users \
  -H 'Content-Type: application/json' \
  -d '{"name":"Usuario Demo","email":"usuario@example.com","password":"Password123!"}'

curl -X POST http://localhost:8000/auth/token \
  -d 'username=usuario@example.com' \
  -d 'password=Password123!'
```

Copiar el `access_token` de la respuesta y asignarlo a `TOKEN`:

```bash
TOKEN="pegar-access-token-aqui"

curl -X POST http://localhost:8000/notifications \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"titulo":"Bienvenido","contenido":"Registro exitoso","canal":"email","destinatario":"usuario@example.com"}'

curl http://localhost:8000/notifications \
  -H "Authorization: Bearer $TOKEN"
```

### Actualización y eliminación

Asignar a `NOTIFICATION_ID` el identificador devuelto por la creación.

```bash
NOTIFICATION_ID="pegar-id-aqui"

curl -X PUT "http://localhost:8000/notifications/$NOTIFICATION_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"titulo":"Actualizado","contenido":"Nuevo contenido","canal":"email","destinatario":"usuario@example.com"}'

curl -X DELETE "http://localhost:8000/notifications/$NOTIFICATION_ID" \
  -H "Authorization: Bearer $TOKEN"
```

### Canales

| Canal | Validación y simulación | Destinatario de ejemplo |
|---|---|---|
| email | Formato de email, template HTML escapado y log | usuario@example.com |
| sms | Número internacional, máximo 160 caracteres y log con fecha UTC | +5493875123456 |
| push | Formato simulado de token, payload y log de estado | device_token_12345678901234567890 |

La validación Push es sintáctica, no verifica tokens con un proveedor. Los envíos son simulados; no se entregan mensajes reales.

## Migraciones y datos de demostración

```bash
make migrate
make migrate-test
make seed
```

El seed está restringido a desarrollo local y evita duplicar los datos de demostración en ejecuciones secuenciales. Crea un usuario y tres notificaciones de ejemplo.

Usuario demo: `demo@example.com` / `Demo123456!` (solo desarrollo local).

## Testing y cobertura

```bash
make test
```

Alternativamente, con dependencias de desarrollo instaladas y PostgreSQL activo:

```bash
make test-local
make coverage
```

Las pruebas utilizan HTTPX ASGITransport, PostgreSQL real y autenticación JWT; algunos casos sustituyen dependencias mediante mocks. No requieren un servidor Uvicorn externo. El fixture comprueba entorno, usuario, base de datos y revisión Alembic antes de limpiar las tablas de testing. No ejecutar pruebas contra datos reales ni compartir la base de testing entre ejecuciones concurrentes.

Pytest genera cobertura de líneas y ramas, `htmlcov/index.html` y `coverage.xml`. Los reportes locales pueden abrirse con `make coverage`; los de CI se descargan desde Actions. Los reportes generados dentro de un contenedor efímero no se conservan automáticamente en el host.

## Calidad de código

```bash
make quality
make lint-fix
make format
```

Ruff verifica estilo, imports y errores potenciales. Los imports de modelos en Alembic se conservan intencionalmente para registrar sus tablas en el metadata.

## CI/CD

El workflow `.github/workflows/ci-cd.yml` ejecuta:

1. Ruff y comprobación de formato.
2. PostgreSQL temporal, migraciones, `alembic check`, Pytest y reportes de cobertura.
3. Construcción de la imagen Docker runtime tras superar las validaciones.
4. Publicación en GHCR para pushes a `master` o `main`, con etiquetas `latest` y SHA del commit.

Los Pull Requests no publican imágenes. El pipeline implementa entrega continua de imágenes, no despliegue automático a producción.

## Alcance y limitaciones

- El destinatario admite hasta 512 caracteres en los schemas; cada canal aplica sus propias restricciones.
- Las estrategias conservan validaciones tanto en `validate()` como en `send()`. Su refactorización queda pospuesta.
- El envío simulado ocurre dentro de la transacción de creación; no ofrece garantías de entrega externa.
- Las dependencias no están fijadas a versiones exactas. No se afirma un porcentaje de cobertura ni un estado del pipeline sin verificar sus resultados.

## Mejoras futuras

- Outbox transaccional, cola y workers para envíos reales, con reintentos e idempotencia.
- Estados de entrega persistentes y observabilidad sin registrar contenido sensible.
- Paginación de notificaciones, rate limiting de autenticación y gestión segura de secretos.
- Dependencias fijadas para builds reproducibles, mayor cobertura y pruebas unitarias aisladas.
- Validación de tokens Push mediante un proveedor real y normalización de destinatarios.

Estas mejoras quedan fuera del alcance del MVP: el objetivo es demostrar una solución funcional, extensible y mantenible sin infraestructura innecesaria.
