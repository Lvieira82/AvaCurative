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
        from urllib.parse import urlparse
        import mimetypes
        from django.core.files.storage import default_storage
        from django.contrib.staticfiles import finders
        from weasyprint import HTML

        png_transparente = (
            b"\\x89PNG\\r\\n\\x1a\\n\\x00\\x00\\x00\\rIHDR"
            b"\\x00\\x00\\x00\\x01\\x00\\x00\\x00\\x01"
            b"\\x08\\x06\\x00\\x00\\x00\\x1f\\x15\\xc4\\x89"
            b"\\x00\\x00\\x00\\x0bIDAT\\x08\\xd7c\\xf8\\x0f"
            b"\\x04\\x00\\x09\\xfb\\x03\\xfd\\xa7\\x89\\x81\\x81"
            b"\\x00\\x00\\x00\\x00IEND\\xaeB\\x60\\x82"
        )

        def buscar_recurso_pdf(url):
            caminho = urlparse(url).path

            if caminho.startswith(settings.STATIC_URL):
                relativo = caminho[len(settings.STATIC_URL):].lstrip("/")
                arquivo = finders.find(relativo)
                if arquivo:
                    tipo = mimetypes.guess_type(arquivo)[0] or "application/octet-stream"
                    return {"file_obj": open(arquivo, "rb"), "mime_type": tipo}

            if caminho.startswith(settings.MEDIA_URL):
                relativo = caminho[len(settings.MEDIA_URL):].lstrip("/")
                try:
                    arquivo = default_storage.open(relativo, "rb")
                    tipo = mimetypes.guess_type(relativo)[0] or "application/octet-stream"
                    return {"file_obj": arquivo, "mime_type": tipo}
                except (FileNotFoundError, OSError):
                    pass

            return {"string": png_transparente, "mime_type": "image/png"}

        html = render_to_string(
            "consultas/imprimir_prescricao_email.html",
            {
                "prescricao": prescricao,
                "paciente": paciente,
                "data_emissao": timezone.localdate(),
            },
            request=request,
        )
        pdf = HTML(
            string=html,
            base_url=request.build_absolute_uri("/"),
            url_fetcher=buscar_recurso_pdf,
        ).write_pdf()

        mensagem = EmailMessage(
            subject=f"Prescrição - {paciente.nome}",
            body=(
                f"Olá!\\n\\nSegue em anexo a prescrição emitida para "
                f"{paciente.nome}.\\n\\nAva Curativos"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[destinatario],
        )
        mensagem.attach(f"prescricao_{prescricao.id}.pdf", pdf, "application/pdf")
        mensagem.send(fail_silently=False)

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
