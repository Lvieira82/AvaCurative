from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.http import HttpResponse

from .forms import PrescricaoForm
from .models import Consulta, Prescricao
from .documentos_pdf import gerar_pdf_prescricao


@login_required
def ver_prescricao(request, id):
    """
    Abre a prescrição já gravada da consulta.

    A prescrição mais recente é carregada como instance do ModelForm,
    garantindo que o texto existente no banco apareça novamente na tela.
    Se o usuário salvar alterações, a mesma prescrição é atualizada,
    em vez de criar outra prescrição vazia/duplicada.
    """

    consulta = get_object_or_404(
        Consulta,
        id=id
    )

    paciente = consulta.paciente

    prescricao = (
        Prescricao.objects
        .filter(consulta=consulta)
        .order_by("-criada_em", "-id")
        .first()
    )

    if not prescricao:
        return redirect(
            "prescrever_consulta",
            id=consulta.id
        )

    if request.method == "POST":
        form = PrescricaoForm(
            request.POST,
            instance=prescricao
        )

        if form.is_valid():
            prescricao_atualizada = form.save()
            try:
                pdf = gerar_pdf_prescricao(request, prescricao_atualizada)
                prescricao_atualizada.pdf_arquivo = pdf
                prescricao_atualizada.pdf_nome = f"prescricao_{prescricao_atualizada.id}.pdf"
                prescricao_atualizada.save(update_fields=["pdf_arquivo", "pdf_nome"])
                messages.success(request, "Prescrição salva e PDF definitivo atualizado.")
            except Exception:
                prescricao_atualizada.pdf_arquivo = None
                prescricao_atualizada.pdf_nome = ""
                prescricao_atualizada.save(update_fields=["pdf_arquivo", "pdf_nome"])
                messages.error(request, "Prescrição salva, mas o PDF não pôde ser gerado. Imprimir e enviar estão indisponíveis.")

            return redirect(
                "ver_prescricao",
                id=consulta.id
            )

    else:
        form = PrescricaoForm(
            instance=prescricao
        )

    return render(
        request,
        "consultas/prescricao.html",
        {
            "form": form,
            "consulta": consulta,
            "paciente": paciente,
            "prescricao": prescricao,
        }
    )

@login_required
def imprimir_prescricao(request, id):
    prescricao = get_object_or_404(Prescricao, id=id)
    if not prescricao.pdf_arquivo:
        messages.error(request, "O PDF desta prescrição ainda não foi gerado. Salve a prescrição novamente.")
        if prescricao.consulta_id:
            return redirect("ver_prescricao", id=prescricao.consulta_id)
        return redirect("home")
    response = HttpResponse(bytes(prescricao.pdf_arquivo), content_type="application/pdf")
    response["Content-Disposition"] = 'inline; filename="%s"' % (prescricao.pdf_nome or "prescricao_%s.pdf" % id)
    return response
