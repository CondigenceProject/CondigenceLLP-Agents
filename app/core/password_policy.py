import os
import logging
from typing import Set
from fastapi import HTTPException, status

logger = logging.getLogger("condigence.security.password")

CONFIG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "config"))


def _load_common_passwords() -> Set[str]:
    path = os.path.join(CONFIG_DIR, "common_passwords.txt")
    passwords = set()
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip().lower()
                if line and not line.startswith("#"):
                    passwords.add(line)
    return passwords


def validate_password_policy(password: str, email: str = ""):
    """
    Enforces production password policy:
    1. Minimum 12 characters.
    2. Cannot contain the email local part (if local part length >= 3).
    3. Cannot match common dictionary passwords.
    """
    if len(password) < 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 12 characters long."
        )

    if email:
        local_part = email.split("@")[0].lower()
        if len(local_part) >= 3 and local_part in password.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must not contain parts of your email address."
            )

    common = _load_common_passwords()
    if password.lower() in common:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password is too common or easily guessable. Please choose a more complex passphrase."
        )

