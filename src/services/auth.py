import logging
from datetime import datetime, timedelta, timezone
from core.config import settings
import jwt
import bcrypt
from sqlalchemy import select, delete
from db.models import User
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio

logger = logging.getLogger(__name__)

SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes







async def get_or_create_google_user(db:AsyncSession,email:str)->User:
    result = await db.execute(select(User).where(User.email==email))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(email=email, password_hash=None)  
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user
async def register_user(db: AsyncSession, email: str, password: str) -> User:
    logger.info("Registering new user: %s", email.lower())
    if await db.scalar(
        select(User).where(User.email == email.lower())
    ):  # email is taken
        logger.warning("Registration failed, email already registered: %s", email.lower())
        raise ValueError("Email already registered")
    new_user = User(
        email=email.lower(),
        password_hash=await get_password_hash(password),
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    logger.info("User registered successfully: %s (id=%s)", new_user.email, new_user.id)
    return new_user


async def delete_user(db: AsyncSession, email: str) -> None:
    logger.info("Deleting user: %s", email)
    result = await db.execute(delete(User).where(User.email == email))
    await db.commit()
    if result.rowcount == 0:
        logger.warning("Failed to delete user, no rows affected: %s", email)
        raise ValueError("Failed to delete user")
    logger.info("User deleted: %s", email)


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User | None:
    logger.info("Authenticating user: %s", email)
    user = await db.scalar(select(User).where(User.email == email))
    if (user is not None) and await verify_password(password, user.password_hash):
        logger.info("Authentication succeeded for user: %s", email)
        return user
    else:
        logger.warning("Authentication failed for user: %s", email)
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
    logger.debug("Access token created for sub=%s", data.get("sub"))
    return encoded_jwt


async def get_current_user(db, token: str) -> str | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            logger.warning("Token decoded but missing 'sub' claim")
            return None
        user = await db.scalar(select(User).where(username == User.email))
        if user is None:
            logger.warning("No user found for token sub=%s", username)
        else:
            logger.debug("Resolved current user from token: %s", username)
        return user
    except jwt.PyJWTError:
        logger.warning("Failed to decode JWT token", exc_info=True)
        return None
