"""Usage : python -m scripts.seed  (backend lancé, contrat déployé)"""
import httpx
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine
from app.models import User
from app.security import hash_password

API = "http://127.0.0.1:8000"
Base.metadata.create_all(bind=engine)


def ensure_user(db: Session, email, pw, role, name):
    if not db.query(User).filter_by(email=email).first():
        db.add(User(email=email, password_hash=hash_password(pw), role=role, display_name=name))
        db.commit()


def token(email, pw):
    return httpx.post(f"{API}/auth/login", json={"email": email, "password": pw}).json()["access_token"]


with SessionLocal() as db:
    ensure_user(db, "admin@certichain.dev", "admin1234", "admin", "Admin")
    ensure_user(db, "amina@student.dev", "student1234", "student", "Amina Ben Ali")
    ensure_user(db, "karim@student.dev", "student1234", "student", "Karim Trabelsi")
    ensure_user(db, "hr@acme.dev", "company1234", "company", "ACME Recrutement")

admin = {"Authorization": f"Bearer {token('admin@certichain.dev', 'admin1234')}"}
r = httpx.post(f"{API}/admin/universities", headers=admin,
               json={"name": "ENSI", "email": "ensi@univ.dev", "password": "univ12345"}, timeout=60)
print("Université :", r.status_code, r.text)

uni = {"Authorization": f"Bearer {token('ensi@univ.dev', 'univ12345')}"}
demo = [
    ("amina@student.dev", "Diplôme national d'ingénieur en Génie Logiciel", "Informatique", "Ingénieur",
     ["Machine Learning", "Deep Learning", "Cybersécurité des réseaux", "Cryptographie appliquée",
      "Développement Android", "Bases de données avancées"]),
    ("karim@student.dev", "Licence en Informatique de Gestion", "Informatique", "Licence",
     ["Comptabilité", "Développement web", "Gestion de projet", "Bases de données"]),
]
for email, title, field, level, courses in demo:
    r = httpx.post(f"{API}/diplomas", headers=uni, timeout=120, json={
        "student_email": email, "degree_title": title, "field": field, "level": level,
        "graduation_date": "2026-06-30", "honors": "Mention Bien", "courses": courses})
    print("Diplôme :", r.status_code)