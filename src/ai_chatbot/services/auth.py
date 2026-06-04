from datetime import datetime, timedelta
from ai_chatbot.core.config import settings
import jwt,bcrypt
from sqlalchemy import select
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from ai_chatbot.db.models.user import User
SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes


def register_user(db: Session, email: str, password: str) -> User:
    if db.scalar(select(User).where(User.email==email)):#email is taken
        raise ValueError("Email already registered")
    new_user = User(
        email=email,
        password_hash=get_password_hash(password),
        created_at=datetime.now(timezone.utc),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user    

def authenticate_user(db: Session, email: str, password: str) -> User | None: 
    user =  db.scalar(select(User).where(User.email==email))
    if user is not None and verify_password(password,user.password_hash):
        return user
    else:
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def create_access_token(data: dict)-> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)  
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> str |  None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
        return username
    except jwt.PyJWTError:
        return None