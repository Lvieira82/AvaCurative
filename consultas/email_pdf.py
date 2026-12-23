"""Geração dos anexos PDF por ReportLab, preservando as assinaturas da view."""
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
    Image as ReportLabImage,
)

VERDE = colors.HexColor("#0b3f25")
OLIVA = colors.HexColor("#4f6842")
TEXTO = colors.HexColor("#111111")
FUNDO_TAG = colors.HexColor("#e7eee2")
BORDA_TAG = colors.HexColor("#cfd8c9")
LARGURA = 166 * mm


def _estilos():
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "AvaTituloEmail", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=15.75, leading=18, textColor=OLIVA, alignment=TA_LEFT,
        ),
        "subtitulo": ParagraphStyle(
            "AvaSubtituloEmail", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=7.5, leading=9, textColor=OLIVA,
        ),
        "data": ParagraphStyle(
            "AvaDataEmail", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8, leading=9, alignment=TA_RIGHT, textColor=TEXTO,
        ),
        "info": ParagraphStyle(
            "AvaInfoEmail", parent=base["Normal"], fontName="Helvetica",
            fontSize=9, leading=10.1, textColor=TEXTO, spaceAfter=0.7 * mm,
        ),
        "secao": ParagraphStyle(
            "AvaSecaoEmail", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=7.5, leading=9, textColor=OLIVA,
            spaceBefore=1.2 * mm, spaceAfter=0.5 * mm,
        ),
        "corpo": ParagraphStyle(
            "AvaCorpoEmail", parent=base["Normal"], fontName="Helvetica",
            fontSize=9, leading=12.15, alignment=TA_JUSTIFY,
            textColor=TEXTO, spaceAfter=0.8 * mm,
        ),
        "prescricao": ParagraphStyle(
            "AvaPrescricaoEmail", parent=base["Normal"], fontName="Helvetica",
            fontSize=9, leading=12.15, alignment=TA_JUSTIFY, textColor=TEXTO,
        ),
        "tag": ParagraphStyle(
            "AvaTagEmail", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=7.5, leading=9, textColor=OLIVA, alignment=TA_CENTER,
        ),
        "legal": ParagraphStyle(
            "AvaLegalEmail", parent=base["Normal"], fontName="Helvetica",
            fontSize=5.25, leading=6, alignment=TA_CENTER, textColor=TEXTO,
        ),
        "profissional": ParagraphStyle(
            "AvaProfissionalEmail", parent=base["Normal"], fontName="Helvetica",
            fontSize=6, leading=6.72, alignment=TA_CENTER,
            textColor=colors.HexColor("#315c35"),
        ),
    }


def _imagem_estatica(nome, largura, altura):
    caminho = finders.find("img/" + nome)
    if not caminho:
        return None
    try:
        return ReportLabImage(caminho, width=largura, height=altura, kind="proportional")
    except (OSError, ValueError):
        return None


def _documento(buffer, titulo, paciente):
    return SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=22 * mm, leftMargin=22 * mm,
        topMargin=8 * mm, bottomMargin=11 * mm,
        title=f"{titulo} - {paciente.nome}",
        author="Ava Curativos",
    )


def _cabecalho(estilos, altura=12.7 * mm):
    marca = Paragraph(
        "<b>Ava Curativos</b>",
        ParagraphStyle("AvaMarcaEmail", fontName="Helvetica-Bold",
                       fontSize=11, leading=12, textColor=colors.white),
    )
    contato = Paragraph(
        "Contato: (75) 98141-9840<br/>Instagram: @enfaannavitoria",
        ParagraphStyle("AvaContatoEmail", fontName="Helvetica-Bold",
                       fontSize=6, leading=7, textColor=colors.white,
                       alignment=TA_RIGHT),
    )
    logo = _imagem_estatica("logo_ava.png", 9.5 * mm, 9.5 * mm)
    tabela = Table([[logo or "", marca, contato]],
                   colWidths=[13 * mm, 88 * mm, 65 * mm], rowHeights=[altura])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), VERDE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 0.5 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0.5 * mm),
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
    bloco = [assinatura] if assinatura else []
    bloco.append(profissional)
    folha_base = _imagem_estatica("folha_base.png", 25 * mm, 25 * mm)
    tabela = Table([[legal, bloco, folha_base or ""]],
                   colWidths=[38.4 * mm, 60.9 * mm, 25.1 * mm], hAlign="CENTER")
    tabela.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 1 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 0.5 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return tabela


def _linha():
    tabela = Table([[""]], colWidths=[LARGURA], rowHeights=[0.4 * mm])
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
    tabela = Table([[Paragraph(tag, estilos["tag"]) for tag in tags]], hAlign="LEFT")
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), FUNDO_TAG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDA_TAG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 1 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1 * mm),
    ]))
    return tabela


def _imagem_foto(foto):
    """Usa o caminho local do storage quando disponível, evitando cópia desnecessária."""
    try:
        caminho = foto.imagem.path
        return ReportLabImage(caminho, width=53 * mm, height=19.05 * mm, kind="proportional")
    except (AttributeError, NotImplementedError, OSError, ValueError):
        try:
            foto.imagem.open("rb")
            dados = BytesIO(foto.imagem.read())
            foto.imagem.close()
            return ReportLabImage(dados, width=75 * mm, height=19 * mm, kind="proportional")
        except Exception:
            try:
                foto.imagem.close()
            except Exception:
                pass
            return None


class _ParserPrescricao(HTMLParser):
    def __init__(self, estilos):
        super().__init__(convert_charrefs=True)
        self.estilos = estilos
        self.resultado = []
        self.partes = []
        self.alinhamento = TA_LEFT

    def _finalizar(self):
        conteudo = "".join(self.partes).strip()
        if conteudo:
            estilo = ParagraphStyle(
                "AvaPrescricaoBloco", parent=self.estilos["prescricao"],
                alignment=self.alinhamento,
            )
            self.resultado.append(Paragraph(conteudo, estilo))
            self.resultado.append(Spacer(1, 0.8 * mm))
        self.partes = []

    def handle_starttag(self, tag, attrs):
        if tag in ("div", "p"):
            self._finalizar()
            estilo = dict(attrs).get("style", "")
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
    paciente = consulta.paciente
    estilos = _estilos()
    buffer = BytesIO()
    doc = _documento(buffer, "Evolução de Enfermagem", paciente)
    story = [_cabecalho(estilos), Spacer(1, 2.65 * mm)]

    topo_img = _imagem_estatica("folha_topo.png", 39.7 * mm, 20 * mm)
    if topo_img:
        story.extend([topo_img, Spacer(1, 0.5 * mm)])

    nascimento = paciente.data_nascimento
    idade = ""
    if nascimento:
        hoje = timezone.localdate()
        idade = hoje.year - nascimento.year - (
            (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
        )

    titulo = Paragraph(
        "EVOLUÇÃO DE ENFERMAGEM<br/><font size='7' color='#4f6842'>"
        "ESTOMATERAPEUTA</font>",
        estilos["titulo"],
    )
    topo = Table([[
        titulo, Paragraph(f"DATA: {consulta.criada_em:%d/%m/%Y}", estilos["data"])
    ]], colWidths=[116 * mm, 54 * mm])
    topo.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.extend([topo, Spacer(1, 1.05 * mm)])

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
    story.extend([Spacer(1, 1.85 * mm), _linha()])

    anamnese = consulta.anamnese or (
        consulta.descricao if not consulta.diagnostico_clinico and not consulta.conduta else ""
    )
    if anamnese:
        story.extend([
            Paragraph("• ANAMNESE", estilos["secao"]),
            Paragraph(_texto(anamnese), estilos["corpo"]),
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
        story.extend([Spacer(1, 0.5 * mm), _marcadores(tags, estilos)])

    fotos_renderizadas = [
        imagem for imagem in (_imagem_foto(f) for f in list(fotos or [])[:6])
        if imagem is not None
    ]
    if fotos_renderizadas:
        story.extend([
            Spacer(1, 1.5 * mm),
            Paragraph("FOTOGRAFIAS DO ATENDIMENTO", estilos["secao"]),
        ])
        # Duas fotografias por linha, com a mesma altura visual da grade do template.
        linhas = []
        for i in range(0, len(fotos_renderizadas), 3):
            linha = fotos_renderizadas[i:i + 3]
            while len(linha) < 3:
                linha.append("")
            linhas.append(linha)
        galeria = Table(linhas, colWidths=[55.33 * mm, 55.33 * mm, 55.34 * mm], hAlign="CENTER")
        galeria.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BOX", (0, 0), (-1, -1), 0.6, OLIVA),
            ("INNERGRID", (0, 0), (-1, -1), 0.3, BORDA_TAG),
            ("LEFTPADDING", (0, 0), (-1, -1), 1 * mm),
            ("RIGHTPADDING", (0, 0), (-1, -1), 1 * mm),
            ("TOPPADDING", (0, 0), (-1, -1), 0.5 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0.5 * mm),
        ]))
        story.append(galeria)

    story.extend([Spacer(1, 2.12 * mm), _rodape(estilos)])
    doc.build(story)
    return buffer.getvalue()


def gerar_pdf_prescricao(prescricao):
    paciente = prescricao.paciente or (
        prescricao.consulta.paciente if prescricao.consulta else None
    )
    if paciente is None:
        raise ValueError("Não foi possível identificar o paciente da prescrição.")

    estilos = _estilos()
    buffer = BytesIO()
    doc = _documento(buffer, "Prescrição", paciente)
    story = [_cabecalho(estilos, altura=15 * mm), Spacer(1, 3 * mm)]

    topo = _imagem_estatica("folha_topo.png", 55 * mm, 14 * mm)
    if topo:
        story.extend([topo, Spacer(1, 1 * mm)])

    story.append(Paragraph(
        f'<font color="#4f6842"><b>DATA:</b></font> {timezone.localdate():%d/%m/%Y}',
        estilos["info"],
    ))
    story.append(Paragraph(
        f'<font color="#4f6842"><b>PACIENTE:</b></font> {_texto(paciente.nome.upper())}',
        estilos["info"],
    ))
    story.extend([Spacer(1, 1 * mm), _linha(), Spacer(1, 3 * mm)])
    story.extend(_ParserPrescricao(estilos).blocos(prescricao.texto or ""))
    story.extend([Spacer(1, 3 * mm), _rodape(estilos)])
    doc.build(story)
    return buffer.getvalue()
