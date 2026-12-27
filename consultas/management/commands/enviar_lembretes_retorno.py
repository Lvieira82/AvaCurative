from datetime import time, timedelta
from html import escape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.core.management.base import BaseCommand
from django.utils import timezone

from consultas.models import RetornoConsulta


HORA_VESPERA = time(21, 0)
HORA_DIA = time(9, 0)


def montar_email(retorno, tipo, para_paciente=False):
    consulta = retorno.consulta
    paciente = consulta.paciente
    profissional = retorno.profissional

    nome_profissional = (
        (profissional.first_name or "").strip().split()[0]
        if (profissional.first_name or "").strip()
        else profissional.get_username()
    )
    nome_paciente = paciente.nome if paciente else "Paciente"
    data = retorno.data_retorno.strftime("%d/%m/%Y")

    if tipo == "vespera":
        assunto = "Lembrete: consulta amanhã - AVA Curativos"
        chamada = "A consulta de retorno está marcada para amanhã."
    else:
        assunto = "Lembrete: consulta hoje - AVA Curativos"
        chamada = "A consulta de retorno está marcada para hoje."

    observacoes = (retorno.observacoes_email or "").strip()
    if para_paciente:
        texto = (
            f"Olá, {nome_paciente}!\\n\\n"
            f"{chamada}\\n"
            f"Data: {data}\\n"
        )
        if observacoes:
            texto += f"\\nOrientações para sua consulta:\\n{observacoes}\\n"
        texto += "\\nAVA Curativos - Cuidado humanizado e seguro!"
        saudacao_html = f"Olá, {escape(nome_paciente)}!"
        titulo_observacoes = "Orientações para sua consulta"
    else:
        texto = (
            f"Olá, {nome_profissional}!\\n\\n"
            f"{chamada}\\n"
            f"Paciente: {nome_paciente}\\n"
            f"Data: {data}\\n"
        )
        if observacoes:
            texto += f"\\nOrientações para o atendimento:\\n{observacoes}\\n"
        texto += "\\nAVA Curativos - Cuidado humanizado e seguro!"
        saudacao_html = f"Olá, {escape(nome_profissional)}!"
        titulo_observacoes = "Orientações para o atendimento"

    html_observacoes = ""
    if observacoes:
        itens = "".join(
            f"<li>{escape(linha.strip())}</li>"
            for linha in observacoes.splitlines()
            if linha.strip()
        )
        html_observacoes = (
            f"<h3>{titulo_observacoes}</h3><ul>{itens}</ul>"
        )

    if para_paciente:
        detalhes_html = f"<p><strong>Data:</strong> {data}</p>"
    else:
        detalhes_html = (
            f"<p><strong>Paciente:</strong> {escape(nome_paciente)}<br>"
            f"<strong>Data:</strong> {data}</p>"
        )

    html = (
        "<div style='font-family:Arial,sans-serif;color:#24372c;line-height:1.6'>"
        "<h2 style='color:#16452f'>AVA Curativos</h2>"
        f"<p>{saudacao_html}</p>"
        f"<p>{chamada}</p>"
        f"{detalhes_html}"
        f"{html_observacoes}"
        "<p>AVA Curativos - Cuidado humanizado e seguro!</p></div>"
    )

    destinatario = paciente.email if para_paciente else profissional.email
    mensagem = EmailMultiAlternatives(
        subject=assunto,
        body=texto,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[destinatario],
    )
    mensagem.attach_alternative(html, "text/html")
    return mensagem


class Command(BaseCommand):
    help = (
        "Envia somente os lembretes de retorno: 21h na véspera "
        "e 09h no dia da consulta."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Mostra os lembretes elegíveis sem enviar e sem gravar alterações.",
        )
        parser.add_argument(
            "--agora",
            type=str,
            help="Data/hora simulada ISO-8601, para validar os horários sem enviar.",
        )

    def handle(self, *args, **options):
        agora = timezone.localtime()
        if options["agora"]:
            from datetime import datetime
            simulada = datetime.fromisoformat(options["agora"])
            if timezone.is_naive(simulada):
                simulada = timezone.make_aware(simulada, timezone.get_current_timezone())
            agora = timezone.localtime(simulada)

        enviados = 0
        falhas = 0
        elegiveis = 0

        retornos = (
            RetornoConsulta.objects
            .select_related("consulta__paciente", "profissional")
            .filter(
                retorno_agendado=True,
                data_retorno__isnull=False,
                profissional__isnull=False,
            )
        )

        for retorno in retornos.iterator():
            profissional = retorno.profissional
            if retorno.lembretes_suspensos or not profissional.email:
                continue
            if not retorno.consulta.paciente:
                continue

            tipo = None
            campo_envio = None

            if (
                agora.date() == retorno.data_retorno - timedelta(days=1)
                and agora.time() >= HORA_VESPERA
                and not retorno.email_vespera_enviado_em
            ):
                tipo = "vespera"
                campo_envio = "email_vespera_enviado_em"
            elif (
                agora.date() == retorno.data_retorno
                and agora.time() >= HORA_DIA
                and not retorno.email_dia_enviado_em
            ):
                tipo = "dia"
                campo_envio = "email_dia_enviado_em"

            if not tipo:
                continue

            elegiveis += 1
            if options["dry_run"]:
                self.stdout.write(
                    f"[SIMULAÇÃO] Consulta {retorno.consulta_id}: lembrete {tipo} "
                    f"para {profissional.email}"
                )
                continue

            mensagens = [montar_email(retorno, tipo)]
            if retorno.consulta.paciente.email:
                mensagens.append(montar_email(retorno, tipo, para_paciente=True))

            try:
                # Uma única conexão SMTP para os dois destinatários.
                with get_connection(
                    fail_silently=False,
                    timeout=getattr(settings, "EMAIL_TIMEOUT", 30),
                ) as conexao:
                    quantidade = conexao.send_messages(mensagens)

                if quantidade == len(mensagens):
                    setattr(retorno, campo_envio, timezone.now())
                    retorno.save(update_fields=[campo_envio])
                    enviados += quantidade
                else:
                    falhas += len(mensagens) - quantidade
                    self.stderr.write(
                        f"SMTP confirmou {quantidade} de {len(mensagens)} e-mails "
                        f"da consulta {retorno.consulta_id}."
                    )
            except Exception as erro:
                falhas += 1
                self.stderr.write(
                    f"Falha no lembrete {tipo} da consulta "
                    f"{retorno.consulta_id}: {type(erro).__name__}: {erro}"
                )

        if options["dry_run"]:
            self.stdout.write(
                f"Simulação concluída. Elegíveis: {elegiveis}. "
                "Nenhum e-mail enviado ou registro alterado."
            )
        else:
            self.stdout.write(
                f"Processamento concluído. Elegíveis: {elegiveis}. "
                f"E-mails enviados: {enviados}. Falhas: {falhas}."
            )
