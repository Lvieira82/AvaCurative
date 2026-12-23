"""Geração dos anexos PDF por ReportLab.

Mantém o gerador atual e as funções chamadas pela view de e-mail.
Somente o conteúdo/apresentação dos PDFs é tratado neste módulo.
"""
from html.parser import HTMLParser
from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib.staticfiles import finders
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as ReportLabImage, KeepTogether,
)

VERDE = colors.HexColor("#0b3f25")
OLIVA = colors.HexColor("#4f6842")
TEXTO = colors.HexColor("#111111")
FUNDO_TAG = colors.HexColor("#e7eee2")
BORDA_TAG = colors.HexColor("#cfd8c9")
LARGURA = 170 * mm


def _estilos():
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "AvaTituloPDF", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=17, leading=20, textColor=OLIVA, alignment=TA_LEFT,
            spaceAfter=1 * mm,
        ),
        "subtitulo": ParagraphStyle(
            "AvaSubtituloPDF", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8, leading=10, textColor=OLIVA, spaceAfter=2 * mm,
        ),
        "data": ParagraphStyle(
            "AvaDataPDF", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8, leading=10, alignment=TA_RIGHT, textColor=TEXTO,
        ),
        "info": ParagraphStyle(
            "AvaInfoPDF", parent=base["Normal"], fontName="Helvetica",
            fontSize=8.5, leading=11, textColor=TEXTO, spaceAfter=1 * mm,
        ),
        "secao": ParagraphStyle(
            "AvaSecaoPDF", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8, leading=10, textColor=OLIVA,
            spaceBefore=2 * mm, spaceAfter=1 * mm,
        ),
        "corpo": ParagraphStyle(
            "AvaCorpoPDF", parent=base["Normal"], fontName="Helvetica",
            fontSize=8.5, leading=11.5, alignment=TA_JUSTIFY,
            textColor=TEXTO, spaceAfter=1.5 * mm,
        ),
        "prescricao": ParagraphStyle(
            "AvaPrescricaoPDF", parent=base["Normal"], fontName="Helvetica",
            fontSize=11, leading=16.5, alignment=TA_LEFT,
            textColor=TEXTO, spaceAfter=1.5 * mm,
        ),
        "tag": ParagraphStyle(
            "AvaTagPDF", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8, leading=10, textColor=OLIVA, alignment=TA_CENTER,
        ),
        "legal": ParagraphStyle(
            "AvaLegalPDF", parent=base["Normal"], fontName="Helvetica",
            fontSize=5.2, leading=6, alignment=TA_CENTER, textColor=TEXTO,
        ),
        "profissional": ParagraphStyle(
            "AvaProfissionalPDF", parent=base["Normal"], fontName="Helvetica",
            fontSize=6.2, leading=7.5, alignment=TA_CENTER,
            textColor=colors.HexColor("#315c35"),
        ),
    }


def _imagem_estatica(nome, largura, altura):
    """Carrega imagem estática sem tornar sua ausência um erro no envio."""
    caminho = finders.find("img/" + nome)
    if not caminho:
        return None
    try:
        return ReportLabImage(caminho, width=largura, height=altura, kind="proportional")
    except Exception:
        return None


def _documento(buffer, titulo, paciente):
    return SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=20 * mm, leftMargin=20 * mm,
        topMargin=8 * mm, bottomMargin=8 * mm,
        title=f"{titulo} - {paciente.nome}",
        author="Ava Curativos",
    )


def _cabecalho(estilos, altura=15 * mm):
    marca = Paragraph(
        "<b>Ava Curativos</b>",
        ParagraphStyle("AvaMarcaPDF", fontName="Helvetica-Bold",
                       fontSize=12, leading=14, textColor=colors.white),
    )
    contato = Paragraph(
        "Contato: (75) 98141-9840<br/>Instagram: @enfaannavitoria",
        ParagraphStyle("AvaContatoPDF", fontName="Helvetica-Bold",
                       fontSize=6.5, leading=8, textColor=colors.white,
                       alignment=TA_RIGHT),
    )
    logo = _imagem_estatica("logo_ava.png", 12 * mm, 12 * mm)
    tabela = Table([[logo or "", marca, contato]],
                   colWidths=[18 * mm, 87 * mm, 65 * mm],
                   rowHeights=[altura])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), VERDE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 1 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1 * mm),
    ]))
    return tabela


def _rodape(estilos):
    legal = Paragraph(
        "ART. 88. TODO PACIENTE OU SEU REPRESENTANTE LEGAL TEM O DIREITO "
        "DE SOLICITAR E RECEBER CÓPIA DO RESPECTIVO PRONTUÁRIO.",
        estilos["legal"],
    )
    assinatura = _imagem_estatica("assinatura.png", 18 * mm, 12 * mm)
    profissional = Paragraph(
        "____________________________________<br/>"
        "Enfa. Anna Vitória Alves<br/>"
        "Estomaterapeuta - COREN-BA: 778832ENF<br/>"
        "Feira de Santana-BA<br/>Contato: (75) 98141-9840<br/>"
        "Instagram: @enfaannavitoria",
        estilos["profissional"],
    )
    folha_base = _imagem_estatica("folha_base.png", 23 * mm, 25 * mm)
    tabela = Table(
        [
            [legal, assinatura or "", folha_base or ""],
            ["", profissional, ""],
        ],
        colWidths=[43 * mm, 82 * mm, 35 * mm],
        hAlign="CENTER",
    )
    tabela.setStyle(TableStyle([
        ("SPAN", (0, 0), (0, 1)),
        ("SPAN", (2, 0), (2, 1)),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 1 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 1 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return KeepTogether([Spacer(1, 5 * mm), tabela])


def _linha():
    tabela = Table([[""]], colWidths=[LARGURA], rowHeights=[0.5 * mm])
    tabela.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, -1), 1, OLIVA),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return tabela


def _texto(texto):
    return escape(str(texto or "")).replace("\n", "<br/>")


def _marcadores(tags, estilos):
    celulas = [[Paragraph(tag, estilos["tag"]) for tag in tags]]
    tabela = Table(celulas, hAlign="LEFT")
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), FUNDO_TAG),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDA_TAG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))
    return tabela


class _ParserPrescricao(HTMLParser):
    """Converte os blocos do editor em parágrafos ReportLab com alinhamento."""
    def __init__(self, estilos):
        super().__init__(convert_charrefs=True)
        self.estilos = estilos
        self.resultado = []
        self.partes = []
        self.alinhamento = TA_LEFT
        self.negrito = 0
        self.italico = 0

    def _finalizar(self):
        conteudo = "".join(self.partes).strip()
        if conteudo:
            estilo = ParagraphStyle(
                "AvaPrescricaoBloco",
                parent=self.estilos["prescricao"],
                alignment=self.alinhamento,
            )
            self.resultado.append(Paragraph(conteudo, estilo))
            self.resultado.append(Spacer(1, 1 * mm))
        self.partes = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("div", "p"):
            self._finalizar()
            estilo = attrs.get("style", "")
            alinhamento = ""
            for regra in estilo.split(";"):
                if ":" in regra:
                    chave, valor = regra.split(":", 1)
                    if chave.strip().lower() == "text-align":
                        alinhamento = valor.strip().lower()
            self.alinhamento = {
                "left": TA_LEFT, "center": TA_CENTER,
                "right": TA_RIGHT, "justify": TA_JUSTIFY,
            }.get(alinhamento, TA_LEFT)
        elif tag == "br":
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
            self._finalizar()
            self.alinhamento = TA_LEFT

    def handle_data(self, data):
        self.partes.append(escape(data))

    def blocos(self, html):
        self.feed(html or "")
        self._finalizar()
        return self.resultado


def gerar_pdf_consulta(consulta, fotos):
    """Gera evolução com os mesmos campos e elementos da impressão do sistema."""
    paciente = consulta.paciente
    estilos = _estilos()
    buffer = BytesIO()
    doc = _documento(buffer, "Evolução de Enfermagem", paciente)
    story = [_cabecalho(estilos), Spacer(1, 3 * mm)]

    logo_topo = _imagem_estatica("folha_topo.png", 40 * mm, 12 * mm)
    if logo_topo:
        story.extend([logo_topo, Spacer(1, 1 * mm)])

    nascimento = paciente.data_nascimento
    idade = ""
    if nascimento:
        hoje = timezone.localdate()
        idade = hoje.year - nascimento.year - (
            (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
        )

    titulo_topo = Paragraph(
        "EVOLUÇÃO DE ENFERMAGEM<br/><font size='8' color='#4f6842'>"
        "ESTOMATERAPEUTA</font>",
        estilos["titulo"],
    )
    topo = Table([[
        titulo_topo,
        Paragraph(f"DATA: {consulta.criada_em:%d/%m/%Y}", estilos["data"]),
    ]], colWidths=[116 * mm, 54 * mm])
    topo.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.extend([topo, Spacer(1, 1 * mm)])

    for rotulo, valor in (
        ("PACIENTE:", paciente.nome.upper()),
        ("IDADE:", f"{idade} anos" if idade != "" else ""),
        ("TELEFONE:", getattr(paciente, "telefone", "") or ""),
        ("DIAGNÓSTICO CLÍNICO:", consulta.diagnostico_clinico or ""),
    ):
        story.append(Paragraph(
            f'<font color="#4f6842"><b>{rotulo}</b></font> {_texto(valor)}',
            estilos["info"],
        ))
    story.extend([Spacer(1, 1 * mm), _linha()])

    if consulta.anamnese:
        story.extend([
            Paragraph("• ANAMNESE", estilos["secao"]),
            Paragraph(_texto(consulta.anamnese), estilos["corpo"]),
        ])
    if consulta.conduta:
        story.extend([
            Paragraph("• OUTRAS CONDUTAS", estilos["secao"]),
            Paragraph(_texto(consulta.conduta), estilos["corpo"]),
        ])

    tags = []
    if consulta.diabetes:
        tags.append("DM")
    if consulta.hipertensao:
        tags.append("HAS")
    if tags:
        story.extend([Spacer(1, 1 * mm), _marcadores(tags, estilos)])

    imagens = []
    for foto in list(fotos or [])[:6]:
        try:
            foto.imagem.open("rb")
            dados = BytesIO(foto.imagem.read())
            foto.imagem.close()
            imagens.append(ReportLabImage(
                dados, width=51 * mm, height=25 * mm, kind="proportional"
            ))
        except Exception:
            try:
                foto.imagem.close()
            except Exception:
                pass

    if imagens:
        story.append(Spacer(1, 3 * mm))
        linhas = [imagens[i:i + 3] for i in range(0, len(imagens), 3)]
        tabela_fotos = Table(linhas, colWidths=[56.6 * mm] * 3)
        tabela_fotos.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BOX", (0, 0), (-1, -1), 0.6, OLIVA),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDA_TAG),
            ("LEFTPADDING", (0, 0), (-1, -1), 1 * mm),
            ("RIGHTPADDING", (0, 0), (-1, -1), 1 * mm),
            ("TOPPADDING", (0, 0), (-1, -1), 1 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1 * mm),
        ]))
        story.append(tabela_fotos)

    story.append(_rodape(estilos))
    doc.build(story)
    return buffer.getvalue()


def gerar_pdf_prescricao(prescricao):
    """Gera prescrição com o texto formatado e a assinatura do modelo oficial."""
    paciente = prescricao.paciente or (
        prescricao.consulta.paciente if prescricao.consulta else None
    )
    if paciente is None:
        raise ValueError("Não foi possível identificar o paciente da prescrição.")

    estilos = _estilos()
    buffer = BytesIO()
    doc = _documento(buffer, "Prescrição", paciente)
    story = [_cabecalho(estilos, altura=18 * mm), Spacer(1, 5 * mm)]

    topo = _imagem_estatica("folha_topo.png", 58 * mm, 18 * mm)
    if topo:
        story.extend([topo, Spacer(1, 2 * mm)])

    story.append(Paragraph(
        f'<font color="#4f6842"><b>DATA:</b></font> {timezone.localdate():%d/%m/%Y}',
        estilos["info"],
    ))
    story.append(Paragraph(
        f'<font color="#4f6842"><b>PACIENTE:</b></font> {_texto(paciente.nome.upper())}',
        estilos["info"],
    ))
    story.extend([Spacer(1, 2 * mm), _linha(), Spacer(1, 4 * mm)])

    parser = _ParserPrescricao(estilos)
    story.extend(parser.blocos(prescricao.texto or ""))

    story.append(_rodape(estilos))
    doc.build(story)
    return buffer.getvalue()
