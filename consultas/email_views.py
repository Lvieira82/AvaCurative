from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.safestring import mark_safe
from bleach import clean

from .models import Consulta, Prescricao
from .forms import PrescricaoForm
from .email_pdf import gerar_pdf_impressao


@login_required
def confirmar_envio_pdf(request, tipo, id):
    fotos_ids = []
    if tipo == "consulta":
        objeto = get_object_or_404(Consulta.objects.select_related("paciente"), id=id)
        paciente = objeto.paciente
        fotos_ids = request.GET.getlist("fotos") or request.POST.getlist("fotos")
        fotos = objeto.fotos.filter(id__in=fotos_ids)[:6] if fotos_ids else objeto.fotos.none()
    elif tipo == "prescricao":
        objeto = get_object_or_404(Prescricao.objects.select_related("paciente", "consulta__paciente"), id=id)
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
        return redirect("ver_prescricao", id=objeto.consulta_id) if objeto.consulta_id else redirect("home")

    if request.method == "POST":
        if request.POST.get("confirmar") != "sim":
            messages.info(request, "Envio cancelado.")
        else:
            try:
                if tipo == "consulta":
                    nascimento = paciente.data_nascimento
                    hoje = timezone.localdate()
                    idade = hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))
                    html = render_to_string("consultas/imprimir_consulta.html", {
                        "consulta": objeto, "paciente": paciente, "idade": idade, "fotos": fotos,
                    }, request=request)
                    nome_arquivo = f"evolucao_consulta_{objeto.id}.pdf"
                    assunto = "Evolução de enfermagem - Ava Curativos"
                    mensagem = f"Olá, {paciente.nome}.\n\nSegue em anexo o PDF da sua evolução de enfermagem.\n\nAva Curativos"
                else:
                    texto_seguro = clean(objeto.texto or "", tags=["b", "strong", "i", "em", "br", "div", "p"], attributes={"div": ["style"], "p": ["style"]}, css_sanitizer=None)
                    html = render_to_string("consultas/prescricao.html", {
                        "consulta": objeto.consulta,
                        "paciente": paciente,
                        "prescricao": objeto,
                        "form": PrescricaoForm(instance=objeto),
                        "pdf_prescricao_html": mark_safe(texto_seguro),
                    }, request=request)
                    nome_arquivo = f"prescricao_{objeto.id}.pdf"
                    assunto = "Prescrição - Ava Curativos"
                    mensagem = f"Olá, {paciente.nome}.\n\nSegue em anexo sua prescrição.\n\nAva Curativos"

                pdf = gerar_pdf_impressao(html, request.build_absolute_uri("/"))
                email = EmailMessage(subject=assunto, body=mensagem, from_email=None, to=[paciente.email])
                email.attach(nome_arquivo, pdf, "application/pdf")
                email.send(fail_silently=False)
                messages.success(request, f"PDF enviado com sucesso para {paciente.email}.")
            except Exception:
                messages.error(request, "Não foi possível gerar ou enviar o PDF. Verifique os logs do servidor.")

        if tipo == "consulta":
            return redirect("detalhe_consulta", id=id)
        return redirect("ver_prescricao", id=objeto.consulta_id) if objeto.consulta_id else redirect("home")

    return render(request, "consultas/confirmar_envio_pdf.html", {
        "tipo": tipo, "paciente": paciente, "email_destino": paciente.email,
        "documento_id": id, "consulta_id": objeto.consulta_id if tipo == "prescricao" else objeto.id,
        "fotos_ids": fotos_ids,
    })
