"""Geração dos PDFs de e-mail com o conteúdo da impressão oficial.

Mantém ReportLab e as assinaturas públicas usadas pela rota de e-mail.
Não altera view, URL, SMTP, destinatário ou configuração.
"""
from html.parser import HTMLParser
from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib.staticfiles import finders
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as ReportLabImage, KeepTogether,
)

VERDE = colors.HexColor("#0b3f25")
OLIVA = colors.HexColor("#4f6842")
FUNDO_TAG = colors.HexColor("#e7eee2")
BORDA_TAG = colors.HexColor("#cfd8c9")
LARGURA_UTIL = 174 * mm


def _imagem_estatica(nome, largura, altura=None):
    caminho = finders.find(f"img/{nome}")
    if not caminho:
        return None
    try:
        return ReportLabImage(caminho, width=largura, height=altura, kind="proportional")
    except (OSError, ValueError):
        return None


def _texto_seguro(texto):
    return escape(str(texto or "")).replace("\n", "<br/>")


def _estilos():
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "AvaTitulo", parent=base["Title"], fontName="Helvetica-Bold",
            fontSize=21, leading=24, textColor=OLIVA, alignment=TA_LEFT,
            spaceAfter=2 * mm,
        ),
        "subtitulo": ParagraphStyle(
            "AvaSubtitulo", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=10, leading=12, textColor=OLIVA, spaceAfter=3 * mm,
        ),
        "data": ParagraphStyle(
            "AvaData", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=9, leading=11, alignment=TA_RIGHT,
        ),
        "info": ParagraphStyle(
            "AvaInfo", parent=base["Normal"], fontName="Helvetica",
            fontSize=9, leading=12, textColor=colors.HexColor("#111111"),
            spaceAfter=1.5 * mm,
        ),
        "label": ParagraphStyle(
            "AvaLabel", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=9, leading=11, textColor=OLIVA, spaceBefore=2 * mm,
            spaceAfter=1 * mm,
        ),
        "corpo": ParagraphStyle(
            "AvaCorpo", parent=base["Normal"], fontName="Helvetica",
            fontSize=9, leading=12.15, alignment=TA_JUSTIFY,
            textColor=colors.HexColor("#111111"), spaceAfter=2 * mm,
        ),
        "prescricao": ParagraphStyle(
            "AvaPrescricao", parent=base["Normal"], fontName="Helvetica",
            fontSize=11.25, leading=17.4, alignment=TA_LEFT,
            textColor=colors.HexColor("#111111"), spaceAfter=1 * mm,
        ),
        "rodape": ParagraphStyle(
            "AvaRodape", parent=base["Normal"], fontName="Helvetica",
            fontSize=6, leading=7, alignment=TA_CENTER,
            textColor=colors.HexColor("#315c35"),
        ),
        "legal": ParagraphStyle(
            "AvaLegal", parent=base["Normal"], fontName="Helvetica",
            fontSize=5.2, leading=6, alignment=TA_CENTER,
            textColor=colors.HexColor("#111111"),
        ),
        "tag": ParagraphStyle(
            "AvaTag", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8, leading=10, textColor=OLIVA, alignment=TA_CENTER,
        ),
    }


def _cabecalho(estilos, altura=16 * mm):
    logo = _imagem_estatica("logo_ava.png", 12 * mm, 12 * mm)
    marca = Paragraph("<b>Ava Curativos</b>", ParagraphStyle(
        "AvaMarca", fontName="Helvetica-Bold", fontSize=12,
        leading=14, textColor=colors.white,
    ))
    contato = Paragraph(
        "Contato: (75) 98141-9840<br/>Instagram: @enfaannavitoria",
        ParagraphStyle("AvaContato", fontName="Helvetica-Bold",
                       fontSize=7, leading=9, textColor=colors.white,
                       alignment=TA_RIGHT),
    )
    esquerda = [logo, marca] if logo else [marca]
    tabela = Table([[esquerda, contato]], colWidths=[112 * mm, 62 * mm],
                   rowHeights=[altura])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), VERDE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))
    return tabela


def _rodape(estilos):
    legal = Paragraph(
        "ART. 88. TODO PACIENTE OU SEU REPRESENTANTE LEGAL TEM O DIREITO "
        "DE SOLICITAR E RECEBER CÓPIA DO RESPECTIVO PRONTUÁRIO.",
        estilos["legal"],
    )
    assinatura = _imagem_estatica("assinatura.png", 18 * mm)
    itens_assinatura = []
    if assinatura:
        itens_assinatura.append(assinatura)
    itens_assinatura.extend([
        Paragraph("________________________________________",
                  ParagraphStyle("LinhaAssinatura", fontSize=6, leading=7,
                                 alignment=TA_CENTER)),
        Paragraph(
            "Enfa. Anna Vitória Alves<br/>"
            "Estomaterapeuta - COREN-BA: 778832ENF<br/>"
            "Feira de Santana-BA<br/>"
            "Contato: (75) 98141-9840<br/>"
            "Instagram: @enfaannavitoria",
            estilos["rodape"],
        ),
    ])
    base = _imagem_estatica("folha_base.png", 22 * mm)
    celulas = [[legal, itens_assinatura, base or ""]]
    tabela = Table(celulas, colWidths=[42 * mm, 82 * mm, 35 * mm],
                   hAlign="CENTER")
    tabela.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 1 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return KeepTogether([Spacer(1, 7 * mm), tabela])


def _novo_documento(buffer, titulo, paciente):
    return SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=8 * mm, bottomMargin=8 * mm,
        title=f"{titulo} - {paciente.nome}",
        author="Ava Curativos",
    )


def _linha_divisoria():
    tabela = Table([[""]], colWidths=[LARGURA_UTIL], rowHeights=[0.5 * mm])
    tabela.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, -1), 1.2, OLIVA),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return tabela


def _texto_prescricao_html(html):
    """Preserva quebras, negrito e itálico permitidos pelo editor."""
    parser = _PrescricaoParser()
    parser.feed(html or "")
    return parser.saida()


class _PrescricaoParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.partes = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "div", "p"):
            self.partes.append("<br/>")
        elif tag in ("b", "strong"):
            self.partes.append("<b>")
        elif tag in ("i", "em"):
            self.partes.append("<i>")

    def handle_endtag(self, tag):
        if tag in ("b", "strong"):
            self.partes.append("</b>")
        elif tag in ("i", "em"):
            self.partes.append("</i>")
        elif tag in ("div", "p"):
            self.partes.append("<br/>")

    def handle_data(self, data):
        self.partes.append(escape(data))

    def saida(self):
        return "".join(self.partes).strip("<br/>")


def gerar_pdf_consulta(consulta, fotos):
    """Reproduz os dados exibidos no template oficial imprimir_consulta.html."""
    paciente = consulta.paciente
    estilos = _estilos()
    buffer = BytesIO()
    doc = _novo_documento(buffer, "Evolução de Enfermagem", paciente)
    story = [_cabecalho(estilos), Spacer(1, 3 * mm)]

    topo_img = _imagem_estatica("folha_topo.png", 40 * mm)
    if topo_img:
        story.extend([topo_img, Spacer(1, 1 * mm)])

    hoje = timezone.localdate()
    nascimento = paciente.data_nascimento
    idade = ""
    if nascimento:
        idade = hoje.year - nascimento.year - (
            (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
        )

    titulo = Paragraph("EVOLUÇÃO DE ENFERMAGEM", estilos["titulo"])
    subtitulo = Paragraph("ESTOMATERAPEUTA", estilos["subtitulo"])
    data = Paragraph(
        f"DATA: {consulta.criada_em:%d/%m/%Y}", estilos["data"]
    )
    topo = Table([[ [titulo, subtitulo], data ]],
                 colWidths=[118 * mm, 56 * mm])
    topo.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.extend([topo, Spacer(1, 1 * mm)])

    info = [
        ("PACIENTE:", paciente.nome.upper()),
        ("IDADE:", f"{idade} anos" if idade != "" else ""),
        ("TELEFONE:", getattr(paciente, "telefone", "") or ""),
        ("DIAGNÓSTICO CLÍNICO:", consulta.diagnostico_clinico or ""),
    ]
    for rotulo, valor in info:
        story.append(Paragraph(
            f'<font color="#4f6842"><b>{rotulo}</b></font> {_texto_seguro(valor)}',
            estilos["info"],
        ))
    story.extend([Spacer(1, 1 * mm), _linha_divisoria()])

    for titulo_secao, conteudo in (
        ("• ANAMNESE", consulta.anamnese),
        ("• OUTRAS CONDUTAS", consulta.conduta),
    ):
        if conteudo:
            story.append(Paragraph(titulo_secao, estilos["label"]))
            story.append(Paragraph(_texto_seguro(conteudo), estilos["corpo"]))

    tags = []
    if consulta.diabetes:
        tags.append("DM")
    if consulta.hipertensao:
        tags.append("HAS")
    if tags:
        celulas = [[Paragraph(tag, estilos["tag"]) for tag in tags]]
        tabela = Table(celulas, hAlign="LEFT")
        tabela.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), FUNDO_TAG),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDA_TAG),
            ("ROUNDEDCORNERS", [3, 3, 3, 3]),
            ("LEFTPADDING", (0, 0), (-1, -1), 4 * mm),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4 * mm),
            ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
        ]))
        story.extend([Spacer(1, 2 * mm), tabela])

    fotos_lista = list(fotos or [])
    if fotos_lista:
        story.append(Spacer(1, 3 * mm))
        celulas = []
        linha = []
        for foto in fotos_lista[:6]:
            try:
                foto.imagem.open("rb")
                dados = BytesIO(foto.imagem.read())
                foto.imagem.close()
                linha.append(ReportLabImage(
                    dados, width=52 * mm, height=25 * mm, kind="proportional"
                ))
            except (OSError, ValueError):
                continue
            if len(linha) == 3:
                celulas.append(linha)
                linha = []
        if linha:
            linha.extend([""] * (3 - len(linha)))
            celulas.append(linha)
        if celulas:
            galeria = Table(celulas, colWidths=[58 * mm] * 3)
            galeria.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOX", (0, 0), (-1, -1), 0.7, OLIVA),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDA_TAG),
                ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
                ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
            ]))
            story.append(galeria)

    story.append(_rodape(estilos))
    doc.build(story)
    return buffer.getvalue()


def gerar_pdf_prescricao(prescricao):
    """Reproduz cabeçalho, paciente, texto e assinatura do template de prescrição."""
    paciente = prescricao.paciente or (
        prescricao.consulta.paciente if prescricao.consulta else None
    )
    if paciente is None:
        raise ValueError("Não foi possível identificar o paciente da prescrição.")

    estilos = _estilos()
    buffer = BytesIO()
    doc = _novo_documento(buffer, "Prescrição", paciente)
    story = [_cabecalho(estilos, altura=20 * mm), Spacer(1, 5 * mm)]

    topo_img = _imagem_estatica("folha_topo.png", 58 * mm)
    if topo_img:
        story.extend([topo_img, Spacer(1, 2 * mm)])

    story.append(Paragraph(
        f'<font color="#4f6842"><b>DATA:</b></font> {timezone.localdate():%d/%m/%Y}',
        estilos["info"],
    ))
    story.append(Paragraph(
        f'<font color="#4f6842"><b>PACIENTE:</b></font> {_texto_seguro(paciente.nome.upper())}',
        estilos["info"],
    ))
    story.extend([Spacer(1, 2 * mm), _linha_divisoria(), Spacer(1, 4 * mm)])

    texto = _texto_prescricao_html(prescricao.texto)
    if texto:
        story.append(Paragraph(texto, estilos["prescricao"]))

    story.append(_rodape(estilos))
    doc.build(story)
    return buffer.getvalue()
