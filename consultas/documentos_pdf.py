from django.utils import timezone

from django.template.loader import render_to_string
def _renderizar_pdf(request, template, contexto):
    from weasyprint import HTML

    html = render_to_string(template, contexto, request=request)
    return HTML(
        string=html,
        base_url=request.build_absolute_uri("/"),
    ).write_pdf()


def gerar_pdf_consulta(request, consulta):
    hoje = timezone.localdate()
    nascimento = consulta.paciente.data_nascimento
    idade = 0 if not nascimento else hoje.year - nascimento.year - (
        (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
    )
    fotos = consulta.fotos.all()
    return _renderizar_pdf(
        request,
        "consultas/imprimir_consulta.html",
        {
            "consulta": consulta,
            "paciente": consulta.paciente,
            "idade": idade,
            "fotos": fotos,
        },
    )


def gerar_pdf_prescricao(request, prescricao):
    paciente = prescricao.paciente or (
        prescricao.consulta.paciente if prescricao.consulta_id else None
    )
    return _renderizar_pdf(
        request,
        "consultas/imprimir_prescricao_pdf.html",
        {
            "prescricao": prescricao,
            "paciente": paciente,
        },
    )
