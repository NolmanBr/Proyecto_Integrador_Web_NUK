# NUK Expedientes

Aplicación web de expedientes académicos **ficticios** con tres roles (estudiante, docente, administrador). Proyecto integrador de Aplicaciones Seguras, UTP.

## Ejecutar en local

```bash
python -m venv .venv && source .venv/bin/activate      # en Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest pytest-cov
export APP_ENV=development                              # en Windows (PowerShell): $env:APP_ENV="development"
flask --app wsgi seed-demo                              # imprime una contraseña aleatoria para los usuarios de prueba
flask --app wsgi run
```

Usuarios de prueba: `admin`, `docente1`, `docente2`, `est1` a `est4`.

## Pruebas

```bash
python -m pytest --cov=app
```

## Variables de entorno

| Variable | Descripción |
|---|---|
| `APP_ENV` | `production` (por defecto) o `development` |
| `SECRET_KEY` | Obligatoria en producción. Nunca va en el código |
| `SEED_DEMO_DATA` / `DEMO_PASSWORD` | Si `SEED_DEMO_DATA=true` y la base está vacía, carga datos ficticios al iniciar |
| `DATABASE_URL` | Opcional. Por defecto, SQLite local |

Documentación del proyecto en la carpeta [`docs/`](docs/).
