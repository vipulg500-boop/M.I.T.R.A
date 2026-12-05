from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os

from database import get_db
from models import Student, Department
from schemas import StudentRegister, StudentOut, Token

load_dotenv()

router = APIRouter(prefix="/auth", tags=["Authentication"])

pwd_context   = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError(
        "SECRET_KEY must be configured with at least 32 characters."
    )
ALGORITHM   = os.getenv("ALGORITHM", "HS256")
EXPIRE_MINS = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))


# ── Helpers ───────────────────────────────────────────────
def hash_password(p: str) -> str:
    return pwd_context.hash(p)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_token(data: dict) -> str:
    payload = data.copy()
    payload["exp"] = datetime.utcnow() + timedelta(minutes=EXPIRE_MINS)
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_student(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> Student:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        usn: str = payload.get("sub")
        if not usn:
            raise exc
    except JWTError:
        raise exc

    result = await db.execute(select(Student).where(Student.usn == usn))
    student = result.scalar_one_or_none()
    if not student:
        raise exc
    return student


# ── Routes ────────────────────────────────────────────────
@router.post("/register", response_model=StudentOut, status_code=201)
async def register(data: StudentRegister, db: AsyncSession = Depends(get_db)):
    # Check USN
    r = await db.execute(select(Student).where(Student.usn == data.usn))
    if r.scalar_one_or_none():
        raise HTTPException(400, "USN already registered")

    # Resolve department
    r2 = await db.execute(
        select(Department).where(Department.code == data.department_code.upper())
    )
    dept = r2.scalar_one_or_none()
    if not dept:
        raise HTTPException(400, f"Department code '{data.department_code}' not found")

    student = Student(
        usn=data.usn.upper(),
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        department_id=dept.id,
        semester=data.semester,
        section=data.section.upper(),
    )
    db.add(student)
    await db.commit()
    await db.refresh(student)
    return student


@router.post("/login", response_model=Token)
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    r = await db.execute(
        select(Student).where(Student.usn == form.username.upper())
    )
    student = r.scalar_one_or_none()
    if not student or not verify_password(form.password, student.password_hash):
        raise HTTPException(401, "Incorrect USN or password")

    token = create_token({"sub": student.usn})
    return {"access_token": token}


@router.get("/me", response_model=StudentOut)
async def me(current=Depends(get_current_student)):
    return current
