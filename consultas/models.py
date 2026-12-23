from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User

from pacientes.models import Paciente

class LesaoAtendimento(models.Model):
    """Catálogo padronizado de tipos de lesão para indicadores clínicos."""

    nome = models.CharField(max_length=120, unique=True)
    ordem = models.PositiveSmallIntegerField(default=0)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "Tipo de lesão"
        verbose_name_plural = "Tipos de lesão"

    def __str__(self):
        return self.nome


class Consulta(models.Model):

    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.CASCADE,
        related_name="prescricoes",
        null=True,
        blank=True
    )

    lesoes = models.ManyToManyField(
        "LesaoAtendimento",
        blank=True,
        related_name="consultas",
        verbose_name="Lesões atendidas",
    )

    diagnostico_clinico = models.TextField(
        blank=True,
        null=True,
        verbose_name="Diagnóstico Clínico"
    )

    anamnese = models.TextField(
        blank=True,
        null=True
    )

    conduta = models.TextField(
        blank=True,
        null=True
    )

    diabetes = models.BooleanField(
        default=False
    )

    hipertensao = models.BooleanField(
        default=False,
        verbose_name="Hipertenso"
    )

    doenca_cronica = models.BooleanField(
        default=False,
        verbose_name="Doença crônica"
    )

    descricao = models.TextField(
        blank=True,
        null=True,
        verbose_name="Observação / Evolução"
    )

    criada_em = models.DateTimeField(
        auto_now_add=True
    )

    atualizada_em = models.DateTimeField(
        auto_now=True
    )

    pdf_arquivo = models.BinaryField(null=True, blank=True)
    pdf_nome = models.CharField(max_length=180, blank=True, default="")

    status = models.CharField(
        max_length=20,
        choices=[
            ("RASCUNHO", "Rascunho"),
            ("DEFINITIVA", "Definitiva"),
        ],
        default="RASCUNHO",
    )

    finalizada_em = models.DateTimeField(
        null=True,
        blank=True,
    )

    finalizada_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="consultas_finalizadas",
    )

    def pode_editar(self):
        """
        Rascunho:
        pode continuar sendo salvo pelo autosave.

        Definitiva:
        somente pode ser editada no mesmo dia
        da finalização.
        """

        agora = timezone.localtime()

        if self.status == "RASCUNHO":
            return True

        if not self.finalizada_em:
            return False

        return (
            timezone.localtime(
                self.finalizada_em
            ).date()
            == agora.date()
        )

    def __str__(self):
        return f"Consulta de {self.paciente.nome}"
    
    
   

    
class AuditoriaConsulta(models.Model):

    consulta = models.ForeignKey(
        Consulta,
        on_delete=models.CASCADE,
        related_name="auditorias"
    )

    usuario = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    descricao_anterior = models.TextField(blank=True, null=True)
    descricao_nova = models.TextField(blank=True, null=True)

    diabetes_anterior = models.BooleanField(default=False)
    diabetes_novo = models.BooleanField(default=False)

    hipertensao_anterior = models.BooleanField(default=False)
    hipertensao_novo = models.BooleanField(default=False)

    doenca_cronica_anterior = models.BooleanField(default=False)
    doenca_cronica_novo = models.BooleanField(default=False)

    editado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Auditoria da consulta {self.consulta.id}"
class AgendaConsulta(models.Model):

    STATUS_CHOICES = [
        ("AGENDADA", "Agendada"),
        ("REALIZADA", "Realizada"),
        ("CANCELADA", "Cancelada"),
        ("BLOQUEADA", "Bloqueada"),
    ]

    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.CASCADE,
        related_name="agendamentos",
        blank=True,
        null=True
    )

    data = models.DateField()

    hora = models.TimeField(
        blank=True,
        null=True
    )

    observacao = models.TextField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="AGENDADA"
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["data", "hora"]
        unique_together = (("data", "hora"),)

    def __str__(self):
        return f"{self.data} {self.hora} - {self.status}"
    
class FotoConsulta(models.Model):

    consulta = models.ForeignKey(
        Consulta,
        on_delete=models.CASCADE,
        related_name="fotos"
    )

    imagem = models.ImageField(
        upload_to="consultas/fotos/"
    )

    enviada_em = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        if self.consulta and self.consulta.paciente:
    
            return (
                f"{self.consulta.paciente.nome} - "
                f"{self.enviada_em.strftime('%d/%m/%Y %H:%M')}"
            )
    
        return f"Foto {self.id}"
class Prescricao(models.Model):

    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.CASCADE,
        related_name="prescricoes_paciente",
        null=True,
        blank=True
    )

    consulta = models.ForeignKey(
        Consulta,
        on_delete=models.SET_NULL,
        related_name="prescricoes_consulta",
        null=True,
        blank=True
    )

    texto = models.TextField(
        verbose_name="Prescrição"
    )

    pdf_arquivo = models.BinaryField(null=True, blank=True)
    pdf_nome = models.CharField(max_length=180, blank=True, default="")

    criada_em = models.DateTimeField(
        auto_now_add=True
    )

    atualizada_em = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        if self.paciente:
            return f"Prescrição {self.id} - {self.paciente.nome}"

        return f"Prescrição {self.id}"


class RetornoConsulta(models.Model):
    """Retorno registrado pela profissional e controle dos lembretes enviados."""

    consulta = models.OneToOneField(
        Consulta,
        on_delete=models.CASCADE,
        related_name="retorno"
    )
    profissional = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="retornos_consulta"
    )
    data_retorno = models.DateField(null=True, blank=True)
    retorno_agendado = models.BooleanField(default=False)
    observacoes_email = models.TextField(blank=True, default="", verbose_name="Observações para este atendimento")
    registrado_em = models.DateTimeField(auto_now_add=True)
    email_vespera_enviado_em = models.DateTimeField(null=True, blank=True)
    email_dia_enviado_em = models.DateTimeField(null=True, blank=True)
    lembretes_suspensos = models.BooleanField(default=False, verbose_name="Lembretes desta consulta suspensos")

    class Meta:
        ordering = ["-registrado_em"]

    def __str__(self):
        if self.consulta.paciente:
            return f"Retorno de {self.consulta.paciente.nome}"
        return f"Retorno da consulta {self.consulta_id}"

class SuspensaoAvisoPaciente(models.Model):
    profissional = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="suspensoes_avisos"
    )
    paciente = models.ForeignKey(
        Paciente, on_delete=models.CASCADE, related_name="suspensoes_avisos"
    )
    suspenso_em = models.DateTimeField(auto_now_add=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        unique_together = (("profissional", "paciente"),)
        verbose_name = "Suspensão de aviso por paciente"

    def __str__(self):
        return f"Avisos de {self.paciente} para {self.profissional}"
