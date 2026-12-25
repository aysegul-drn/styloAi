import logging
from typing import Protocol

import httpx

from app.core.config import settings
from app.core.security import hmac_digest

logger = logging.getLogger(__name__)


def _mask_target(target: str) -> str:
    if "@" in target:
        local, _, domain = target.partition("@")
        prefix = local[:1] if local else "*"
        return f"{prefix}***@{domain}"
    return f"***{target[-4:]}" if len(target) >= 4 else "****"


class SmsProvider(Protocol):
    async def send_otp(self, target: str, code: str, purpose: str) -> None: ...


class ConsoleSmsProvider:
    """Development SMS/OTP adapter that prints masked OTP to console."""

    def __init__(self) -> None:
        self.dev_outbox: dict[str, str] = {}

    async def send_otp(self, target: str, code: str, purpose: str) -> None:
        masked = _mask_target(target)
        if settings.app_env in ("development", "test"):
            self.dev_outbox[hmac_digest("otp_target", target)] = code
            logger.info("[DEV-OTP] target=%s purpose=%s dispatched", masked, purpose)


class NetgsmSmsProvider:
    """Adapter for Netgsm REST OTP gateway (TR)."""

    def __init__(self, api_key: str, sender_id: str) -> None:
        self._api_key = api_key
        self._sender_id = sender_id

    async def send_otp(self, target: str, code: str, purpose: str) -> None:
        message = f"StyloAI dogrulama kodunuz: {code} (5 dk gecerlidir)."
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                "https://api.netgsm.com.tr/sms/rest/v2/otp",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "msgheader": self._sender_id,
                    "msg": message,
                    "no": target.lstrip("+"),
                },
            )


class IletiMerkeziSmsProvider:
    """Adapter for Ileti Merkezi OTP gateway (TR)."""

    def __init__(self, api_key: str, sender_id: str) -> None:
        self._api_key = api_key
        self._sender_id = sender_id

    async def send_otp(self, target: str, code: str, purpose: str) -> None:
        message = f"StyloAI dogrulama kodunuz: {code} (5 dk gecerlidir)."
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                "https://api.iletimerkezi.com/v1/send-sms/json",
                json={
                    "request": {
                        "authentication": {"key": self._api_key},
                        "order": {
                            "sender": self._sender_id,
                            "message": {
                                "text": message,
                                "receipents": {"number": [target.lstrip("+")]},
                            },
                        },
                    }
                },
            )


class EmailNotifier:
    """Transactional security email notifier (account lockout & password reset)."""

    def __init__(self) -> None:
        self.lockout_alerts_sent: list[str] = []
        self.dev_reset_codes: dict[str, str] = {}
        self.dev_deletion_codes: dict[str, str] = {}

    async def send_account_locked_alert(self, email: str) -> None:
        email_hash = hmac_digest("email", email)
        self.lockout_alerts_sent.append(email_hash)
        if settings.app_env in ("development", "test"):
            logger.info(
                "[DEV-EMAIL] Account lockout security alert dispatched to %s",
                _mask_target(email),
            )

    async def send_password_reset_code(self, email: str, code: str) -> None:
        if settings.app_env in ("development", "test"):
            self.dev_reset_codes[hmac_digest("otp_target", email)] = code
            logger.info(
                "[DEV-EMAIL] Password reset code for %s",
                _mask_target(email),
            )

    async def send_account_deletion_code(self, email: str, code: str) -> None:
        if settings.app_env in ("development", "test"):
            self.dev_deletion_codes[hmac_digest("otp_target", email)] = code
            logger.info(
                "[DEV-EMAIL] Account/data deletion verification dispatched to %s",
                _mask_target(email),
            )


_console_sms = ConsoleSmsProvider()
_email_notifier = EmailNotifier()


def get_sms_provider() -> SmsProvider:
    provider = settings.sms_provider.lower().strip()
    if provider == "netgsm":
        return NetgsmSmsProvider(settings.sms_api_key, settings.sms_sender_id)
    if provider == "iletimerkezi":
        return IletiMerkeziSmsProvider(settings.sms_api_key, settings.sms_sender_id)
    return _console_sms


def get_email_notifier() -> EmailNotifier:
    return _email_notifier
