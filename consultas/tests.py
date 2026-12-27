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
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[0].to, ["profissional@example.com"])
        self.assertEqual(mail.outbox[1].to, ["paciente@example.com"])
        self.assertIn("amanhã", mail.outbox[0].subject)
        self.assertIn("Olá, Paciente Teste!", mail.outbox[1].body)
        self.assertIn("Orientações para sua consulta", mail.outbox[1].body)
        self.retorno.refresh_from_db()
        self.assertIsNotNone(self.retorno.email_vespera_enviado_em)

    def test_envia_as_09h_do_dia_da_consulta(self):
        self.executar("2026-12-11T09:00:00-03:00")
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[0].to, ["profissional@example.com"])
        self.assertEqual(mail.outbox[1].to, ["paciente@example.com"])
        self.assertIn("hoje", mail.outbox[0].subject)
        self.assertIn("Olá, Paciente Teste!", mail.outbox[1].body)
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



class PrescricaoFluxoTests(TestCase):
    def setUp(self):
        self.profissional = User.objects.create_user(
            username="prescricao_user",
            password="senha-teste",
        )
        self.paciente = Paciente.objects.create(
            nome="Paciente Prescrição",
            endereco="Rua Teste",
            telefone="71999999999",
            data_nascimento=date(1980, 1, 1),
            origem="OUTROS",
        )
        self.consulta = Consulta.objects.create(
            paciente=self.paciente,
            status="DEFINITIVA",
        )
        self.client.force_login(self.profissional)

    def test_salva_prescricao_enviada_pelo_campo_texto(self):
        from consultas.models import Prescricao
        from django.urls import reverse

        conteudo = "<div><strong>Curativo diário</strong></div><div>Retorno em 7 dias.</div>"
        resposta = self.client.post(
            reverse("prescrever_consulta", args=[self.consulta.id]),
            {"texto": conteudo},
        )

        self.assertEqual(resposta.status_code, 302)
        self.assertRedirects(
            resposta,
            reverse("ver_prescricao", args=[self.consulta.id]),
        )
        prescricao = Prescricao.objects.get(consulta=self.consulta)
        self.assertEqual(prescricao.paciente, self.paciente)
        self.assertEqual(prescricao.texto, conteudo)

        tela_prescricao = self.client.get(
            reverse("ver_prescricao", args=[self.consulta.id])
        )
        self.assertEqual(tela_prescricao.status_code, 200)
        self.assertContains(tela_prescricao, "Enviar prescrição por e-mail")

    def test_reabre_prescricao_com_conteudo_salvo(self):
        from consultas.models import Prescricao
        from django.urls import reverse

        conteudo = "<div><strong>Prescrição persistida</strong></div>"
        Prescricao.objects.create(
            consulta=self.consulta,
            paciente=self.paciente,
            texto=conteudo,
        )

        resposta = self.client.get(
            reverse("prescrever_consulta", args=[self.consulta.id])
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Prescrição persistida")
        self.assertContains(resposta, 'id="textoImpressao"')

    def test_rejeita_prescricao_vazia_sem_criar_registro(self):
        from consultas.models import Prescricao
        from django.urls import reverse

        resposta = self.client.post(
            reverse("prescrever_consulta", args=[self.consulta.id]),
            {"texto": ""},
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(Prescricao.objects.filter(consulta=self.consulta).count(), 0)
        self.assertContains(resposta, "Digite o texto da prescrição antes de salvar.")
