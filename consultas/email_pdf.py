"""Renderiza os próprios templates de impressão para anexos PDF."""
from weasyprint import HTML


def gerar_pdf_impressao(html, base_url):
    """Converte o HTML já usado na tela de impressão para PDF A4."""
    return HTML(string=html, base_url=base_url, media_type="print").write_pdf()
