from getpass import getpass

from app.database import Base, SessionLocal, User, engine
from app.security import hash_password

Base.metadata.create_all(engine)
email, password = input("Email: ").strip().lower(), getpass("Password (8+ chars): ")
if len(password) < 8:
    raise SystemExit("Password too short")
with SessionLocal() as db:
    db.add(User(name="Faculty", email=email, password_hash=hash_password(password), role="faculty"))
    db.commit()
print("Faculty account created")
