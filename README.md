# Gestor de Proyectos — API REST

API REST para administrar proyectos y sus tareas, desarrollada con Django y Django REST Framework.

## Tecnologías

- Python 3.15
- Django 6.1 y Django REST Framework 3.18
- PostgreSQL 17
- django-filter (filtros) y drf-spectacular (documentación OpenAPI/Swagger)
- Docker y Docker Compose

## Requisitos previos

- **Con Docker:** Docker Desktop.
- **Sin Docker:** Python 3.15 y PostgreSQL.

## Estructura del proyecto

```
config/                 Configuración global (settings, URLs)
projects/               App de proyectos y tareas
├── models.py           Modelos Project y Task
├── serializers.py      Serialización y validaciones
├── views.py            ViewSets y documentación de endpoints
├── filters.py          Filtros de tareas
├── urls.py             Rutas de la API
├── migrations/         Migraciones de la base de datos
└── tests/              Pruebas automatizadas
docs/                   Capturas de evidencia
```

## Variables de entorno

Copia la plantilla y ajusta los valores:

```bash
cp .env.example .env
```

| Variable | Descripción | Ejemplo |
|---|---|---|
| `SECRET_KEY` | Clave secreta de Django | — |
| `DEBUG` | Modo depuración | `True` |
| `ALLOWED_HOSTS` | Hosts permitidos, separados por comas | `localhost,127.0.0.1` |
| `DB_NAME` | Nombre de la base de datos | `projects_db` |
| `DB_USER` | Usuario de PostgreSQL | `postgres` |
| `DB_PASSWORD` | Contraseña de PostgreSQL | `postgres` |
| `DB_HOST` | Host de PostgreSQL | `localhost` |
| `DB_PORT` | Puerto de PostgreSQL | `5432` |

## Ejecución con Docker (recomendado)

```bash
docker compose up --build
```

Las migraciones se aplican automáticamente al iniciar el contenedor. La API queda disponible en http://localhost:8000/api/.

Para ejecutar las pruebas:

```bash
docker compose exec web python manage.py test
```

## Ejecución local (sin Docker)

1. Crear y activar el entorno virtual:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # Linux/macOS
   ```
2. Instalar dependencias:
   ```bash
   pip install -r requirements-dev.txt
   ```
3. Configurar PostgreSQL: crear la base de datos indicada en `DB_NAME`, o levantar solo el contenedor:
   ```bash
   docker run --name pt-postgres -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=projects_db -p 5432:5432 -d postgres:17
   ```
4. Aplicar migraciones:
   ```bash
   python manage.py migrate
   ```
5. Iniciar el servidor:
   ```bash
   python manage.py runserver
   ```

## Pruebas

```bash
python manage.py test
```

Cobertura (requiere `requirements-dev.txt`):

```bash
python -m coverage run --source=projects manage.py test
python -m coverage report --omit="projects/migrations/*,projects/tests/*"
```

26 pruebas, 90 % de cobertura.

## Documentación de la API

| Herramienta | URL |
|---|---|
| Swagger UI | http://localhost:8000/api/docs/ |
| ReDoc | http://localhost:8000/api/redoc/ |
| Esquema OpenAPI | http://localhost:8000/api/schema/ |

### Endpoints

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/api/projects/` | Consultar proyectos |
| POST | `/api/projects/` | Registrar proyecto |
| GET | `/api/projects/{id}/` | Consultar un proyecto |
| PUT/PATCH | `/api/projects/{id}/` | Actualizar proyecto |
| DELETE | `/api/projects/{id}/` | Eliminar proyecto y sus tareas |
| GET | `/api/projects/{id}/tasks/` | Tareas del proyecto (acepta `status` y `priority`) |
| GET | `/api/tasks/` | Consultar tareas (filtros: `project`, `status`, `priority`) |
| POST | `/api/tasks/` | Registrar tarea |
| GET | `/api/tasks/{id}/` | Consultar una tarea |
| PUT/PATCH | `/api/tasks/{id}/` | Actualizar tarea |
| DELETE | `/api/tasks/{id}/` | Eliminar tarea |

Valores permitidos:
- **Estado:** `pending`, `in_progress`, `completed`
- **Prioridad:** `low`, `medium`, `high`

### Evidencia

Las capturas de funcionamiento están en [`docs/`](docs/).

## Observaciones

- Se utilizó una sola app (`projects`) porque proyectos y tareas forman un dominio fuertemente relacionado. El código se organiza por capas.
- Reglas de negocio adicionales a las solicitadas:
  - Una tarea nueva debe iniciar en estado `pending`.
  - La fecha límite de una tarea debe estar dentro del rango de fechas de su proyecto y no puede ser anterior a su fecha de creación.
  - La fecha de finalización de un proyecto no puede ser anterior a su fecha de creación.
  - No se permite modificar las fechas de un proyecto si dejan tareas fuera de su rango.
- Las fechas se almacenan en UTC y se convierten a `America/Cancun` para las validaciones y las respuestas.
- Los filtros con valores inválidos responden 400 en lugar de devolver una lista vacía.
- Docker usa el servidor de desarrollo de Django; en producción se reemplazaría por un servidor WSGI como gunicorn.