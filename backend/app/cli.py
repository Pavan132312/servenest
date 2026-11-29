import argparse
from getpass import getpass

from sqlalchemy import select

from app.db import SessionLocal
from app.models import User
from app.security import hash_password

parser = argparse.ArgumentParser(description="Create or promote a ServeNest admin account")
parser.add_argument("email")
parser.add_argument("name")
args = parser.parse_args()
password = getpass("Admin password (12+ characters): ")
if len(password) < 12:
    parser.error("Admin password must be at least 12 characters")
with SessionLocal() as db:
    email = args.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user:
        user.role = "admin"
        user.is_active = True
        user.password_hash = hash_password(password)
    else:
        user = User(name=args.name.strip(), email=email, password_hash=hash_password(password), role="admin", is_active=True)
        db.add(user)
    db.commit()
print(f"Admin ready: {email}")
