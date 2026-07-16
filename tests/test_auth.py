import pytest
import jwt,secrets
from datetime import timezone,datetime,timedelta
from services.auth import register_user,get_password_hash,verify_password,authenticate_user
from services.auth import create_access_token,get_current_user,delete_user
from core.config import settings


@pytest.mark.asyncio
async def test_password_hash_plainpswd():
    assert await get_password_hash("test123") != "test123"
    
@pytest.mark.asyncio
async def test_correct_password():
    assert await verify_password("test123",await get_password_hash("test123")) is True



@pytest.mark.asyncio
async def test_wrong_password():
    assert await verify_password("test213",await get_password_hash("test")) is False

@pytest.mark.asyncio
async def test_double_hashing():
    old_hash = await get_password_hash("test")
    assert await get_password_hash(old_hash) != old_hash


@pytest.mark.asyncio
async def test_correct_create_user(db):
    user = await register_user(db,"test3@gmail.com","test1234")
    assert user is not None
    assert user.id is not None

@pytest.mark.asyncio
async def test_hashed_pswd(db):
    user = await register_user(db,"testt@gmail.com","tesst")
    assert await verify_password("tesst",user.password_hash) is True

@pytest.mark.asyncio
async def test_admin_default(db,user1):
    assert user1.is_admin == False

@pytest.mark.asyncio
async def test_duplicate_email(db):
    user1 = await register_user(db,"testr@gmail.com","test1234")
    
    with pytest.raises(ValueError):
        await register_user(db,"testr@gmail.com","test1234")



@pytest.mark.asyncio
async def test_duplicate__capitalemail(db):
    user1 = await register_user(db,"testr@gmail.com","test1234")
    
    with pytest.raises(ValueError):
        await register_user(db,"Testr@gmail.com","test1234")

@pytest.mark.asyncio
async def test_correct_user(db,user1):
    user = await authenticate_user(db,"test@gmail.com","Test_12345")
    assert user is user1


@pytest.mark.asyncio
async def test_wrong_pswd_registering_usr(db):
    assert await authenticate_user(db,"test12@gmail.com","Test_123") is None




@pytest.mark.asyncio
async def test_email_doesnt_exist(db):
    assert await authenticate_user(db,"","Test_123") is None
 


@pytest.mark.asyncio
async def test_password_doesnt_exist(db):
    assert await authenticate_user(db,"test12@gmail.com","") is None
 


@pytest.mark.asyncio
async def test_access_token():
    token =  create_access_token({"sub": "test@gmail.com"})


    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=settings.algorithm,
    )

    assert payload["sub"]=="test@gmail.com"



@pytest.mark.asyncio
async def test_valid_user_token(db,user1):
    token = create_access_token({"sub": user1.email})
    assert user1 == await get_current_user(db,token)

@pytest.mark.asyncio
async def test_garbage_secret_key(db):
    assert await get_current_user(db,"it is not token") is None

@pytest.mark.asyncio
async def test_wrong_secret_key(db):
    to_encode = {"sub":"test@gmail.com"}
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expire})
    token = jwt.encode(to_encode, secrets.token_hex(32), algorithm=settings.algorithm)
    
    assert await get_current_user(db,token) is None
    


@pytest.mark.asyncio
async def test_expired_token(db):
    to_encode = {"sub":"test@gmail.com"}
    expire = datetime.now(timezone.utc) + timedelta(minutes=-5)
    to_encode.update({"exp": expire})
    token = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    
    assert await get_current_user(db,token) is None
    

@pytest.mark.asyncio
async def test_expired_user(db,user3):
    token = create_access_token({"sub":user3.email})
    await delete_user(db,user3.email)
    assert await get_current_user(db,token) is None