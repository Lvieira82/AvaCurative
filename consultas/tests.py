from datetime import date
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from consultas.models import Consulta, RetornoConsulta
from pacientes.models import Paciente


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="ava.curativo@gmail.com",
    TIME_ZONE="America/Sao_Paulo",
)
class LembretesRetornoTests(TestCase):
    def setUp(self):
        self.profissional = User.objects.create_user(
            username="profissional",
            password="senha-teste",
            first_name="Ana",
            email="profissional@example.com",
        )
        self.paciente = Paciente.objects.create(
            nome="Paciente Teste",
            endereco="Rua Teste",
            telefone="71999999999",
            data_nascimento=date(1980, 1, 1),
            origem="OUTROS",
            email="paciente@example.com",
        )
        self.consulta = Consulta.objects.create(
            paciente=self.paciente,
            status="DEFINITIVA",
        )
        self.retorno = RetornoConsulta.objects.create(
            consulta=self.consulta,
            profissional=self.profissional,
            data_retorno=date(2026, 12, 11),
            retorno_agendado=True,
            observacoes_email="Levar material\nObservar cicatrização",
        )

    def executar(self, instante):
        call_command(
            "enviar_lembretes_retorno",
            agora=instante,
            verbosity=0,
        )

    def test_envia_as_21h_da_vespera(self):
        self.executar("2026-12-10T21:00:00-03:00")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("amanhã", mail.outbox[0].subject)
        self.retorno.refresh_from_db()
        self.assertIsNotNone(self.retorno.email_vespera_enviado_em)

    def test_envia_as_09h_do_dia_da_consulta(self):
        self.executar("2026-12-11T09:00:00-03:00")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("hoje", mail.outbox[0].subject)
        self.retorno.refresh_from_db()
        self.assertIsNotNone(self.retorno.email_dia_enviado_em)

    def test_nao_envia_antes_dos_horarios_programados(self):
        self.executar("2026-12-10T20:59:00-03:00")
        self.executar("2026-12-11T08:59:00-03:00")
        self.assertEqual(len(mail.outbox), 0)

    def test_nao_duplica_lembrete_ja_enviado(self):
        self.executar("2026-12-10T21:00:00-03:00")
        self.executar("2026-12-10T21:05:00-03:00")
        self.assertEqual(len(mail.outbox), 1)

    def test_dry_run_nao_envia_nem_grava_timestamp(self):
        call_command(
            "enviar_lembretes_retorno",
            agora="2026-12-10T21:00:00-03:00",
            dry_run=True,
            verbosity=0,
        )
        self.assertEqual(len(mail.outbox), 0)
        self.retorno.refresh_from_db()
        self.assertIsNone(self.retorno.email_vespera_enviado_em)
