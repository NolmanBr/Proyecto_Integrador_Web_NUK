# Uso de inteligencia artificial


## Herramientas usadas

| Herramienta | Para qué tareas |
|---|---|
| Claude (Anthropic) | Borradores del modelo de amenazas y del análisis de vulnerabilidades, estructura de la aplicación Flask, pruebas automáticas, `Dockerfile` y revisión del pipeline |

## Prompts representativos

1. «Revisa el código proporcionado para una app de expedientes académicos con tres roles (estudiante, docente, administrador), contraseñas con Argon2id, sesión con cookie HttpOnly, Secure y SameSite=Lax, control de acceso por rol y por objeto, protección CSRF, límite de intentos de inicio de sesión y errores que no revelen detalles internos.»
2. «Revisa este pipeline de GitHub Actions: ¿hay controles desactivados o acciones sin fijar por SHA?»
3. «Verifica si en el código proporcionado de pruebas automáticas que demuestren que un estudiante no puede ver el expediente de otro cambiando el id, y que un docente no puede calificar un curso ajeno.»

## Qué hubo que corregir de lo que generó el agente

- **Pipeline:** el escaneo de Trivy tenía `--exit-code 0`, que nunca bloquea y está penalizado; se cambió a `--exit-code 1`.
- **Pipeline:** cuatro acciones (`gitleaks`, `download-artifact`, `docker/login-action`, `sbom-action`) estaban con etiqueta y no con SHA; se fijaron verificando el SHA contra el repositorio oficial de cada una.
- **Formularios CSRF:** se usaron prefijos en los formularios de cursos y matrículas, y eso cambiaba el nombre del campo `csrf_token`, de modo que la protección global habría rechazado todo; se quitaron los prefijos.
- **Validación de correo:** `Email()` de WTForms exige un paquete adicional (`email_validator`) y rechazaba los dominios de prueba `.test`; se reemplazó por una expresión regular simple para no sumar otra dependencia.
- **Lógica de la ruta `/expedientes/<id>`:** la primera versión tenía una condición enredada para decidir el acceso; se reescribió con un solo criterio claro (`allowed`).
- **Dependencias:** se comprobó que cada paquete existe en PyPI, es el oficial y está mantenido (Flask, Flask-SQLAlchemy, Flask-WTF, Flask-Limiter, argon2-cffi, gunicorn) y se auditaron con `pip-audit`.

## Reglas que seguimos

- Revisamos y entendemos todo el código generado; cualquier integrante puede explicarlo.
- No se pegaron secretos, archivos `.env` ni datos personales en el agente.
- El código generado pasa por el mismo SAST, pipeline y revisión de pull request que el resto.
