import os
from decimal import Decimal
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

# --- Налаштування бази ---
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL env var is required")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    future=True,
)

# --- Ініціалізація FastAPI ---
app = FastAPI(title="PG FastAPI Demo", version="1.0.0")

# --- Схеми Pydantic ---
class UserCreate(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    balance: Decimal

class DepositIn(BaseModel):
    amount: Decimal = Field(gt=0, description="Positive amount")

# --- Маршрути ---
@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post("/users", response_model=UserOut)
def create_user(user: UserCreate):
    query = text(
        "INSERT INTO users (name, email, balance) VALUES (:name, :email, 0) "
        "RETURNING id, name, email, balance"
    )
    try:
        with engine.begin() as conn:
            result = conn.execute(query, {"name": user.name, "email": user.email})
            new_user = result.first()
            return UserOut(**new_user._mapping)
    except IntegrityError:
        raise HTTPException(status_code=400, detail="Email already exists")


@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int):
    query = text("SELECT id, name, email, balance FROM users WHERE id = :id")
    with engine.connect() as conn:
        result = conn.execute(query, {"id": user_id}).first()
        if not result:
            raise HTTPException(status_code=404, detail="User not found")
        return UserOut(**result._mapping)


@app.post("/users/{user_id}/deposit", response_model=UserOut)
def deposit(user_id: int, deposit: DepositIn):
    update_query = text(
        "UPDATE users SET balance = balance + :amount WHERE id = :id "
        "RETURNING id, name, email, balance"
    )
    with engine.begin() as conn:
        result = conn.execute(update_query, {"amount": deposit.amount, "id": user_id}).first()
        if not result:
            raise HTTPException(status_code=404, detail="User not found")
        return UserOut(**result._mapping)

