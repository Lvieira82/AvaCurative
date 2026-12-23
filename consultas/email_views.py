from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.http import HttpResponse
from django.urls import reverse
import uuid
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


def _chave_pdf_pronto(token):
    return f"pdf_email_pronto_{token}"


@login_required
def preparar_pdf_email_consulta(request, id):
    """Gera e persiste uma única cópia do PDF antes de liberar o envio."""
    if request.method != "POST":
        return redirect("imprimir_consulta", id=id)

    consulta = get_object_or_404(
        Consulta.objects.select_related("paciente"),
        id=id,
    )
    paciente = consulta.paciente
    if not paciente or not paciente.email:
        messages.error(request, "O paciente não possui e-mail cadastrado.")
        return redirect("detalhe_consulta", id=id)

    fotos_ids = request.POST.getlist("fotos")
    fotos = consulta.fotos.filter(id__in=fotos_ids)[:6] if fotos_ids else consulta.fotos.none()

    try:
        # Este é o único ponto em que o PDF é renderizado neste fluxo.
        conteudo = gerar_pdf_consulta(consulta, fotos, request)
        token = uuid.uuid4().hex
        nome = f"documentos_email/{request.user.pk}/evolucao_{consulta.pk}_{token}.pdf"
        caminho = default_storage.save(nome, ContentFile(conteudo))
        request.session[_chave_pdf_pronto(token)] = {
            "path": caminho,
            "consulta_id": consulta.pk,
            "user_id": request.user.pk,
            "email": paciente.email,
            "filename": f"evolucao_consulta_{consulta.pk}.pdf",
            "size": len(conteudo),
        }
        request.session.modified = True
    except Exception:
        messages.error(request, "Não foi possível gerar e salvar o PDF. O e-mail não foi enviado.")
        return redirect("imprimir_consulta", id=id)

    return redirect("revisar_pdf_email_consulta", id=id, token=token)


@login_required
def revisar_pdf_email_consulta(request, id, token):
    """Segunda tela: apresenta o PDF já salvo e só então libera o envio."""
    dados = request.session.get(_chave_pdf_pronto(token))
    if not dados or dados.get("consulta_id") != id or dados.get("user_id") != request.user.pk:
        messages.error(request, "O PDF preparado não está mais disponível. Gere o documento novamente.")
        return redirect("imprimir_consulta", id=id)

    return render(request, "consultas/revisar_pdf_email.html", {
        "consulta_id": id,
        "token": token,
        "email_destino": dados["email"],
        "nome_arquivo": dados["filename"],
        "tamanho_kb": round(dados["size"] / 1024, 1),
        "url_pdf": reverse("arquivo_pdf_email_pronto", args=[id, token]),
    })


@login_required
def arquivo_pdf_email_pronto(request, id, token):
    """Serve os mesmos bytes persistidos que serão anexados ao e-mail."""
    dados = request.session.get(_chave_pdf_pronto(token))
    if not dados or dados.get("consulta_id") != id or dados.get("user_id") != request.user.pk:
        return HttpResponse("PDF não encontrado ou sessão expirada.", status=404)

    try:
        with default_storage.open(dados["path"], "rb") as arquivo:
            conteudo = arquivo.read()
    except Exception:
        return HttpResponse("O PDF salvo não está mais disponível.", status=404)

    resposta = HttpResponse(conteudo, content_type="application/pdf")
    resposta["Content-Disposition"] = f'inline; filename="{dados["filename"]}"'
    resposta["Content-Length"] = str(len(conteudo))
    return resposta


@login_required
def liberar_envio_pdf_email(request, id, token):
    """Só libera a etapa de envio após confirmação explícita de impressão/salvamento."""
    if request.method != "POST" or request.POST.get("confirmo_salvamento") != "sim":
        messages.error(request, "Confirme que conferiu e salvou o PDF antes de continuar.")
        return redirect("revisar_pdf_email_consulta", id=id, token=token)

    chave = _chave_pdf_pronto(token)
    dados = request.session.get(chave)
    if not dados or dados.get("consulta_id") != id or dados.get("user_id") != request.user.pk:
        messages.error(request, "O PDF preparado não está mais disponível. Gere novamente.")
        return redirect("imprimir_consulta", id=id)

    dados["pronto_para_envio"] = True
    request.session[chave] = dados
    request.session.modified = True
    return redirect("confirmar_envio_pdf_pronto", id=id, token=token)


@login_required
def confirmar_envio_pdf_pronto(request, id, token):
    """Segunda tela, exibida somente após a confirmação da etapa anterior."""
    dados = request.session.get(_chave_pdf_pronto(token))
    if not dados or dados.get("consulta_id") != id or dados.get("user_id") != request.user.pk or not dados.get("pronto_para_envio"):
        messages.error(request, "Finalize primeiro a conferência e o salvamento do PDF.")
        return redirect("imprimir_consulta", id=id)

    return render(request, "consultas/confirmar_envio_pdf_pronto.html", {
        "consulta_id": id,
        "token": token,
        "email_destino": dados["email"],
        "nome_arquivo": dados["filename"],
        "tamanho_kb": round(dados["size"] / 1024, 1),
    })


@login_required
def enviar_pdf_email_pronto(request, id, token):
    """Anexa ao e-mail o arquivo salvo anteriormente, sem renderizá-lo de novo."""
    if request.method != "POST":
        return redirect("revisar_pdf_email_consulta", id=id, token=token)

    chave = _chave_pdf_pronto(token)
    dados = request.session.get(chave)
    if not dados or dados.get("consulta_id") != id or dados.get("user_id") != request.user.pk or not dados.get("pronto_para_envio"):
        messages.error(request, "O PDF preparado ainda não foi confirmado para envio. Gere e confira o documento novamente.")
        return redirect("imprimir_consulta", id=id)

    try:
        with default_storage.open(dados["path"], "rb") as arquivo:
            conteudo = arquivo.read()

        consulta = get_object_or_404(Consulta.objects.select_related("paciente"), id=id)
        paciente = consulta.paciente
        if not paciente or paciente.email != dados["email"]:
            raise ValueError("O e-mail do paciente foi alterado após a preparação do PDF.")

        email = EmailMessage(
            subject="Evolução de enfermagem - Ava Curativos",
            body=f"Olá, {paciente.nome}.\\n\\nSegue em anexo o PDF da sua evolução de enfermagem.\\n\\nAva Curativos",
            from_email=None,
            to=[dados["email"]],
        )
        email.attach(dados["filename"], conteudo, "application/pdf")
        email.send(fail_silently=False)

        default_storage.delete(dados["path"])
        request.session.pop(chave, None)
        request.session.modified = True
        messages.success(request, f"PDF salvo e enviado com sucesso para {dados['email']}.")
        return redirect("detalhe_consulta", id=id)
    except Exception:
        messages.error(request, "Não foi possível enviar o PDF salvo. O arquivo preparado foi mantido para nova tentativa.")
        return redirect("revisar_pdf_email_consulta", id=id, token=token)
