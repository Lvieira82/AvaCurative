"""Geração dos PDFs anexados aos e-mails usando os templates oficiais de impressão.

As funções mantêm as assinaturas utilizadas pela view de envio. Assim, a rota,
a confirmação, o destinatário e o fluxo SMTP permanecem inalterados.
"""
import os

from bleach import clean
from bleach.css_sanitizer import CSSSanitizer
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.safestring import mark_safe
from weasyprint import HTML

from .forms import PrescricaoForm


def _base_url():
    """URL pública usada pelo renderizador para localizar static e media."""
    configurada = os.environ.get("SITE_URL")
    if configurada:
        return configurada.rstrip("/") + "/"

    host = next(
        (host for host in settings.ALLOWED_HOSTS if host not in ("localhost", "127.0.0.1", "*")),
        "avacurative.onrender.com",
    )
    return f"https://{host}/"


def _gerar_pdf_do_template(template, contexto):
    html = render_to_string(template, contexto)
    return HTML(
        string=html,
        base_url=_base_url(),
        media_type="print",
    ).write_pdf()


def gerar_pdf_consulta(consulta, fotos):
    """Gera o anexo com o mesmo template usado em Imprimir/Salvar PDF."""
    paciente = consulta.paciente
    idade = ""
    nascimento = paciente.data_nascimento
    if nascimento:
        hoje = timezone.localdate()
        idade = hoje.year - nascimento.year - (
            (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
        )

    return _gerar_pdf_do_template(
        "consultas/imprimir_consulta.html",
        {
            "consulta": consulta,
            "paciente": paciente,
            "idade": idade,
            "fotos": fotos,
        },
    )


def gerar_pdf_prescricao(prescricao):
    """Gera o anexo com o mesmo template e área de impressão da prescrição."""
    paciente = prescricao.paciente or (
        prescricao.consulta.paciente if prescricao.consulta else None
    )
    if paciente is None:
        raise ValueError("Não foi possível identificar o paciente da prescrição.")

    css_sanitizer = CSSSanitizer(allowed_css_properties=["text-align"])
    texto_seguro = clean(
        prescricao.texto or "",
        tags=["b", "strong", "i", "em", "br", "div", "p"],
        attributes={"div": ["style"], "p": ["style"]},
        css_sanitizer=css_sanitizer,
    )

    return _gerar_pdf_do_template(
        "consultas/prescricao.html",
        {
            "consulta": prescricao.consulta,
            "paciente": paciente,
            "prescricao": prescricao,
            "form": PrescricaoForm(instance=prescricao),
            "pdf_prescricao_html": mark_safe(texto_seguro),
        },
    )
