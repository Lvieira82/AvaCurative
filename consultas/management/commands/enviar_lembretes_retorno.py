from datetime import time, timedelta
from html import escape

from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone

from consultas.models import RetornoConsulta


def enviar_email(assunto, mensagem, profissional, retorno):
    """Envia versão texto e HTML, incluindo checklist de observações."""
    email = EmailMultiAlternatives(
        assunto,
        mensagem,
        settings.DEFAULT_FROM_EMAIL,
        [profissional.email],
    )

    itens = [
        linha.strip().lstrip("-•* ").strip()
        for linha in (retorno.observacoes_email or "").splitlines()
        if linha.strip()
    ]

    checklist_html = ""
    if itens:
        linhas = "".join(
            "<li style='margin:7px 0;list-style:none'>"
            "<span style='display:inline-block;width:15px;height:15px;"
            "border:1px solid #8f7c6e;border-radius:3px;margin-right:9px;"
            "vertical-align:middle'></span>"
            + escape(item)
            + "</li>"
            for item in itens
        )
        checklist_html = (
            "<div style='margin:22px 0;padding:16px;background:#f8f5ec;"
            "border-left:4px solid #c8a653;border-radius:6px'>"
            "<h3 style='margin:0 0 12px;color:#174b34'>"
            "Observações para este atendimento!</h3>"
            "<ul style='padding:0;margin:0'>" + linhas + "</ul></div>"
        )

    texto_html = "<br>".join(escape(linha) for linha in mensagem.splitlines())
    html = (
        "<div style='font-family:Arial,sans-serif;color:#24372c;line-height:1.6'>"
        "<h2 style='color:#16452f'>AVA Curativos</h2>"
        "<p>" + texto_html + "</p>"
        + checklist_html
        + "<p style='margin-top:24px'><a href='"
        + escape(
            getattr(settings, "SITE_URL", "https://avacurativos.com.br").rstrip("/")
            + f"/consulta/{retorno.consulta_id}/suspender-lembretes/"
        )
        + "' style='display:inline-block;background:#c8a653;color:#173c2b;"
        "padding:12px 18px;border-radius:7px;text-decoration:none;font-weight:bold'>"
        "Não enviar mais lembretes desta consulta</a></p>"
        "<p style='font-size:12px;color:#66756b'>Esta opção suspende somente os lembretes desta consulta. "
        "Outras consultas do mesmo paciente continuarão recebendo avisos normalmente.</p>"
        "<p><strong>AVA Curativos - Cuidado humanizado e seguro!</strong></p>"
        "</div>"
    )
    email.attach_alternative(html, "text/html")
    return email.send(fail_silently=False)


class Command(BaseCommand):
    help = "Envia os lembretes de retorno da AVA Curativos."

    def handle(self, *args, **options):
        agora = timezone.localtime()
        enviados = 0
        erros = 0

        retornos = RetornoConsulta.objects.select_related(
            "consulta__paciente", "profissional"
        ).filter(profissional__isnull=False)

        for retorno in retornos:
            profissional = retorno.profissional
            consulta = retorno.consulta
            paciente = consulta.paciente

            if not profissional.email or not paciente:
                continue

            if retorno.lembretes_suspensos:
                continue

            nome_profissional = (profissional.first_name or "").strip().split()[0] if (profissional.first_name or "").strip() else profissional.get_username()
            nome_paciente = paciente.nome
            data_consulta = timezone.localtime(
                consulta.finalizada_em or consulta.criada_em
            ).strftime("%d/%m/%Y")

            # Informativo recorrente: inicia após 48 horas e se repete
            # a cada 8 horas até o profissional estancar este aviso.
            data_registro = timezone.localtime(
                consulta.finalizada_em or consulta.criada_em
            )
            intervalo_informativo = (
                retorno.email_48h_enviado_em + timedelta(hours=8)
                if retorno.email_48h_enviado_em
                else data_registro + timedelta(hours=48)
            )
            if (
                not retorno.aviso_48h_estancado
                and agora >= data_registro + timedelta(hours=48)
                and agora >= intervalo_informativo
            ):
                if retorno.retorno_agendado and retorno.data_retorno:
                    situacao = (
                        "Você agendou o retorno para "
                        f"{retorno.data_retorno.strftime('%d/%m/%Y')}."
                    )
                else:
                    situacao = "Você não agendou um retorno para este paciente."

                mensagem = (
                    "INFORMATIVO DE CONSULTA!\n\n"
                    f"Olá, {nome_profissional}!\n\n"
                    f"Não se esqueça do acompanhamento do paciente {nome_paciente}. "
                    f"A última consulta foi em {data_consulta}.\n"
                    f"{situacao}\n\n"
                    "AVA Curativos - Cuidado humanizado e seguro!"
                )
                try:
                    if enviar_email(
                        "INFORMATIVO DE CONSULTA! - AVA Curativos",
                        mensagem,
                        profissional,
                        retorno,
                    ):
                        retorno.email_48h_enviado_em = timezone.now()
                        retorno.save(update_fields=["email_48h_enviado_em"])
                        enviados += 1
                except Exception as erro:
                    erros += 1
                    self.stderr.write(
                        f"Falha no aviso de 48h da consulta {consulta.id}: {erro}"
                    )

            if not retorno.retorno_agendado or not retorno.data_retorno:
                continue

            data_retorno = retorno.data_retorno
            hoje = agora.date()

            # Lembrete da véspera: a partir das 20h.
            if (
                hoje == data_retorno - timedelta(days=1)
                and agora.time() >= time(20, 0)
                and not retorno.email_vespera_enviado_em
            ):
                assunto = "Lembrete: consulta amanhã - AVA Curativos"
                horario = "A próxima consulta está marcada para amanhã."
                campo = "email_vespera_enviado_em"

            # Lembrete do dia: a partir das 08h.
            elif (
                hoje == data_retorno
                and agora.time() >= time(8, 0)
                and not retorno.email_dia_enviado_em
            ):
                assunto = "Lembrete: consulta hoje - AVA Curativos"
                horario = "A consulta de retorno está marcada para hoje."
                campo = "email_dia_enviado_em"
            else:
                continue

            mensagem = (
                "INFORMATIVO DE CONSULTA!\n\n"
                f"Olá, {nome_profissional}!\n\n"
                f"{horario}\n"
                f"Paciente: {nome_paciente}\n"
                f"Data do retorno: {data_retorno.strftime('%d/%m/%Y')}\n"
                f"Última consulta: {data_consulta}\n\n"
                "AVA Curativos - Cuidado humanizado e seguro!"
            )
            try:
                if enviar_email(assunto, mensagem, profissional, retorno):
                    setattr(retorno, campo, timezone.now())
                    retorno.save(update_fields=[campo])
                    enviados += 1
            except Exception as erro:
                erros += 1
                self.stderr.write(
                    f"Falha no lembrete da consulta {consulta.id}: {erro}"
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Processamento concluído. E-mails enviados: {enviados}. Falhas: {erros}."
            )
        )
