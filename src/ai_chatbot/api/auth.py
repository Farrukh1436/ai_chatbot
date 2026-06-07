from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from ai_chatbot.db.database import get_db
from ai_chatbot.schemas.user import Token, UserCreate, UserRead
from ai_chatbot.services import auth as auth_service
from ai_chatbot.db.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)) -> User:
    try:
        new_user = await auth_service.register_user(db,data.email,data.password)
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    return new_user

@router.post("/login", response_model=Token)
async def login(form: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
  
    user = await auth_service.authenticate_user(db, form.username, form.password)

    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            detail="Incorrect email or password",
                               headers={"WWW-Authenticate": "Bearer"})
    token =  auth_service.create_access_token({"sub":user.email})
    return  Token(access_token=token, token_type="bearer")    
