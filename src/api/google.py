from fastapi import Request
from services.google_oauth import oauth
from services import auth as auth_service
from db.database import SessionLocal
from nicegui import app
from fastapi.responses import RedirectResponse
import logging

logger = logging.getLogger(__name__)

@app.get("/auth/google/login")
async def google_login(request: Request):
    redirect_uri = request.url_for("google_callback")
    logger.info("OAuth redirect_uri = %s", redirect_uri)   
    return await oauth.google.authorize_redirect(request,redirect_uri)

@app.get("/auth/google/callback",name="google_callback")
async def google_callback(request: Request):
    token = await oauth.google.authorize_access_token(request)
    userinfo = token["userinfo"]
    email = userinfo["email"].lower()

    async with SessionLocal() as db:
        user = await auth_service.get_or_create_google_user(db,email)


    jwt = auth_service.create_access_token({"sub":user.email})

    return RedirectResponse(f"/auth/finish?token={jwt}") 