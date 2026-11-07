import time
import logging
from collections import defaultdict
from typing import Dict, Tuple
from fastapi import Request, HTTPException, status
import httpx
from app.config import settings

logger = logging.getLogger("condigence.security.rate_limit")

# Ephemeral in-memory sliding window rate limits (for single-process/testing and fallback)
# Key: (action_name, identifier) -> list of timestamps
_RATE_LIMIT_BUCKETS: Dict[Tuple[str, str], list] = defaultdict(list)


def check_rate_limit(action: str, identifier: str, max_requests: int = 5, window_seconds: int = 3600):
    """
    In-memory sliding window rate limiter.
    Raises HTTP 429 if limit exceeded.
    """
    now = time.time()
    key = (action, identifier.lower().strip())
    window_start = now - window_seconds

    # Filter out entries older than the window
    _RATE_LIMIT_BUCKETS[key] = [t for t in _RATE_LIMIT_BUCKETS[key] if t > window_start]

    if len(_RATE_LIMIT_BUCKETS[key]) >= max_requests:
        logger.warning(f"Rate limit exceeded for action='{action}', id='{identifier}' ({len(_RATE_LIMIT_BUCKETS[key])}/{max_requests})")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many requests for this operation. Please try again later."
        )

    _RATE_LIMIT_BUCKETS[key].append(now)


def get_client_ip(request: Request) -> str:
    """
    Extracts client IP considering X-Forwarded-For if behind a proxy.
    """
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "127.0.0.1"


async def verify_turnstile_token(token: str, ip: str) -> bool:
    """
    Verifies Cloudflare Turnstile / reCAPTCHA server-side token if configured.
    """
    if not settings.TURNSTILE_SECRET:
        return True  # Disabled in dev/test if no secret configured

    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            res = await client.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={
                    "secret": settings.TURNSTILE_SECRET,
                    "response": token,
                    "remoteip": ip
                }
            )
            data = res.json()
            return data.get("success", False)
    except Exception as e:
        logger.warning(f"Turnstile verification error: {e}")
        return False

