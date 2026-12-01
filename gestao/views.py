import json
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.utils import timezone

from pacientes.models import Paciente
from consultas.models import Consulta, AgendaConsulta, Prescricao


@login_required
def painel_gestao(request):
    hoje = timezone.localdate()
    inicio_padrao = hoje.replace(day=1)

    try:
        data_inicio = timezone.datetime.strptime(
            request.GET.get("inicio", inicio_padrao.isoformat()), "%Y-%m-%d"
        ).date()
    except (TypeError, ValueError):
        data_inicio = inicio_padrao

    try:
        data_fim = timezone.datetime.strptime(
            request.GET.get("fim", hoje.isoformat()), "%Y-%m-%d"
        ).date()
    except (TypeError, ValueError):
        data_fim = hoje

    if data_inicio > data_fim:
        data_inicio, data_fim = data_fim, data_inicio

    consultas_periodo = Consulta.objects.filter(
        status="DEFINITIVA",
        finalizada_em__date__gte=data_inicio,
        finalizada_em__date__lte=data_fim,
    )
    prescricoes_periodo = Prescricao.objects.filter(
        criada_em__date__gte=data_inicio,
        criada_em__date__lte=data_fim,
    )
    pacientes_atendidos = (
        consultas_periodo.exclude(paciente__isnull=True)
        .values("paciente_id").distinct().count()
    )

    consultas_por_mes = (
        consultas_periodo
        .annotate(mes=TruncMonth("finalizada_em"))
        .values("mes")
        .annotate(total=Count("id"))
        .order_by("mes")
    )
    meses_labels = [
        item["mes"].strftime("%m/%Y")
        for item in consultas_por_mes if item["mes"]
    ]
    meses_valores = [
        item["total"] for item in consultas_por_mes if item["mes"]
    ]

    origem_qs = (
        Paciente.objects
        .values("origem")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    origem_labels = [item["origem"] or "Não informado" for item in origem_qs]
    origem_valores = [item["total"] for item in origem_qs]

    proximos_agendamentos = (
        AgendaConsulta.objects
        .filter(status="AGENDADA", data__gte=hoje)
        .select_related("paciente")
        .order_by("data", "hora")[:12]
    )

    return render(
        request,
        "gestao/painel.html",
        {
            "data_inicio": data_inicio,
            "data_fim": data_fim,
            "total_pacientes": Paciente.objects.count(),
            "pacientes_atendidos": pacientes_atendidos,
            "total_consultas": consultas_periodo.count(),
            "total_prescricoes": prescricoes_periodo.count(),
            "usuarios_ativos": User.objects.filter(is_active=True).count(),
            "total_agendamentos": AgendaConsulta.objects.filter(
                data__gte=hoje, status="AGENDADA"
            ).count(),
            "total_canceladas": AgendaConsulta.objects.filter(
                status="CANCELADA",
                data__gte=data_inicio,
                data__lte=data_fim,
            ).count(),
            "meses_labels": json.dumps(meses_labels),
            "meses_valores": json.dumps(meses_valores),
            "origem_labels": json.dumps(origem_labels),
            "origem_valores": json.dumps(origem_valores),
            "proximos_agendamentos": proximos_agendamentos,
        }
    )
