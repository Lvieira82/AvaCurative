from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.utils import timezone

from consultas.models import AgendaConsulta


class Command(BaseCommand):
    help = "Envia lembretes por e-mail dos retornos agendados para a profissional."

    def handle(self, *args, **options):
        hoje = timezone.localdate()
        amanha = hoje + timedelta(days=1)
        enviados = 0
        falhas = 0

        # Lembrete enviado na véspera do retorno.
        vespera = AgendaConsulta.objects.filter(
            status="AGENDADA",
            data=amanha,
            lembrete_vespera_enviado=False,
        ).exclude(email_profissional="").select_related("paciente")

        for item in vespera:
            if self._enviar(item, "AMANHÃ"):
                item.lembrete_vespera_enviado = True
                item.save(update_fields=["lembrete_vespera_enviado"])
                enviados += 1
            else:
                falhas += 1

        # Segundo lembrete enviado no próprio dia do retorno.
        do_dia = AgendaConsulta.objects.filter(
            status="AGENDADA",
            data=hoje,
            lembrete_dia_enviado=False,
        ).exclude(email_profissional="").select_related("paciente")

        for item in do_dia:
            if self._enviar(item, "HOJE"):
                item.lembrete_dia_enviado = True
                item.save(update_fields=["lembrete_dia_enviado"])
                enviados += 1
            else:
                falhas += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Processamento concluído: {enviados} lembrete(s) enviado(s); "
                f"{falhas} falha(s)."
            )
        )

    def _enviar(self, item, quando):
        paciente = item.paciente.nome if item.paciente else "Paciente não informado"
        data = item.data.strftime("%d/%m/%Y")
        hora = item.hora.strftime("%H:%M") if item.hora else "Horário não informado"
        tipo = item.tipo_ferida or "Não informado"

        assunto = f"Ava Curativos | Retorno {quando.lower()} - {paciente}"
        mensagem = (
            f"Olá!\n\n"
            f"Este é um lembrete de retorno {quando.lower()}.\n\n"
            f"Paciente: {paciente}\n"
            f"Data: {data}\n"
            f"Horário: {hora}\n"
            f"Tipo de ferida: {tipo}\n\n"
            f"Acesse o Ava Curativos para consultar a agenda.\n\n"
            f"Ava Curativos - Gestão Clínica"
        )

        try:
            send_mail(
                assunto,
                mensagem,
                settings.DEFAULT_FROM_EMAIL,
                [item.email_profissional],
                fail_silently=False,
            )
            self.stdout.write(f"Lembrete {quando.lower()} enviado para {item.email_profissional}.")
            return True
        except Exception as exc:
            self.stderr.write(
                self.style.ERROR(
                    f"Falha no envio do agendamento {item.pk}: {exc}"
                )
            )
            return False
