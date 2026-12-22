"""Datos de demostración. Todos los nombres y datos son ficticios."""
from .extensions import db
from .models import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER, Course, Enrollment, User
from .security import hash_password

MIN_LENGTH = 12

PEOPLE = [
    ("admin", "Administrador del Sistema", ROLE_ADMIN),
    ("docente1", "Lucía Fernández (ficticia)", ROLE_TEACHER),
    ("docente2", "Mateo Rojas (ficticio)", ROLE_TEACHER),
    ("est1", "Camila Herrera (ficticia)", ROLE_STUDENT),
    ("est2", "Diego Castillo (ficticio)", ROLE_STUDENT),
    ("est3", "Valeria Mora (ficticia)", ROLE_STUDENT),
    ("est4", "Andrés Salazar (ficticio)", ROLE_STUDENT),
]


def seed_demo(password):
    if len(password) < MIN_LENGTH:
        raise ValueError(f"La contraseña de demostración debe tener al menos {MIN_LENGTH} caracteres.")
    hashed = hash_password(password)
    users = {}
    for username, name, role in PEOPLE:
        users[username] = User(
            username=username, full_name=name, email=f"{username}@example.test", password_hash=hashed, role=role
        )
        db.session.add(users[username])
    db.session.flush()

    courses = [
        Course(code="SEG-101", name="Aplicaciones Seguras", teacher_id=users["docente1"].id),
        Course(code="BD-201", name="Bases de Datos", teacher_id=users["docente1"].id),
        Course(code="RED-301", name="Redes y Seguridad", teacher_id=users["docente2"].id),
    ]
    db.session.add_all(courses)
    db.session.flush()

    grades = {
        ("est1", 0): 92, ("est1", 1): 85, ("est1", 2): 78,
        ("est2", 0): 70, ("est2", 2): 88,
        ("est3", 0): 95, ("est3", 1): None,
        ("est4", 1): 64, ("est4", 2): None,
    }
    for (username, idx), grade in grades.items():
        db.session.add(Enrollment(student_id=users[username].id, course_id=courses[idx].id, grade=grade))
    db.session.commit()
