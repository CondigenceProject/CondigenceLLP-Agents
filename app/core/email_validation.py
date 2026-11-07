import os
import re
import logging
from typing import Tuple, Set
import dns.resolver
from email_validator import validate_email, EmailNotValidError
from fastapi import HTTPException, status

logger = logging.getLogger("condigence.security.email")

CONFIG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "config"))


def _load_domain_set(filename: str) -> Set[str]:
    path = os.path.join(CONFIG_DIR, filename)
    domains = set()
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip().lower()
                if line and not line.startswith("#"):
                    domains.add(line)
    return domains


def check_mx_records(domain: str, timeout: float = 4.0) -> bool:
    """
    Verifies that the domain has at least one valid MX record using dnspython.
    If lookup fails with NXDOMAIN or NoAnswer, returns False.
    If temporary DNS timeout/server error occurs, raises HTTPException with 503.
    """
    resolver = dns.resolver.Resolver()
    resolver.nameservers = ["8.8.8.8", "1.1.1.1", "8.8.4.4"]
    resolver.lifetime = timeout
    resolver.timeout = timeout

    try:
        answers = resolver.resolve(domain, "MX")
        return len(answers) > 0
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        # Fallback check for A record per RFC 5321 (some domains accept mail directly on A record)
        try:
            a_answers = resolver.resolve(domain, "A")
            return len(a_answers) > 0
        except Exception:
            return False
    except dns.exception.Timeout:
        logger.warning(f"DNS lookup timed out for domain: {domain}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Domain DNS verification timed out. Please try again in a few moments."
        )
    except Exception as e:
        logger.warning(f"DNS lookup temporary failure for {domain}: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify domain DNS at this time. Please try again shortly."
        )


def validate_official_email(email_str: str) -> Tuple[str, str]:
    """
    Validates official business email per specification:
    1. Syntax validation (email-validator) -> lowercase normalization
    2. Admin allowlist check (immediate pass for approved small businesses)
    3. Admin blocklist check (abusive domains)
    4. Free/personal email provider check (reject gmail, yahoo, outlook, etc.)
    5. Disposable/temporary email check
    6. MX DNS record verification (dnspython)

    Returns: (normalized_email, email_domain)
    Raises: HTTPException (400 or 503)
    """
    # 1. Syntax validation
    try:
        valid = validate_email(email_str, check_deliverability=False)
        normalized_email = valid.normalized.lower()
    except EmailNotValidError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid email syntax: {str(e)}"
        )

    parts = normalized_email.split("@")
    if len(parts) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed email address."
        )
    
    domain = parts[1].strip().lower()

    # 2. Check admin allowlist (Exception for small businesses and dev testing)
    allowlist = _load_domain_set("email_domain_allowlist.txt")
    if domain in allowlist:
        logger.info(f"Email domain '{domain}' matched admin allowlist exception.")
        return normalized_email, domain

    # 3. Check admin blocklist
    blocklist = _load_domain_set("email_domain_blocklist.txt")
    if domain in blocklist:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration is not permitted from this domain."
        )

    # 4. Check free/personal provider blocklist
    free_domains = _load_domain_set("free_email_domains.txt")
    # Check exact domain or wildcards like yahoo.*
    is_free = domain in free_domains
    if not is_free:
        for fd in free_domains:
            if fd.startswith("*.") and domain.endswith(fd[1:]):
                is_free = True
                break
            elif fd.endswith(".*") and domain.startswith(fd[:-2]):
                is_free = True
                break

    if is_free:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please use your official company email address. Free email providers (Gmail, Yahoo, Outlook, etc.) are not allowed for business accounts."
        )

    # 5. Check disposable / temporary domain blocklist
    disposable_domains = _load_domain_set("disposable_email_domains.txt")
    if domain in disposable_domains:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Temporary or disposable email addresses are strictly prohibited."
        )

    # 6. Check DNS MX records
    if not check_mx_records(domain):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"The domain '{domain}' does not have valid mail server (MX) records."
        )

    return normalized_email, domain

