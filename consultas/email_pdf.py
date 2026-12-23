"""Geração dos PDFs de e-mail usando os mesmos templates da impressão do sistema.

A impressão no navegador e o anexo do e-mail compartilham o HTML/CSS dos
templates oficiais. Assim, assinatura, cabeçalho, fotografias, formatação e
paginação não são reconstruídos por um segundo layout em ReportLab.
"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
from html import escape

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone


class _PrescricaoHTMLSeguro(HTMLParser):
    """Mantém somente a formatação permitida pelo editor de prescrição."""

    TAGS = {"b", "strong", "i", "em", "br", "div", "p"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag not in self.TAGS:
            return

        if tag == "br":
            self.partes.append("<br>")
            return

        atributos = dict(attrs)
        estilo = atributos.get("style", "")
        alinhamento = ""
        for declaracao in estilo.split(";"):
            nome, separador, valor = declaracao.partition(":")
            if separador and nome.strip().lower() == "text-align":
                valor = valor.strip().lower()
                if valor in {"left", "center", "right", "justify"}:
                    alinhamento = valor
                break

        atributo_estilo = f' style="text-align:{alinhamento}"' if alinhamento else ""
        self.partes.append(f"<{tag}{atributo_estilo}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.TAGS and tag != "br":
            self.partes.append(f"</{tag}>")

    def handle_data(self, data):
        self.partes.append(escape(data))

    def html_seguro(self, valor):
        self.feed(valor or "")
        return "".join(self.partes)


def _url_fetcher(url, default_url_fetcher):
    """Resolve arquivos estáticos e fotos diretamente do disco do servidor."""
    parsed = urlparse(url)
    caminho_url = unquote(parsed.path or "")

    mapeamentos = (
        (settings.STATIC_URL, Path(settings.STATIC_ROOT)),
        (settings.MEDIA_URL, Path(settings.MEDIA_ROOT)),
    )

    for prefixo, raiz in mapeamentos:
        prefixo = prefixo.strip("/") + "/"
        caminho_normalizado = caminho_url.lstrip("/")
        if caminho_normalizado.startswith(prefixo):
            relativo = caminho_normalizado[len(prefixo):]
            arquivo = (raiz / relativo).resolve()
            try:
                arquivo.relative_to(raiz.resolve())
            except ValueError:
                return {"string": b"", "mime_type": "application/octet-stream"}
            if arquivo.is_file():
                return default_url_fetcher(arquivo.as_uri())

    return default_url_fetcher(url)


def _renderizar_pdf(template, contexto, request):
    # Importação tardia: uma ausência de bibliotecas nativas do renderizador
    # não deve impedir o Django de iniciar; o erro ocorrerá apenas ao gerar PDF.
    try:
        from weasyprint import HTML, default_url_fetcher
    except (ImportError, OSError) as erro:
        raise RuntimeError(
            "O renderizador de PDF precisa do WeasyPrint e das bibliotecas "
            "nativas Pango/Cairo instaladas no servidor."
        ) from erro

    html = render_to_string(template, contexto, request=request)
    return HTML(
        string=html,
        base_url=request.build_absolute_uri("/"),
        url_fetcher=lambda url: _url_fetcher(url, default_url_fetcher),
        media_type="print",
    ).write_pdf(optimize_images=True)


def _idade_paciente(paciente):
    nascimento = paciente.data_nascimento
    if not nascimento:
        return ""
    hoje = timezone.localdate()
    return hoje.year - nascimento.year - (
        (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
    )


def gerar_pdf_consulta(consulta, fotos, request):
    """Gera o anexo a partir do template oficial de impressão da consulta."""
    return _renderizar_pdf(
        "consultas/imprimir_consulta.html",
        {
            "consulta": consulta,
            "paciente": consulta.paciente,
            "idade": _idade_paciente(consulta.paciente),
            "fotos": fotos,
            "pdf_mode": True,
        },
        request,
    )


def gerar_pdf_prescricao(prescricao, request):
    """Gera o anexo a partir do template oficial de impressão da prescrição."""
    paciente = prescricao.paciente or prescricao.consulta.paciente
    parser = _PrescricaoHTMLSeguro()
    texto_html = parser.html_seguro(prescricao.texto)

    return _renderizar_pdf(
        "consultas/prescricao.html",
        {
            "prescricao": prescricao,
            "paciente": paciente,
            "consulta": prescricao.consulta,
            "pdf_mode": True,
            "texto_prescricao_pdf": texto_html,
        },
        request,
    )
