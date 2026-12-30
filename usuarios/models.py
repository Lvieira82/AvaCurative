from django.conf import settings
from django.db import models


class AuditoriaSistema(models.Model):
    """Trilha de segurança para ações administrativas e de cadastro."""
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="eventos_auditoria_sistema")
    evento = models.CharField(max_length=80, db_index=True)
    metodo = models.CharField(max_length=10)
    caminho = models.CharField(max_length=500)
    status_http = models.PositiveSmallIntegerField()
    endereco_ip = models.GenericIPAddressField(null=True, blank=True)
    agente_usuario = models.CharField(max_length=300, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Registro de auditoria"
        verbose_name_plural = "Registros de auditoria"
        indexes = [
            models.Index(fields=["usuario", "-criado_em"]),
            models.Index(fields=["evento", "-criado_em"]),
        ]

    def __str__(self):
        identificacao = self.usuario.get_username() if self.usuario_id else "Não autenticado"
        return f"{self.criado_em:%d/%m/%Y %H:%M:%S} - {identificacao} - {self.evento}"
