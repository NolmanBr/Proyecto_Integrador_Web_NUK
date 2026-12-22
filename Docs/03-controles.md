# Check 3 — Controles de seguridad implementados

**Aplicación:** NUK Expedientes (Flask, SQLAlchemy, SQLite)

> **Cómo completar los enlaces permanentes**
> 1. Suban el código a `main` y copien el hash completo del último commit (40 caracteres, en la pestaña *Commits*).
> 2. En este archivo, reemplacen todas las apariciones de `COMMIT_SHA` por ese hash (en GitHub: editar archivo → `Ctrl+H`; o con buscar y reemplazar en su editor).
> 3. Abran cada enlace y confirmen que resalta las líneas correctas. Si cambian el código después, los números de línea pueden moverse: vuelvan a generar el enlace con *Copy permalink*.

La columna «Amenaza» remite al modelo de amenazas (Check 1) y «Hallazgo» al análisis de vulnerabilidades (Check 2).

| # | Control | Qué hace | Amenaza / Hallazgo | Implementación (enlace permanente) |
|---|---|---|---|---|
| 1 | Hash de contraseñas con Argon2id | `PasswordHasher` de argon2-cffi (Argon2id por defecto); nunca texto plano ni MD5/SHA-1 | T01 | [security.py L12-L26](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/security.py#L12-L26) |
| 2 | Cookie de sesión segura | `HttpOnly`, `SameSite=Lax`, `Secure` en producción, vida de 30 minutos | T02 | [__init__.py L46-L49](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/__init__.py#L46-L49) |
| 3 | Sesión validada en el servidor | Token por usuario en la base de datos; se compara en cada petición. Cuenta desactivada = sesión inválida | T02 | [__init__.py L75-L84](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/__init__.py#L75-L84) |
| 4 | Inicio de sesión sin fijación de sesión | `session.clear()` y token nuevo al autenticar | T02 | [auth.py L37-L61](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/auth.py#L37-L61) |
| 5 | Cierre de sesión real | Borra el token en el servidor: la cookie anterior deja de servir | T02 | [auth.py L64-L73](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/auth.py#L64-L73) |
| 6 | Límite de intentos por IP | 5 intentos por minuto en `/login` (Flask-Limiter) | T01 / H5 | [auth.py L37-L38](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/auth.py#L37-L38) |
| 7 | Bloqueo temporal de cuenta | 5 fallos seguidos bloquean la cuenta 5 minutos | T01 / H5 | [auth.py L19-L34](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/auth.py#L19-L34) |
| 8 | Mensaje de error genérico y tiempo homogéneo | Mismo mensaje y mismo trabajo de hash si el usuario no existe | T11 | [auth.py L19-L34](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/auth.py#L19-L34), [security.py L29-L30](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/security.py#L29-L30) |
| 9 | Control de acceso por rol | Decorador que deniega por defecto y audita el intento | T13 / H3 | [security.py L43-L59](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/security.py#L43-L59) |
| 10 | Autorización por objeto (lectura) | Un estudiante solo ve su expediente; el docente solo ve sus cursos; respuesta 404 igual exista o no el id | T08 / H1 | [main.py L28-L60](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/main.py#L28-L60) |
| 11 | Autorización por objeto (escritura) | La nota solo se guarda si el curso es del docente y la matrícula pertenece a ese curso | T04 / H2 | [main.py L70-L103](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/main.py#L70-L103) |
| 12 | Sin asignación masiva | Formularios con campos explícitos; el rol nunca viene del cliente salvo en la acción de administrador | T14 / H4 | [forms.py L25-L37](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/forms.py#L25-L37), [admin.py L44-L60](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/admin.py#L44-L60) |
| 13 | Validación de entradas | Longitudes, expresiones regulares, rango 0–100 y opciones permitidas | T03 | [forms.py L1-L52](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/forms.py#L1-L52) |
| 14 | Consultas parametrizadas (ORM) | SQLAlchemy y `ilike` con parámetro enlazado; sin SQL armado con texto | T03 / H6 | [admin.py L13-L41](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/admin.py#L13-L41) |
| 15 | Protección CSRF | `CSRFProtect` global y token en todos los formularios que cambian estado | T15 / H10 | [__init__.py L68](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/__init__.py#L68) |
| 16 | Errores sin detalles internos | Páginas genéricas; la traza queda solo en los logs del servidor | T09 / H7 | [__init__.py L103-L113](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/__init__.py#L103-L113) |
| 17 | Secretos solo en variables de entorno | `SECRET_KEY` obligatoria en producción; `.env` ignorado por git | T10 / H8 | [__init__.py L56-L61](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/__init__.py#L56-L61), [.gitignore L1-L5](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/.gitignore#L1-L5) |
| 18 | Modo debug apagado | `DEBUG=False` fijo y sin `app.run(debug=True)` | T09 / H7 | [__init__.py L38-L53](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/__init__.py#L38-L53) |
| 19 | Cabeceras de seguridad | CSP estricta, `nosniff`, `X-Frame-Options`, `Referrer-Policy`, HSTS en producción | A02 | [security.py L62-L74](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/security.py#L62-L74), [__init__.py L86-L91](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/__init__.py#L86-L91) |
| 20 | Auditoría sin datos sensibles | Registro en base de datos y en logs de login, bloqueos, cambios de nota y de rol, accesos denegados | T06, T07 | [audit.py L13-L39](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/audit.py#L13-L39) |
| 21 | Cambio de nota atómico | Nota y registro de auditoría se confirman en la misma transacción | T06 | [main.py L82-L103](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/main.py#L82-L103) |
| 22 | Contenedor sin root | Usuario `app` (UID 10001) | A02 | [Dockerfile L12-L14, L24](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/Dockerfile#L12-L24) |
| 23 | IP real detrás del proxy | `ProxyFix` para que el límite de intentos use la IP del cliente en Render | T01 | [__init__.py L63-L64](https://github.com/NolmanBr/Proyecto_Integrador_Web_NUK/blob/COMMIT_SHA/app/__init__.py#L63-L64) |

## Pruebas automáticas

Cada control tiene pruebas en `tests/` (39 pruebas, 97 % de cobertura). Se ejecutan en el pipeline antes del análisis de SonarQube:

```bash
pip install -r requirements.txt pytest pytest-cov
python -m pytest --cov=app
```

## Limitaciones conocidas (para el informe final)

- El límite de intentos usa memoria local: funciona con un solo proceso (así se despliega). Con varias réplicas habría que usar Redis.
- SQLite en Render (plan gratuito) se reinicia con cada despliegue: los datos de demostración se vuelven a cargar solos.
- Sin autenticación multifactor ni recuperación de contraseña.
