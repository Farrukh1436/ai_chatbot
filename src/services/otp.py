import logging
import secrets

import aiosmtplib
from email.message import EmailMessage
from redis.asyncio import Redis

from core.config import settings

logger = logging.getLogger(__name__)

redis = Redis.from_url(settings.redis_url, decode_responses=True)


async def create_otp(email: str) -> str:
    code = f"{secrets.randbelow(1000000):06d}"
    await redis.setex(f"otp:{email}", 300, code)
    logger.info("OTP generated for %s", email)   # NOT the code itself
    return code


async def verify_otp(email: str, code: str) -> bool:
    stored = await redis.get(f"otp:{email}")
    if stored is None:
        logger.warning("OTP verify failed for %s: no code or expired", email)
        return False
    if stored != code:
        logger.warning("OTP verify failed for %s: incorrect code", email)
        return False
    await redis.delete(f"otp:{email}")
    logger.info("OTP verified for %s", email)
    return True


async def send_otp_email(to_email: str, code: str) -> None:
    msg = EmailMessage()
    msg["From"] = settings.smtp_user
    msg["To"] = to_email
    msg["Subject"] = "Your verification code"
    msg.set_content(f"Your code is {code}. It expires in 5 minutes.")
    try:
        await aiosmtplib.send(
            msg,
            hostname="smtp.gmail.com", port=587, start_tls=True,
            username=settings.smtp_user, password=settings.smtp_password,
        )
        logger.info("OTP email sent to %s", to_email)
    except Exception:
        logger.exception("Failed to send OTP email to %s", to_email)
        raise   # re-raise so the caller knows it failed