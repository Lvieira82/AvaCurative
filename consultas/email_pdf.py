"""Geração de PDFs anexáveis aos e-mails enviados aos pacientes."""
from html.parser import HTMLParser
from io import BytesIO

from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as ReportLabImage, KeepTogether
)


VERDE = colors.HexColor("#0b3f25")
OLIVA = colors.HexColor("#4f6842")


class TextoHTML(HTMLParser):
    """Converte HTML simples do editor de prescrição em texto seguro."""
    def __init__(self):
        super().__init__()
        self.partes = []

    def handle_data(self, data):
        if data:
            self.partes.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "p", "div"):
            self.partes.append("\n")

    def texto(self, html):
        self.feed(html or "")
        return "".join(self.partes).strip()


def _paragrafo(texto, estilo):
    texto = (texto or "").strip()
    if not texto:
        return None
    texto = (texto.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace("\n", "<br/>"))
    return Paragraph(texto, estilo)


def _base_pdf(titulo, paciente):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=18*mm, leftMargin=18*mm,
        topMargin=16*mm, bottomMargin=16*mm,
        title=f"{titulo} - {paciente.nome}",
        author="Ava Curativos",
    )
    estilos = getSampleStyleSheet()
    estilos.add(ParagraphStyle(
        name="AvaTitulo", parent=estilos["Title"], fontName="Helvetica-Bold",
        fontSize=16, leading=20, textColor=OLIVA, alignment=TA_CENTER,
        spaceAfter=5*mm,
    ))
    estilos.add(ParagraphStyle(
        name="AvaCorpo", parent=estilos["BodyText"], fontName="Helvetica",
        fontSize=9, leading=13, alignment=TA_JUSTIFY, spaceAfter=3*mm,
    ))
    estilos.add(ParagraphStyle(
        name="AvaLabel", parent=estilos["BodyText"], fontName="Helvetica-Bold",
        fontSize=9, leading=12, textColor=OLIVA, spaceBefore=2*mm,
        spaceAfter=1*mm,
    ))
    estilos.add(ParagraphStyle(
        name="AvaRodape", parent=estilos["BodyText"], fontSize=7,
        leading=9, alignment=TA_CENTER, textColor=OLIVA,
    ))
    story = []
    cabecalho = Table(
        [[Paragraph("<b>Ava Curativos</b>", ParagraphStyle(
            "marca", parent=estilos["BodyText"], textColor=colors.white,
            fontSize=13, alignment=TA_CENTER))]],
        colWidths=[174*mm],
    )
    cabecalho.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), VERDE),
        ("BOX", (0,0), (-1,-1), 0, VERDE),
        ("TOPPADDING", (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
    ]))
    story.extend([cabecalho, Spacer(1, 5*mm),
                  Paragraph(titulo.upper(), estilos["AvaTitulo"]),
                  Paragraph(f"<b>Paciente:</b> {paciente.nome}", estilos["AvaCorpo"]),
                  Paragraph(f"<b>Data de emissão:</b> {timezone.localdate():%d/%m/%Y}", estilos["AvaCorpo"]),
                  Spacer(1, 2*mm)])
    return buffer, doc, story, estilos


def gerar_pdf_consulta(consulta, fotos):
    paciente = consulta.paciente
    buffer, doc, story, estilos = _base_pdf("Evolução de Enfermagem", paciente)
    campos = [
        ("Diagnóstico clínico", consulta.diagnostico_clinico),
        ("Anamnese", consulta.anamnese or consulta.descricao),
        ("Conduta / evolução", consulta.conduta),
    ]
    for titulo, conteudo in campos:
        if conteudo:
            story.append(Paragraph(titulo, estilos["AvaLabel"]))
            p = _paragrafo(conteudo, estilos["AvaCorpo"])
            if p:
                story.append(p)
    marcadores = []
    if paciente.diabetes or consulta.diabetes:
        marcadores.append("Diabetes mellitus (DM)")
    if paciente.hipertensao or consulta.hipertensao:
        marcadores.append("Hipertensão arterial (HAS)")
    if marcadores:
        story.append(Paragraph("Condições clínicas: " + " | ".join(marcadores), estilos["AvaCorpo"]))
    if fotos:
        story.append(Paragraph("Fotografias do atendimento", estilos["AvaLabel"]))
        for foto in fotos:
            try:
                foto.imagem.open("rb")
                imagem_bytes = BytesIO(foto.imagem.read())
                foto.imagem.close()
                img = ReportLabImage(imagem_bytes, width=75*mm, height=48*mm, kind="proportional")
                story.append(img)
                story.append(Spacer(1, 2*mm))
            except (OSError, ValueError):
                continue
    story.extend([Spacer(1, 8*mm), Paragraph(
        "Enfa. Anna Vitória Alves<br/>Estomaterapeuta - COREN-BA: 778832ENF<br/>"
        "Ava Curativos", estilos["AvaRodape"])])
    doc.build(story)
    return buffer.getvalue()


def gerar_pdf_prescricao(prescricao):
    paciente = prescricao.paciente or prescricao.consulta.paciente
    buffer, doc, story, estilos = _base_pdf("Prescrição", paciente)
    parser = TextoHTML()
    texto = parser.texto(prescricao.texto)
    p = _paragrafo(texto, estilos["AvaCorpo"])
    if p:
        story.append(p)
    story.extend([Spacer(1, 12*mm), Paragraph(
        "Enfa. Anna Vitória Alves<br/>Estomaterapeuta - COREN-BA: 778832ENF<br/>"
        "Ava Curativos", estilos["AvaRodape"])])
    doc.build(story)
    return buffer.getvalue()
