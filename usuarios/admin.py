from django.contrib import admin
from .models import AuditoriaSistema


@admin.register(AuditoriaSistema)
class AuditoriaSistemaAdmin(admin.ModelAdmin):
    list_display = ("criado_em", "usuario", "evento", "metodo", "status_http", "endereco_ip")
    list_filter = ("evento", "metodo", "status_http", "criado_em")
    search_fields = ("usuario__username", "caminho", "endereco_ip")
    date_hierarchy = "criado_em"
    ordering = ("-criado_em",)
    readonly_fields = ("usuario", "evento", "metodo", "caminho", "status_http", "endereco_ip", "agente_usuario", "criado_em")

    def has_view_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_staff

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
