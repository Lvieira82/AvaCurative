from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone

from consultas.models import RetornoConsulta, SuspensaoAvisoPaciente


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
            if SuspensaoAvisoPaciente.objects.filter(profissional=profissional, paciente=paciente, ativo=True).exists():
                continue

            nome_profissional = profissional.get_username()
            nome_paciente = paciente.nome
            data_consulta = timezone.localtime(
                consulta.finalizada_em or consulta.criada_em
            ).strftime("%d/%m/%Y")

            # Aviso único 48 horas após o registro/finalização da consulta.
            data_registro = timezone.localtime(
                consulta.finalizada_em or consulta.criada_em
            )
            if (
                not retorno.email_48h_enviado_em
                and agora >= data_registro + timedelta(hours=48)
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
                    resultado = send_mail(
                        "INFORMATIVO DE CONSULTA! - AVA Curativos",
                        mensagem,
                        settings.DEFAULT_FROM_EMAIL,
                        [profissional.email],
                        fail_silently=False,
                    )
                    if resultado:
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

            # Lembrete da véspera: a partir das 20h, somente na véspera.
            if (
                hoje == data_retorno - timedelta(days=1)
                and agora.time() >= time(20, 0)
                and not retorno.email_vespera_enviado_em
            ):
                assunto = "Lembrete: consulta amanhã - AVA Curativos"
                horario = "A próxima consulta está marcada para amanhã."
                campo = "email_vespera_enviado_em"

            # Lembrete do próprio dia: a partir das 08h.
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
                url_suspensao = (
                    getattr(settings, "SITE_URL", "https://avacurativos.com.br").rstrip("/")
                    + f"/avisos/paciente/{paciente.id}/suspender/"
                )
                html = (
                    "<div style='font-family:Arial,sans-serif;color:#24372c;line-height:1.6'>"
                    "<h2 style='color:#16452f'>AVA Curativos</h2>"
                    + "<p>" + mensagem.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(chr(10), "<br>") + "</p>"
                    + "<p style='margin-top:24px'><a href='" + url_suspensao + "' "
                    + "style='display:inline-block;background:#c8a653;color:#173c2b;padding:12px 18px;border-radius:7px;text-decoration:none;font-weight:bold'>"
                    + "Deseja suspender avisos deste paciente?</a></p>"
                    + "<p style='font-size:12px;color:#66756b'>A suspensão será aplicada somente a este paciente para o seu usuário e exigirá confirmação no AVA.</p>"
                    + "<p>AVA Curativos - Cuidado humanizado e seguro!</p></div>"
                )
                email = EmailMultiAlternatives(assunto, mensagem, settings.DEFAULT_FROM_EMAIL, [profissional.email])
                email.attach_alternative(html, "text/html")
                resultado = email.send(fail_silently=False)
                if resultado:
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
