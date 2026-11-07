import logging
from app.config import settings
from app.integrations.communication.gmail_client import gmail_client

logger = logging.getLogger("condigence.security.email_sender")


async def send_verification_email(to_email: str, token: str, full_name: str = ""):
    """
    Sends email verification link with fixed template (no AI).
    Link points to frontend /verify-email?token=...
    """
    verify_url = f"{settings.APP_BASE_URL}/verify-email?token={token}"
    subject = "Verify your Condigence LLP account"
    body = f"""Hello {full_name or 'there'},

Thank you for registering your company account with Condigence LLP.

Please verify your official email address by clicking the link below:
{verify_url}

This link is valid for 24 hours and can only be used once.

If you did not request this account, please disregard this email.

Best regards,
Condigence LLP Security Team
https://condigence.com
"""
    logger.info(f"Dispatching verification email to {to_email}")
    return await gmail_client.send_draft_email(to_email=to_email, subject=subject, body=body)


async def send_already_registered_email(to_email: str):
    """
    Sends anti-enumeration notification when an existing email attempts signup.
    """
    login_url = f"{settings.APP_BASE_URL}/login"
    reset_url = f"{settings.APP_BASE_URL}/forgot-password"
    subject = "Notice regarding your Condigence LLP account"
    body = f"""Hello,

A registration attempt was made using this email address ({to_email}) at Condigence LLP.

An account associated with this email already exists. You can log in directly at:
{login_url}

If you have forgotten your password, you can reset it here:
{reset_url}

Best regards,
Condigence LLP Security Team
"""
    logger.info(f"Dispatching already-registered notification to {to_email}")
    return await gmail_client.send_draft_email(to_email=to_email, subject=subject, body=body)


async def send_password_reset_email(to_email: str, token: str):
    """
    Sends password reset link with single-use 1-hour token.
    """
    reset_url = f"{settings.APP_BASE_URL}/reset-password?token={token}"
    subject = "Reset your Condigence LLP password"
    body = f"""Hello,

We received a request to reset the password for your Condigence LLP account.

Click the link below to set a new password:
{reset_url}

This link is valid for 1 hour. If you did not request a password reset, your account remains secure and you can safely ignore this email.

Best regards,
Condigence LLP Security Team
"""
    logger.info(f"Dispatching password reset email to {to_email}")
    return await gmail_client.send_draft_email(to_email=to_email, subject=subject, body=body)


async def send_invite_email(to_email: str, token: str, role: str):
    """
    Sends single-use invitation link for staff ADMIN onboarding.
    """
    accept_url = f"{settings.APP_BASE_URL}/accept-invite?token={token}"
    subject = f"Invitation to join Condigence LLP as {role}"
    body = f"""Hello,

You have been invited to join the Condigence Operations Platform with the role of {role}.

To accept your invitation and configure your account, please visit:
{accept_url}

This invitation link is valid for 72 hours and is strictly intended for {to_email}.

Best regards,
Condigence LLP Operations
"""
    logger.info(f"Dispatching staff invite email to {to_email}")
    return await gmail_client.send_draft_email(to_email=to_email, subject=subject, body=body)

