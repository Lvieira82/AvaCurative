from django.shortcuts import render
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from pacientes.models import Paciente
from .models import Consulta
from .forms import ConsultaForm
from django.utils import timezone
from .models import AgendaConsulta
from .forms import ConsultaForm
from datetime import time
from django.http import JsonResponse
from django.core.mail import send_mail, EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from pacientes.models import Paciente
from .models import AgendaConsulta
from .models import Consulta
from datetime import datetime, timedelta
from .models import Consulta, AuditoriaConsulta
from .models import Consulta, AuditoriaConsulta, FotoConsulta, Prescricao, RetornoConsulta
from django.utils import timezone
from django.contrib import messages
from .forms import ConsultaForm, PrescricaoForm


HORARIOS_PADRAO = [
    "08:00", "09:00", "10:00", "11:00", "12:00",
    "14:00", "15:00", "16:00", "17:00", "18:00", "19:00", "20:00",
]

@login_required
def historico_consultas(request, id):

    paciente = get_object_or_404(
        Paciente,
        id=id
    )

    consultas = (
        Consulta.objects
        .filter(paciente=paciente)
        .order_by("-criada_em")
    )

    hoje = timezone.localtime().date()

    for consulta in consultas:

        data_consulta = timezone.localtime(
            consulta.criada_em
        ).date()

        consulta.pode_editar = data_consulta == hoje

    return render(
        request,
        "consultas/historico.html",
        {
            "paciente": paciente,
            "consultas": consultas,
        }
    )
    
@login_required
def agenda(request):

    pacientes = Paciente.objects.filter(ativo=True).order_by("nome")

    return render(
        request,
        "consultas/agenda.html",
        {
            "pacientes": pacientes
        }
    )


@login_required
def horarios_disponiveis(request):

    data = request.GET.get("data")

    ocupados = AgendaConsulta.objects.filter(
        data=data
    ).exclude(
        status="CANCELADA"
    ).values_list(
        "hora",
        flat=True
    )

    ocupados_formatados = [
        h.strftime("%H:%M")
        for h in ocupados
        if h
    ]

    horarios = []

    for h in HORARIOS_PADRAO:

        horarios.append({
            "hora": h,
            "livre": h not in ocupados_formatados
        })

    return JsonResponse(
        {
            "horarios": horarios
        }
    )


@login_required
def salvar_agendamento(request):

    if request.method == "POST":

        paciente_id = request.POST.get("paciente")
        data = request.POST.get("data")
        hora = request.POST.get("hora")
        observacao = request.POST.get("observacao")

        paciente = get_object_or_404(Paciente, id=paciente_id, ativo=True)

        agendamento = AgendaConsulta.objects.create(
            paciente=paciente,
            data=data,
            hora=hora,
            observacao=observacao,
            status="AGENDADA"
        )

        mensagem = f"""
Olá, {paciente.nome}!

Sua consulta foi agendada.

Data: {data}
Hora: {hora}

Ava Curative
Especialista em Feridas e Curativos
"""

        if paciente.email:

            send_mail(
                "Consulta Agendada - Ava Curative",
                mensagem,
                settings.DEFAULT_FROM_EMAIL,
                [paciente.email],
                fail_silently=True
            )

        return redirect("agenda")




@login_required
def bloquear_horario(request):

    if request.method == "POST":

        tipo = request.POST.get("tipo_bloqueio")
        data_inicio = request.POST.get("data_inicio")
        data_fim = request.POST.get("data_fim")
        hora_inicio = request.POST.get("hora_inicio")
        hora_fim = request.POST.get("hora_fim")
        observacao = request.POST.get("observacao")

        horarios_padrao = [
            "08:00", "09:00", "10:00", "11:00", "12:00",
            "14:00", "15:00", "16:00", "17:00", "18:00", "19:00", "20:00",
        ]

        datas = []

        if tipo == "DIA":

            datas = [data_inicio]

        elif tipo == "PERIODO":

            inicio = datetime.strptime(data_inicio, "%Y-%m-%d").date()
            fim = datetime.strptime(data_fim, "%Y-%m-%d").date()

            atual = inicio

            while atual <= fim:
                datas.append(atual.strftime("%Y-%m-%d"))
                atual += timedelta(days=1)

        elif tipo == "HORARIO":

            datas = [data_inicio]

            horarios_padrao = [
                h for h in horarios_padrao
                if hora_inicio <= h <= hora_fim
            ]

        for data in datas:

            for hora in horarios_padrao:

                AgendaConsulta.objects.get_or_create(
                    data=data,
                    hora=hora,
                    defaults={
                        "status": "BLOQUEADA",
                        "observacao": observacao
                    }
                )

        return redirect("agenda")

@login_required
def nova_consulta(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id, ativo=True)

    # A consulta é criada imediatamente como RASCUNHO.
    # Assim, quando o formulário abrir, ele já terá um ID real
    # para que o autosave possa atualizar o banco a cada 10 segundos.
    if request.method == "GET":
        consulta = Consulta.objects.create(
            paciente=paciente,
            status="RASCUNHO",
            descricao="",
        )

        return redirect("editar_consulta", id=consulta.id)

    # Mantém compatibilidade caso esta view receba POST diretamente.
    if request.method == "POST":
        form = ConsultaForm(request.POST, request.FILES)
        fotos = request.FILES.getlist("fotos")

        if len(fotos) > 6:
            messages.error(
                request,
                "É permitido anexar no máximo 6 fotos."
            )
            return render(
                request,
                "consultas/form_consultas.html",
                {"form": form, "paciente": paciente}
            )

        if form.is_valid():
            consulta = form.save(commit=False)
            consulta.paciente = paciente
            consulta.status = "RASCUNHO"
            consulta.descricao = consulta.anamnese or ""
            consulta.save()
            form.save_m2m()

            for foto in fotos:
                FotoConsulta.objects.create(
                    consulta=consulta,
                    imagem=foto
                )

            return redirect("editar_consulta", id=consulta.id)

    else:
        form = ConsultaForm()

    return render(
        request,
        "consultas/form_consultas.html",
        {
            "form": form,
            "paciente": paciente,
        }
    )


@login_required
def editar_consulta(request, id):
    consulta = get_object_or_404(Consulta, id=id)

    if not consulta.pode_editar():
        messages.error(
            request,
            "Esta consulta não pode mais ser editada."
        )
        return redirect("detalhe_consulta", id=consulta.id)

    if request.method == "POST":
        consulta_antiga = Consulta.objects.get(id=consulta.id)

        form = ConsultaForm(
            request.POST,
            request.FILES,
            instance=consulta
        )

        fotos_novas = request.FILES.getlist("fotos")
        total_atual = consulta.fotos.count()

        if total_atual + len(fotos_novas) > 6:
            messages.error(
                request,
                "A consulta pode ter no máximo 6 fotos."
            )
            return redirect("editar_consulta", id=consulta.id)

        if form.is_valid():
            consulta_atualizada = form.save(commit=False)
            consulta_atualizada.descricao = (
                consulta_atualizada.anamnese or ""
            )

            consulta_atualizada.status = "DEFINITIVA"
            consulta_atualizada.finalizada_em = timezone.now()
            consulta_atualizada.finalizada_por = request.user
            consulta_atualizada.save()
            form.save_m2m()

            for foto in fotos_novas:
                FotoConsulta.objects.create(
                    consulta=consulta_atualizada,
                    imagem=foto
                )

            AuditoriaConsulta.objects.create(
                consulta=consulta_atualizada,
                usuario=request.user,
                descricao_anterior=consulta_antiga.descricao,
                descricao_nova=consulta_atualizada.descricao,
                diabetes_anterior=consulta_antiga.diabetes,
                diabetes_novo=consulta_atualizada.diabetes,
                hipertensao_anterior=consulta_antiga.hipertensao,
                hipertensao_novo=consulta_atualizada.hipertensao,
                doenca_cronica_anterior=(
                    consulta_antiga.doenca_cronica
                ),
                doenca_cronica_novo=(
                    consulta_atualizada.doenca_cronica
                ),
            )

            messages.success(
                request,
                "Consulta salva definitivamente com sucesso."
            )

            return redirect(
                "detalhe_consulta",
                id=consulta_atualizada.id
            )

    else:
        form = ConsultaForm(instance=consulta)

    return render(
        request,
        "consultas/form_consultas.html",
        {
            "form": form,
            "consulta": consulta,
            "paciente": consulta.paciente,
            "editando": True,
            "pode_editar": consulta.pode_editar(),
        }
    )

@login_required
def agenda(request):

    hoje = timezone.localdate()

    data_selecionada = request.GET.get("data")

    if data_selecionada:
        data_base = data_selecionada
    else:
        data_base = hoje

    agendamentos_do_dia = AgendaConsulta.objects.filter(
        data=data_base
    ).exclude(
        status="CANCELADA"
    ).select_related("paciente").order_by("hora")

    return render(
        request,
        "consultas/agenda.html",
        {
            "agendamentos_do_dia": agendamentos_do_dia,
            "data_selecionada": data_base,
        }
    )


@login_required
def novo_agendamento(request):

    if request.method == "POST":

        form = AgendaConsultaForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("agenda")

    else:
        form = AgendaConsultaForm()

    return render(
        request,
        "consultas/form_agendamento.html",
        {
            "form": form
        }
    )


@login_required
def marcar_realizada(request, id):

    agendamento = get_object_or_404(
        AgendaConsulta,
        id=id
    )

    agendamento.status = "REALIZADA"
    agendamento.save()

    return redirect("agenda")


@login_required
def cancelar_agendamento(request, id):

    agendamento = get_object_or_404(
        AgendaConsulta,
        id=id
    )

    agendamento.status = "CANCELADA"
    agendamento.save()

    return redirect("agenda")

@login_required
def detalhe_consulta(request, id):
    consulta = get_object_or_404(
        Consulta.objects.prefetch_related(
            "fotos",
            "prescricoes_consulta",
            "lesoes",
        ),
        id=id
    )

    pode_editar = consulta.pode_editar()

    return render(
        request,
        "consultas/detalhe_consulta.html",
        {
            "consulta": consulta,
            "paciente": consulta.paciente,
            "pode_editar": pode_editar,
            "prescricoes": consulta.prescricoes_consulta.all(),
            "fotos": consulta.fotos.all(),
            "retorno": getattr(consulta, "retorno", None),
        }
    )


@login_required
def marcar_retorno(request, id):
    if request.method != "POST":
        return redirect("detalhe_consulta", id=id)

    consulta = get_object_or_404(Consulta, id=id)

    if not request.user.email:
        messages.error(
            request,
            "Cadastre um e-mail no seu usuário para receber os avisos de retorno."
        )
        return redirect("detalhe_consulta", id=id)

    sem_retorno = request.POST.get("sem_retorno") == "on"
    observacoes_email = request.POST.get("observacoes_email", "").strip()
    data_texto = request.POST.get("data_retorno", "").strip()

    if not sem_retorno:
        if not data_texto:
            messages.error(request, "Informe a data do retorno ou marque que não houve agendamento.")
            return redirect("detalhe_consulta", id=id)

        try:
            data_retorno = datetime.strptime(data_texto, "%Y-%m-%d").date()
        except ValueError:
            messages.error(request, "A data informada é inválida.")
            return redirect("detalhe_consulta", id=id)

        if data_retorno < timezone.localdate():
            messages.error(request, "A data do retorno não pode estar no passado.")
            return redirect("detalhe_consulta", id=id)
    else:
        data_retorno = None

    retorno, criado = RetornoConsulta.objects.get_or_create(
        consulta=consulta,
        defaults={
            "profissional": request.user,
            "data_retorno": data_retorno,
            "retorno_agendado": not sem_retorno,
            "observacoes_email": observacoes_email,
        }
    )

    mudou_agendamento = (
        retorno.retorno_agendado != (not sem_retorno)
        or retorno.data_retorno != data_retorno
    )

    retorno.profissional = request.user
    retorno.data_retorno = data_retorno
    retorno.retorno_agendado = not sem_retorno
    retorno.observacoes_email = observacoes_email

    # Só reinicia os lembretes da data quando o retorno for alterado.
    # O aviso de 48h é vinculado ao registro da consulta e não se repete.
    if mudou_agendamento:
        retorno.email_vespera_enviado_em = None
        retorno.email_dia_enviado_em = None

    retorno.save()

    if sem_retorno:
        messages.success(
            request,
            "Registro salvo: não foi agendado retorno. Nenhum lembrete de retorno será programado."
        )
    else:
        messages.success(
            request,
            f"Retorno marcado para {data_retorno.strftime('%d/%m/%Y')}. Os avisos serão enviados às 20h da véspera e às 08h do dia."
        )

    return redirect("detalhe_consulta", id=id)

@login_required
def imprimir_consulta(request, id):

    consulta = get_object_or_404(
        Consulta,
        id=id
    )

    fotos_ids = request.GET.getlist("fotos")

    if fotos_ids:
        fotos = consulta.fotos.filter(
            id__in=fotos_ids
        )[:6]
    else:
        fotos = consulta.fotos.none()

    hoje = timezone.localdate()
    nascimento = consulta.paciente.data_nascimento
    idade = hoje.year - nascimento.year - (
        (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
    )

    return render(
        request,
        "consultas/imprimir_consulta.html",
        {
            "consulta": consulta,
            "paciente": consulta.paciente,
            "idade": idade,
            "fotos": fotos,
        }
    )

@login_required
def enviar_consulta_email(request, id):
    if request.method != "POST":
        return redirect("detalhe_consulta", id=id)

    consulta = get_object_or_404(
        Consulta.objects.select_related("paciente"),
        id=id,
    )
    paciente = consulta.paciente
    destinatario = (request.POST.get("email_destino") or "").strip()
    fotos_ids = request.POST.getlist("fotos")

    if not destinatario:
        messages.error(request, "Informe o e-mail de destino.")
        return redirect("detalhe_consulta", id=id)

    fotos = (
        consulta.fotos.filter(id__in=fotos_ids)[:6]
        if fotos_ids else consulta.fotos.none()
    )

    nascimento = paciente.data_nascimento
    hoje = timezone.localdate()
    idade = None
    if nascimento:
        idade = hoje.year - nascimento.year - (
            (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
        )

    contexto = {
        "consulta": consulta,
        "paciente": paciente,
        "idade": idade if idade is not None else "Não informada",
        "fotos": fotos,
    }

    try:
        from urllib.parse import urlparse
        import mimetypes
        from django.core.files.storage import default_storage
        from django.contrib.staticfiles import finders
        from weasyprint import HTML

        # Resolve imagens localmente. Não faz chamadas HTTP ao próprio site,
        # evitando espera por sessão, redirecionamentos ou timeout do Gunicorn.
        png_transparente = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
            b"\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
            b"\x00\x00\x00\x0bIDAT\x08\xd7c\xf8\x0f"
            b"\x04\x00\x09\xfb\x03\xfd\xa7\x89\x81\x81"
            b"\x00\x00\x00\x00IEND\xaeB\x60\x82"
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

            # Bloqueia URLs externas ou arquivos inexistentes para que uma
            # imagem indisponível nunca paralise a geração do documento.
            return {"string": png_transparente, "mime_type": "image/png"}

        html = render_to_string(
            "consultas/imprimir_consulta.html",
            contexto,
            request=request,
        )
        pdf = HTML(
            string=html,
            base_url=request.build_absolute_uri("/"),
            url_fetcher=buscar_recurso_pdf,
        ).write_pdf()

        mensagem = EmailMessage(
            subject=f"Evolução de enfermagem - {paciente.nome}",
            body=(
                f"Olá!\n\nSegue em anexo a evolução de enfermagem "
                f"referente ao atendimento de {paciente.nome}.\n\n"
                "Ava Curativos"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[destinatario],
        )
        mensagem.attach(f"evolucao_{consulta.id}.pdf", pdf, "application/pdf")
        mensagem.send(fail_silently=False)

    except Exception as erro:
        # Registra detalhes no log do Render sem expor dados internos ao usuário.
        import logging
        logging.getLogger(__name__).exception(
            "Falha ao gerar ou enviar PDF da consulta %s", consulta.id
        )
        messages.error(
            request,
            "Não foi possível enviar o PDF. Verifique o endereço e tente novamente. "
            f"({type(erro).__name__})"
        )
        return redirect("detalhe_consulta", id=id)

    messages.success(request, f"PDF da consulta enviado para {destinatario}.")
    return redirect("detalhe_consulta", id=id)


@login_required
def prescrever_consulta(request, id):
    consulta = get_object_or_404(
        Consulta.objects.select_related("paciente"),
        id=id,
    )
    paciente = consulta.paciente

    prescricao = (
        Prescricao.objects
        .filter(consulta=consulta)
        .order_by("-criada_em", "-id")
        .first()
    )

    if request.method == "POST":
        # O campo "texto" enviado pelo formulário é a fonte oficial.
        # Não depende do conteúdo do editor visual existir no servidor.
        form = PrescricaoForm(request.POST, instance=prescricao)
        if form.is_valid():
            prescricao = form.save(commit=False)
            prescricao.paciente = paciente
            prescricao.consulta = consulta
            prescricao.save()
            messages.success(request, "Prescrição salva com sucesso.")
            # Após salvar, retorna à prescrição já persistida para disponibilizar
            # imediatamente as ações de imprimir e enviar por e-mail.
            return redirect("ver_prescricao", id=consulta.id)
    else:
        form = PrescricaoForm(instance=prescricao)

    return render(
        request,
        "consultas/prescricao.html",
        {
            "form": form,
            "consulta": consulta,
            "paciente": paciente,
            "prescricao": prescricao,
        },
    )


@login_required
def prescrever_paciente(request, id):

    paciente = get_object_or_404(
        Paciente,
        id=id,
        ativo=True
    )

    consulta = (
        Consulta.objects
        .filter(paciente=paciente)
        .order_by("-criada_em")
        .first()
    )

    if not consulta:

        messages.warning(
            request,
            "Cadastre uma consulta antes de emitir uma prescrição."
        )

        return redirect(
            "arquivo_paciente",
            id=paciente.id
        )

    return redirect(
        "prescrever_consulta",
        id=consulta.id
    )
    
@login_required
def horarios_disponiveis(request):

    data = request.GET.get("data")

    if not data:
        return JsonResponse({
            "horarios": []
        })

    agendamentos = AgendaConsulta.objects.filter(
        data=data
    ).exclude(
        status="CANCELADA"
    ).select_related("paciente")

    mapa_agendamentos = {}

    for agendamento in agendamentos:

        if agendamento.hora:
            hora_formatada = agendamento.hora.strftime("%H:%M")
            mapa_agendamentos[hora_formatada] = agendamento

    horarios = []

    for hora in HORARIOS_PADRAO:

        agendamento = mapa_agendamentos.get(hora)

        if agendamento:

            if agendamento.status == "BLOQUEADA":
                horarios.append({
                    "id": agendamento.id,
                    "hora": hora,
                    "status": "BLOQUEADO",
                    "paciente": "",
                    "disponivel": False,
                    "tipo": "bloqueio"
                })

            else:
                horarios.append({
                    "id": agendamento.id,
                    "hora": hora,
                    "status": "AGENDADO",
                    "paciente": agendamento.paciente.nome if agendamento.paciente else "",
                    "disponivel": False,
                    "tipo": "consulta"
                })

        else:
            horarios.append({
                "id": None,
                "hora": hora,
                "status": "LIVRE",
                "paciente": "",
                "disponivel": True,
                "tipo": "livre"
            })

    return JsonResponse({
        "horarios": horarios
    })
@login_required
def desbloquear_horario(request):

    data = request.GET.get("data")
    hora = request.GET.get("hora")

    if data and hora:
        AgendaConsulta.objects.filter(
            data=data,
            hora=hora,
            status="BLOQUEADA"
        ).delete()

    return redirect("agenda")
@login_required
def desbloquear_dia(request):

    if request.method == "POST":

        data = request.POST.get("data")

        AgendaConsulta.objects.filter(
            data=data,
            status="BLOQUEADA"
        ).delete()

    return redirect("agenda")

@login_required
def desmarcar_consulta_agendada(request, id):

    agendamento = get_object_or_404(
        AgendaConsulta,
        id=id
    )

    agendamento.status = "CANCELADA"
    agendamento.save()

    messages.success(
        request,
        "Consulta desmarcada com sucesso."
    )

    return redirect("agenda")
@login_required
def consultar_agendamentos_paciente(request):

    paciente_id = request.GET.get("paciente_id")

    if not paciente_id:
        return JsonResponse({
            "resultados": []
        })

    agendamentos = AgendaConsulta.objects.filter(
        paciente_id=paciente_id
    ).exclude(
        status="CANCELADA"
    ).select_related(
        "paciente"
    ).order_by(
        "data",
        "hora"
    )

    resultados = []

    for item in agendamentos:
        resultados.append({
            "id": item.id,
            "paciente": item.paciente.nome if item.paciente else "",
            "data": item.data.strftime("%d/%m/%Y"),
            "hora": item.hora.strftime("%H:%M") if item.hora else "",
            "status": item.status,
        })

    return JsonResponse({
        "resultados": resultados
    })

def _dados_consulta_do_post(request):
    """
    Extrai somente os campos da Consulta que podem ser
    salvos pelo autosave/finalização.
    """
    campos = [
        "diagnostico_clinico",
        "anamnese",
        "conduta",
        "doenca_cronica",
    ]

    dados = {}

    for campo in campos:
        if campo in request.POST:
            if campo == "doenca_cronica":
                dados[campo] = request.POST.get(campo) in ("on", "true", "1")
            else:
                dados[campo] = request.POST.get(campo, "")

    return dados


def _aplicar_dados_consulta(consulta, dados):
    for campo, valor in dados.items():
        if campo != "lesoes":
            setattr(consulta, campo, valor)

    # O sistema atual usa descricao como espelho da anamnese.
    consulta.descricao = consulta.anamnese or ""


@login_required
def autosave_consulta(request, id):
    """
    Salva silenciosamente o rascunho.
    NÃO cria AuditoriaConsulta.
    NÃO finaliza a consulta.
    """
    if request.method != "POST":
        return JsonResponse(
            {"ok": False, "erro": "Método não permitido."},
            status=405
        )

    consulta = get_object_or_404(Consulta, id=id)

    if consulta.status == "DEFINITIVA":
        return JsonResponse(
            {
                "ok": False,
                "bloqueada": True,
                "erro": "Esta consulta já foi finalizada."
            },
            status=403
        )

    dados = _dados_consulta_do_post(request)
    _aplicar_dados_consulta(consulta, dados)
    consulta.save()

    return JsonResponse({
        "ok": True,
        "status": "RASCUNHO",
        "salvo_em": timezone.localtime(
            consulta.atualizada_em
        ).strftime("%H:%M:%S"),
    })

@login_required
def suspender_lembretes_consulta(request, id):
    retorno = get_object_or_404(
        RetornoConsulta.objects.select_related("consulta__paciente"),
        consulta_id=id,
        profissional=request.user,
    )
    if request.method == "POST":
        retorno.lembretes_suspensos = True
        retorno.save(update_fields=["lembretes_suspensos"])
        messages.success(
            request,
            "Os lembretes desta consulta foram suspensos. "
            "Outras consultas do mesmo paciente continuarão recebendo avisos."
        )
        return redirect("detalhe_consulta", id=id)
    return render(
        request,
        "consultas/confirmar_suspensao.html",
        {"retorno": retorno, "consulta": retorno.consulta,
         "paciente": retorno.consulta.paciente},
    )



@login_required
def reativar_avisos_paciente(request, id):
    from .models import SuspensaoAvisoPaciente
    paciente = get_object_or_404(Paciente, id=id)
    if request.method == "POST":
        SuspensaoAvisoPaciente.objects.filter(
            profissional=request.user, paciente=paciente
        ).update(ativo=False)
        messages.success(request, f"Os avisos de {paciente.nome} foram reativados.")
    return redirect("arquivo_paciente", id=paciente.id)
