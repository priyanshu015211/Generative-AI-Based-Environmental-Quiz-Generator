"""Minimal SMTP delivery for account verification and password recovery.

The message body contains a short-lived one-use token link. This module never logs
recipient addresses, credentials, message bodies or token values.
"""
from __future__ import annotations

import logging
import os
import re
import smtplib
from email.message import EmailMessage
from email.utils import parseaddr
from urllib.parse import urlencode, urlsplit

logger = logging.getLogger(__name__)


def smtp_is_configured() -> bool:
    required = ("SMTP_HOST", "SMTP_PORT", "SMTP_FROM", "ECOQUIZ_PUBLIC_URL")
    if not all(os.getenv(name, "").strip() for name in required):
        return False
    try:
        port = int(os.getenv("SMTP_PORT", ""))
    except ValueError:
        return False
    if not 1 <= port <= 65535:
        return False
    if bool(os.getenv("SMTP_USER", "").strip()) != bool(os.getenv("SMTP_PASSWORD", "")):
        return False
    try:
        _public_base_url()
    except RuntimeError:
        return False
    sender = os.getenv("SMTP_FROM", "").strip()
    sender_address = parseaddr(sender)[1]
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", sender_address)) and "\r" not in sender and "\n" not in sender


def _public_base_url() -> str:
    value = os.getenv("ECOQUIZ_PUBLIC_URL", "").strip().rstrip("/")
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
        raise RuntimeError("ECOQUIZ_PUBLIC_URL must be an HTTPS public origin without credentials, paths or query parameters.")
    return value


def send_account_action_email(*, recipient: str, display_name: str, token: str, purpose: str) -> None:
    if purpose not in {"VERIFY_EMAIL", "RESET_PASSWORD"}:
        raise ValueError("Unsupported email action.")
    if not smtp_is_configured():
        raise RuntimeError("SMTP_HOST, SMTP_FROM and ECOQUIZ_PUBLIC_URL must be configured for account email delivery.")

    base_url = _public_base_url()
    is_verification = purpose == "VERIFY_EMAIL"
    query_key = "verify_email" if is_verification else "reset_password"
    action_url = f"{base_url}/#{urlencode({query_key: token})}"
    if is_verification:
        subject = "Verify your EcoQuiz AI email address"
        action_label = "verify your email address"
        expiry = "This link expires in 60 minutes and can be used once."
    else:
        subject = "Reset your EcoQuiz AI password"
        action_label = "reset your password"
        expiry = "This link expires in 20 minutes and can be used once."

    message = EmailMessage()
    message["From"] = os.getenv("SMTP_FROM", "").strip()
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(
        f"Hello {display_name},\n\n"
        f"Use the link below to {action_label}:\n{action_url}\n\n"
        f"{expiry}\n\n"
        "If you did not request this, you can ignore this email. Do not forward this link.\n\n"
        "EcoQuiz AI\n"
    )

    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    timeout = 12
    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, timeout=timeout) as server:
                if username:
                    server.login(username, password)
                server.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=timeout) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                if username:
                    server.login(username, password)
                server.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        # Log only the action type; never log recipient, token, message body or secrets.
        logger.error("SMTP delivery failed for account action %s.", purpose)
        raise RuntimeError("Account email delivery failed. Check the configured SMTP service.") from exc
