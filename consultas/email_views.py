from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .models import Consulta, Prescricao
from .email_pdf import gerar_pdf_consulta, gerar_pdf_prescricao


@login_required
def confirmar_envio_pdf(request, tipo, id):
    fotos_ids = []

    if tipo == "consulta":
        consulta = get_object_or_404(Consulta.objects.select_related("paciente"), id=id)
        paciente = consulta.paciente
        fotos_ids = request.GET.getlist("fotos") or request.POST.getlist("fotos")
        fotos = consulta.fotos.filter(id__in=fotos_ids)[:6] if fotos_ids else consulta.fotos.none()
        objeto = consulta
    elif tipo == "prescricao":
        objeto = get_object_or_404(
            Prescricao.objects.select_related("paciente", "consulta__paciente"),
            id=id,
        )
        paciente = objeto.paciente or (objeto.consulta.paciente if objeto.consulta else None)
        fotos = []
    else:
        messages.error(request, "Tipo de documento inválido.")
        return redirect("home")

    if not paciente:
        messages.error(request, "Não foi possível identificar o paciente deste documento.")
        return redirect("home")

    if not paciente.email:
        messages.error(request, "Este paciente não possui e-mail cadastrado. Atualize o cadastro antes de enviar.")
        if tipo == "consulta":
            return redirect("detalhe_consulta", id=id)
        if objeto.consulta_id:
            return redirect("ver_prescricao", id=objeto.consulta_id)
        return redirect("home")

    if request.method == "POST":
        if request.POST.get("confirmar") != "sim":
            messages.info(request, "Envio cancelado.")
        else:
            try:
                if tipo == "consulta":
                    conteudo = gerar_pdf_consulta(objeto, fotos, request)
                    nome_arquivo = f"evolucao_consulta_{objeto.id}.pdf"
                    assunto = "Evolução de enfermagem - Ava Curativos"
                    mensagem = f"Olá, {paciente.nome}.\n\nSegue em anexo o PDF da sua evolução de enfermagem.\n\nAva Curativos"
                else:
                    conteudo = gerar_pdf_prescricao(objeto, request)
                    nome_arquivo = f"prescricao_{objeto.id}.pdf"
                    assunto = "Prescrição - Ava Curativos"
                    mensagem = f"Olá, {paciente.nome}.\n\nSegue em anexo sua prescrição.\n\nAva Curativos"

                email = EmailMessage(
                    subject=assunto,
                    body=mensagem,
                    from_email=None,
                    to=[paciente.email],
                )
                email.attach(nome_arquivo, conteudo, "application/pdf")
                email.send(fail_silently=False)
                messages.success(request, f"PDF enviado com sucesso para {paciente.email}.")
            except Exception:
                messages.error(request, "Não foi possível enviar o e-mail. Verifique a configuração SMTP e tente novamente.")

        if tipo == "consulta":
            return redirect("detalhe_consulta", id=id)
        if objeto.consulta_id:
            return redirect("ver_prescricao", id=objeto.consulta_id)
        return redirect("home")

    return render(request, "consultas/confirmar_envio_pdf.html", {
        "tipo": tipo,
        "paciente": paciente,
        "email_destino": paciente.email,
        "documento_id": id,
        "consulta_id": objeto.consulta_id if tipo == "prescricao" else objeto.id,
        "fotos_ids": fotos_ids,
    })



@login_required
def baixar_pdf(request, tipo, id):
    """Baixa o mesmo PDF produzido para o anexo enviado por e-mail."""
    if tipo == "consulta":
        objeto = get_object_or_404(
            Consulta.objects.select_related("paciente"),
            id=id,
        )
        paciente = objeto.paciente
        fotos_ids = request.GET.getlist("fotos")
        fotos = (
            objeto.fotos.filter(id__in=fotos_ids)[:6]
            if fotos_ids else objeto.fotos.none()
        )
        conteudo = gerar_pdf_consulta(objeto, fotos, request)
        nome_arquivo = f"evolucao_consulta_{objeto.id}.pdf"

    elif tipo == "prescricao":
        objeto = get_object_or_404(
            Prescricao.objects.select_related("paciente", "consulta__paciente"),
            id=id,
        )
        paciente = objeto.paciente or (
            objeto.consulta.paciente if objeto.consulta_id else None
        )
        if not paciente:
            messages.error(request, "Não foi possível identificar o paciente desta prescrição.")
            return redirect("home")
        conteudo = gerar_pdf_prescricao(objeto, request)
        nome_arquivo = f"prescricao_{objeto.id}.pdf"

    else:
        messages.error(request, "Tipo de documento inválido.")
        return redirect("home")

    if not paciente:
        messages.error(request, "Não foi possível identificar o paciente deste documento.")
        return redirect("home")

    resposta = HttpResponse(conteudo, content_type="application/pdf")
    resposta["Content-Disposition"] = f'attachment; filename="{nome_arquivo}"'
    return resposta

 
@login_required
def visualizar_pdf(request, tipo, id):
    """Abre no navegador o mesmo PDF binário usado no envio por e-mail."""
    if tipo != "consulta":
        messages.error(request, "Tipo de documento inválido para visualização.")
        return redirect("home")

    objeto = get_object_or_404(
        Consulta.objects.select_related("paciente"),
        id=id,
    )
    fotos_ids = request.GET.getlist("fotos")
    fotos = (
        objeto.fotos.filter(id__in=fotos_ids)[:6]
        if fotos_ids else objeto.fotos.none()
    )

    try:
        conteudo = gerar_pdf_consulta(objeto, fotos, request)
    except Exception:
        messages.error(request, "Não foi possível gerar o PDF para impressão.")
        return redirect("detalhe_consulta", id=id)

    resposta = HttpResponse(conteudo, content_type="application/pdf")
    resposta["Content-Disposition"] = f'inline; filename="evolucao_consulta_{objeto.id}.pdf"'
    resposta["Content-Length"] = str(len(conteudo))
    return resposta
