import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.message import SafeMIMEText


class ResendEmailBackend(BaseEmailBackend):
    """Backend Django para envio pela API HTTPS da Resend."""

    api_url = "https://api.resend.com/emails"

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        api_key = getattr(settings, "RESEND_API_KEY", "")
        if not api_key:
            raise RuntimeError("RESEND_API_KEY não está configurada no ambiente.")

        enviados = 0
        for message in email_messages:
            if not self._send_message(message, api_key):
                continue
            enviados += 1
        return enviados

    def _send_message(self, message, api_key):
        payload = {
            "from": message.from_email or settings.DEFAULT_FROM_EMAIL,
            "to": list(message.to or []),
            "subject": message.subject or "",
            "text": message.body or "",
        }

        alternativas = getattr(message, "alternatives", []) or []
        for alternativa in alternativas:
            conteudo = getattr(alternativa, "content", "")
            tipo = getattr(alternativa, "mimetype", "")
            if tipo == "text/html":
                payload["html"] = conteudo
                break

        if message.cc:
            payload["cc"] = list(message.cc)
        if message.bcc:
            payload["bcc"] = list(message.bcc)
        if message.reply_to:
            payload["reply_to"] = list(message.reply_to)

        if not payload["to"]:
            return False

        request = Request(
            self.api_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=25) as response:
                status = response.status
                resposta = response.read().decode("utf-8", errors="replace")
        except HTTPError as erro:
            detalhe = erro.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Resend recusou o envio (HTTP {erro.code}): {detalhe[:1000]}"
            ) from erro
        except (URLError, TimeoutError, OSError) as erro:
            raise RuntimeError(f"Falha de comunicação com a API Resend: {erro}") from erro

        if not 200 <= status < 300:
            raise RuntimeError(
                f"Resend retornou HTTP {status}: {resposta[:1000]}"
            )

        return True
