from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.utils import timezone

from .forms import PrescricaoForm
from .models import Consulta, Prescricao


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
            form.save()
            messages.success(request, "Prescrição atualizada com sucesso.")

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
def enviar_prescricao_email(request, id):
    if request.method != "POST":
        return redirect("ver_prescricao", id=id)

    prescricao = get_object_or_404(
        Prescricao.objects.select_related("paciente", "consulta"),
        id=id,
    )
    paciente = prescricao.paciente
    destinatario = (request.POST.get("email_destino") or "").strip()

    if not paciente:
        messages.error(request, "Esta prescrição não possui paciente vinculado.")
        return redirect("ver_prescricao", id=prescricao.consulta_id)

    if not destinatario:
        messages.error(request, "Informe o e-mail do destinatário.")
        return redirect("ver_prescricao", id=prescricao.consulta_id)

    try:
        import base64
        import mimetypes
        import logging
        from time import perf_counter
        from django.contrib.staticfiles import finders
        from django.templatetags.static import static
        from weasyprint import HTML

        logger = logging.getLogger(__name__)
        inicio_pdf = perf_counter()

        html = render_to_string(
            "consultas/imprimir_prescricao_email.html",
            {
                "prescricao": prescricao,
                "paciente": paciente,
                "data_emissao": timezone.localdate(),
            },
            request=request,
        )

        # Incorpora os três recursos estáticos no HTML antes da renderização.
        # Assim, o WeasyPrint não precisa fazer buscas adicionais no storage.
        for caminho in (
            "img/logo_ava.png",
            "img/assinatura.png",
            "img/folha_base.png",
        ):
            url = static(caminho)
            arquivo = finders.find(caminho)
            if arquivo:
                with open(arquivo, "rb") as imagem:
                    conteudo = base64.b64encode(imagem.read()).decode("ascii")
                mime = mimetypes.guess_type(caminho)[0] or "application/octet-stream"
                data_uri = f"data:{mime};base64,{conteudo}"
                html = html.replace(url, data_uri)

        pdf = HTML(string=html).write_pdf()
        tempo_pdf = perf_counter() - inicio_pdf

        mensagem = EmailMessage(
            subject=f"Prescrição - {paciente.nome}",
            body=(
                f"Olá!\n\nSegue em anexo a prescrição emitida para "
                f"{paciente.nome}.\n\nAva Curativos"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[destinatario],
        )
        mensagem.attach(f"prescricao_{prescricao.id}.pdf", pdf, "application/pdf")

        inicio_email = perf_counter()
        mensagem.send(fail_silently=False)
        tempo_email = perf_counter() - inicio_email

        logger.info(
            "Prescrição %s enviada. PDF: %.2fs | SMTP: %.2fs | tamanho: %s bytes",
            prescricao.id,
            tempo_pdf,
            tempo_email,
            len(pdf),
        )

    except Exception as erro:
        import logging
        logging.getLogger(__name__).exception(
            "Falha ao gerar ou enviar PDF da prescrição %s", prescricao.id
        )
        messages.error(
            request,
            "Não foi possível enviar a prescrição. Verifique o endereço e tente novamente. "
            f"({type(erro).__name__})"
        )
        return redirect("ver_prescricao", id=prescricao.consulta_id)

    messages.success(request, f"Prescrição enviada para {destinatario}.")
    return redirect("ver_prescricao", id=prescricao.consulta_id)
