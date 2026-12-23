
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from usuarios.views import login_view, logout_view, cadastro_usuario
from pacientes.views import home, cadastrar_paciente, buscar_paciente, arquivo_paciente, autocomplete_pacientes, historico_consultas, editar_paciente, alterar_status_paciente, excluir_paciente
from consultas.views import nova_consulta, editar_consulta, prescrever_consulta
from consultas.prescricao_views import ver_prescricao
from consultas.email_views import confirmar_envio_pdf, baixar_pdf, visualizar_pdf, preparar_pdf_email_consulta, revisar_pdf_email_consulta, arquivo_pdf_email_pronto, liberar_envio_pdf_email, confirmar_envio_pdf_pronto, enviar_pdf_email_pronto
from gestao.views import painel_gestao
from consultas.views import historico_consultas
from consultas.views import (
    nova_consulta,
    editar_consulta,
    agenda,
    novo_agendamento,
    marcar_realizada,
    cancelar_agendamento,
    horarios_disponiveis,
    salvar_agendamento,
    bloquear_horario,
    historico_consultas,
    detalhe_consulta,
    imprimir_consulta,
    prescrever_paciente,
    desbloquear_horario,
    desbloquear_dia,
    desmarcar_consulta_agendada,
    consultar_agendamentos_paciente,
    autosave_consulta,
    marcar_retorno,
    suspender_lembretes_consulta,
)
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('login/', login_view, name='login'),
    path('senha/esqueci/', auth_views.PasswordResetView.as_view(
        template_name='registration/password_reset_form.html',
        email_template_name='registration/password_reset_email.txt',
        subject_template_name='registration/password_reset_subject.txt',
        success_url=reverse_lazy('password_reset_done'),
    ), name='password_reset'),
    path('senha/enviada/', auth_views.PasswordResetDoneView.as_view(
        template_name='registration/password_reset_done.html',
    ), name='password_reset_done'),
    path('senha/redefinir/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='registration/password_reset_confirm.html',
        success_url=reverse_lazy('password_reset_complete'),
    ), name='password_reset_confirm'),
    path('senha/concluida/', auth_views.PasswordResetCompleteView.as_view(
        template_name='registration/password_reset_complete.html',
    ), name='password_reset_complete'),
    path('logout/', logout_view, name='logout'),
    path('cadastro/', cadastro_usuario, name='cadastro_usuario'),
    path('paciente/novo/', cadastrar_paciente, name='cadastrar_paciente'),
    path('paciente/buscar/', buscar_paciente, name='buscar_paciente'),
    path('paciente/<int:id>/arquivo/', arquivo_paciente, name='arquivo_paciente'),
    path('paciente/<int:id>/editar/', editar_paciente, name='editar_paciente'),
    path('paciente/<int:id>/status/', alterar_status_paciente, name='alterar_status_paciente'),
    path('paciente/<int:id>/excluir/', excluir_paciente, name='excluir_paciente'),
    path('consulta/nova/<int:paciente_id>/', nova_consulta, name='nova_consulta'),
    path('consulta/editar/<int:id>/', editar_consulta, name='editar_consulta'),
    path('gestao/', painel_gestao, name='painel_gestao'),
    path('agenda/', agenda, name='agenda'),
    path('agenda/novo/', novo_agendamento, name='novo_agendamento'),
    path('agenda/<int:id>/realizada/', marcar_realizada, name='marcar_realizada'),
    path('agenda/<int:id>/cancelar/', cancelar_agendamento, name='cancelar_agendamento'),
    path('pacientes/autocomplete/', autocomplete_pacientes, name='autocomplete_pacientes'),
    path('consultas/historico/<int:paciente_id>/', historico_consultas, name='historico_consultas'),
    path('agenda/horarios/', horarios_disponiveis, name='horarios_disponiveis'),
    path('agenda/salvar/', salvar_agendamento, name='salvar_agendamento'),
    path('agenda/bloquear/', bloquear_horario, name='bloquear_horario'),
    path('paciente/<int:id>/historico/', historico_consultas, name='historico_consultas'),
    path('consulta/<int:id>/', detalhe_consulta, name='detalhe_consulta'),
    path('consulta/<int:id>/imprimir/', imprimir_consulta, name='imprimir_consulta'),
    path('documento/<str:tipo>/<int:id>/enviar-email/', confirmar_envio_pdf, name='confirmar_envio_pdf'),
    path('documento/<str:tipo>/<int:id>/baixar-pdf/', baixar_pdf, name='baixar_pdf'),
    path('documento/<str:tipo>/<int:id>/visualizar-pdf/', visualizar_pdf, name='visualizar_pdf'),
    path('consulta/<int:id>/pdf/preparar-email/', preparar_pdf_email_consulta, name='preparar_pdf_email_consulta'),
    path('consulta/<int:id>/pdf/revisar-email/<str:token>/', revisar_pdf_email_consulta, name='revisar_pdf_email_consulta'),
    path('consulta/<int:id>/pdf/arquivo-pronto/<str:token>/', arquivo_pdf_email_pronto, name='arquivo_pdf_email_pronto'),
    path('consulta/<int:id>/pdf/liberar-envio/<str:token>/', liberar_envio_pdf_email, name='liberar_envio_pdf_email'),
    path('consulta/<int:id>/pdf/confirmar-envio/<str:token>/', confirmar_envio_pdf_pronto, name='confirmar_envio_pdf_pronto'),
    path('consulta/<int:id>/pdf/enviar-pronto/<str:token>/', enviar_pdf_email_pronto, name='enviar_pdf_email_pronto'),
    path('consulta/<int:id>/prescrever/', prescrever_consulta, name='prescrever_consulta'),
    path('consulta/<int:id>/prescricao/ver/', ver_prescricao, name='ver_prescricao'),
    path('paciente/<int:id>/prescrever/', prescrever_paciente, name='prescrever_paciente'),
    path('agenda/desbloquear/', desbloquear_horario, name='desbloquear_horario'),
    path('agenda/desbloquear-dia/', desbloquear_dia, name='desbloquear_dia'),
    path('agenda/desmarcar/<int:id>/', desmarcar_consulta_agendada, name='desmarcar_consulta_agendada'),
    path('agenda/consultar-agendados/', consultar_agendamentos_paciente, name='consultar_agendamentos_paciente'),
    path('consulta/<int:id>/autosave/', autosave_consulta, name='autosave_consulta'),
    path('consulta/<int:id>/marcar-retorno/', marcar_retorno, name='marcar_retorno'),
    path('consulta/<int:id>/suspender-lembretes/', suspender_lembretes_consulta, name='suspender_lembretes_consulta'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
