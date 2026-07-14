from datetime import datetime, timedelta, timezone
from core.config import settings
import jwt
import bcrypt
from sqlalchemy import select, delete
from db.models import User
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio

SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes


async def register_user(db: AsyncSession, email: str, password: str) -> User:
    if await db.scalar(
        select(User).where(User.email == email.lower())
    ):  # email is taken
        raise ValueError("Email already registered")
    new_user = User(
        email=email.lower(),
        password_hash=await get_password_hash(password),
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


async def delete_user(db: AsyncSession, email: str) -> None:
    result = await db.execute(delete(User).where(User.email == email))
    await db.commit()
    if result.rowcount == 0:
        raise ValueError("Failed to delete user")


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User | None:
    user = await db.scalar(select(User).where(User.email == email))
    if (user is not None) and await verify_password(password, user.password_hash):
        return user
    else:
        return None


async def verify_password(plain_password: str, hashed_password: str) -> bool:
    return await asyncio.to_thread(
        bcrypt.checkpw, plain_password.encode(), hashed_password.encode()
    )


async def get_password_hash(password: str) -> str:
    return await asyncio.to_thread(
        lambda: bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    )


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(db, token: str) -> str | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
        user = await db.scalar(select(User).where(username == User.email))
        return user
    except jwt.PyJWTError:
        return None
