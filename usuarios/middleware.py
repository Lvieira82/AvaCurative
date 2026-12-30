import ipaddress
import logging
from django.urls import resolve, Resolver404
from .models import AuditoriaSistema

logger = logging.getLogger(__name__)


class AuditoriaSegurancaMiddleware:
    """Registra eventos administrativos sem capturar dados clínicos ou senhas."""

    EXCLUIDOS = ("/consulta/", "/consultas/", "/prescricao/", "/prescricoes/", "/admin/consultas/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario_antes = request.user
        response = self.get_response(request)
        try:
            self.registrar(request, response, usuario_antes)
        except Exception:
            # A trilha nunca deve interromper consultas, prescrições ou autosave.
            logger.exception("Falha ao gravar auditoria de segurança.")
        return response

    def registrar(self, request, response, usuario_antes):
        path = request.path
        if path.startswith(self.EXCLUIDOS):
            return
        method = request.method.upper()
        leitura_prontuario = method == "GET" and path.startswith("/paciente/") and "/arquivo/" in path
        if method not in {"POST", "PUT", "PATCH", "DELETE"} and path != "/logout/" and not leitura_prontuario:
            return

        try:
            route_name = resolve(path).url_name or ""
        except Resolver404:
            route_name = ""

        if path == "/login/":
            event = "LOGIN_SUCESSO" if request.user.is_authenticated and response.status_code < 400 else "LOGIN_FALHA"
        elif path == "/logout/":
            event = "LOGOUT"
        elif path.startswith("/admin/"):
            event = "ACAO_ADMINISTRATIVA"
        elif leitura_prontuario:
            event = "ACESSO_PRONTUARIO"
        elif "/excluir/" in path:
            event = "EXCLUSAO_PACIENTE"
        elif "/status/" in path:
            event = "ALTERACAO_STATUS_PACIENTE"
        elif "/editar/" in path and path.startswith("/paciente/"):
            event = "EDICAO_PACIENTE"
        elif path == "/paciente/novo/":
            event = "CADASTRO_PACIENTE"
        elif path.startswith("/senha/"):
            event = "GESTAO_SENHA"
        elif path.startswith("/cadastro/") or "usuario" in route_name:
            event = "GESTAO_USUARIO"
        else:
            event = "OPERACAO_ADMINISTRATIVA"

        raw_ip = request.META.get("REMOTE_ADDR")
        try:
            ip = str(ipaddress.ip_address(raw_ip)) if raw_ip else None
        except ValueError:
            ip = None

        usuario_evento = usuario_antes if path == "/logout/" else request.user
        AuditoriaSistema.objects.create(
            usuario=usuario_evento if usuario_evento.is_authenticated else None,
            evento=event,
            metodo=method,
            caminho=path[:500],
            status_http=response.status_code,
            endereco_ip=ip,
            agente_usuario=request.META.get("HTTP_USER_AGENT", "")[:300],
        )
