import json

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.utils import timezone

from consultas.models import AgendaConsulta, Consulta, Prescricao, LesaoAtendimento
from pacientes.models import Paciente


def _serie_mensal(queryset, campo_data):
    """Retorna rótulos e totais agrupados por mês."""
    registros = (
        queryset
        .annotate(mes=TruncMonth(campo_data))
        .values("mes")
        .annotate(total=Count("id"))
        .order_by("mes")
    )

    labels = []
    valores = []
    for item in registros:
        if item["mes"]:
            labels.append(item["mes"].strftime("%m/%Y"))
            valores.append(item["total"])

    return labels, valores


def _mes_com_maior_total(labels, valores):
    if not valores:
        return "—", 0
    indice = max(range(len(valores)), key=valores.__getitem__)
    return labels[indice], valores[indice]


@login_required
def painel_gestao(request):
    hoje = timezone.localdate()

    total_pacientes = Paciente.objects.count()
    total_pacientes_com_diabetes = Paciente.objects.filter(diabetes=True).count()
    total_pacientes_com_hipertensao = Paciente.objects.filter(hipertensao=True).count()
    total_consultas = Consulta.objects.count()
    total_prescricoes = Prescricao.objects.count()

    total_consultas_mes = Consulta.objects.filter(
        criada_em__year=hoje.year,
        criada_em__month=hoje.month,
    ).count()

    total_cadastros_mes = Paciente.objects.filter(
        criado_em__year=hoje.year,
        criado_em__month=hoje.month,
    ).count()

    total_agendamentos = AgendaConsulta.objects.filter(
        data__gte=hoje,
    ).exclude(status="CANCELADA").count()

    total_canceladas = AgendaConsulta.objects.filter(
        status="CANCELADA",
    ).count()

    consultas_labels, consultas_valores = _serie_mensal(
        Consulta.objects.all(), "criada_em"
    )
    cadastros_labels, cadastros_valores = _serie_mensal(
        Paciente.objects.all(), "criado_em"
    )

    mes_maior_cadastro, quantidade_maior_cadastro = _mes_com_maior_total(
        cadastros_labels, cadastros_valores
    )
    mes_maior_consulta, quantidade_maior_consulta = _mes_com_maior_total(
        consultas_labels, consultas_valores
    )

    paciente_mais_visitado = (
        Paciente.objects
        .annotate(total_visitas=Count("prescricoes"))
        .filter(total_visitas__gt=0)
        .order_by("-total_visitas", "nome")
        .first()
    )

    # Indicadores clínicos: consideram somente consultas definitivas.
    consultas_com_lesao = Consulta.objects.filter(
        status="DEFINITIVA",
        lesoes__isnull=False,
        paciente__isnull=False,
    )

    lesoes_qs = (
        LesaoAtendimento.objects
        .filter(ativo=True, consultas__status="DEFINITIVA")
        .annotate(total=Count("consultas__paciente", distinct=True))
        .order_by("-total", "nome")
    )

    lesoes_labels = [item.nome for item in lesoes_qs]
    lesoes_valores = [item.total for item in lesoes_qs]
    total_registros_lesoes = sum(lesoes_valores)
    lesoes_percentuais = [
        round((valor / total_registros_lesoes) * 100, 1)
        if total_registros_lesoes else 0
        for valor in lesoes_valores
    ]

    # Para cada tipo de lesão, compara consultas com e sem diabetes.
    lesoes_diabetes_labels = []
    lesoes_diabetes_sim = []
    lesoes_diabetes_nao = []
    for lesao in lesoes_qs:
        consultas_lesao = Consulta.objects.filter(
            status="DEFINITIVA",
            lesoes=lesao,
        )
        lesoes_diabetes_labels.append(lesao.nome)
        lesoes_diabetes_sim.append(
            consultas_lesao.filter(paciente__diabetes=True).values("paciente_id").distinct().count()
        )
        lesoes_diabetes_nao.append(
            consultas_lesao.filter(paciente__diabetes=False).values("paciente_id").distinct().count()
        )

    # Indicadores de comorbidade contam pessoas únicas, não consultas.
    total_consultas_com_lesao = (
        consultas_com_lesao.values("paciente_id").distinct().count()
    )
    total_com_diabetes = (
        consultas_com_lesao.filter(paciente__diabetes=True)
        .values("paciente_id").distinct().count()
    )
    total_sem_diabetes = (
        consultas_com_lesao.filter(paciente__diabetes=False)
        .values("paciente_id").distinct().count()
    )

    origem_qs = (
        Paciente.objects
        .values("origem")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    origem_labels = [
        item["origem"] or "Não informado"
        for item in origem_qs
    ]
    origem_valores = [item["total"] for item in origem_qs]

    ultimos_agendamentos = (
        AgendaConsulta.objects
        .select_related("paciente")
        .order_by("-data", "-hora")[:10]
    )

    return render(
        request,
        "gestao/painel.html",
        {
            "total_pacientes": total_pacientes,
            "total_pacientes_com_diabetes": total_pacientes_com_diabetes,
            "total_pacientes_com_hipertensao": total_pacientes_com_hipertensao,
            "total_consultas": total_consultas,
            "total_prescricoes": total_prescricoes,
            "total_consultas_mes": total_consultas_mes,
            "total_cadastros_mes": total_cadastros_mes,
            "total_agendamentos": total_agendamentos,
            "total_canceladas": total_canceladas,
            "mes_maior_cadastro": mes_maior_cadastro,
            "quantidade_maior_cadastro": quantidade_maior_cadastro,
            "mes_maior_consulta": mes_maior_consulta,
            "quantidade_maior_consulta": quantidade_maior_consulta,
            "paciente_mais_visitado": paciente_mais_visitado,
            "meses_labels": json.dumps(consultas_labels),
            "meses_valores": json.dumps(consultas_valores),
            "cadastros_labels": json.dumps(cadastros_labels),
            "cadastros_valores": json.dumps(cadastros_valores),
            "origem_labels": json.dumps(origem_labels),
            "origem_valores": json.dumps(origem_valores),
            "lesoes_labels": json.dumps(lesoes_labels),
            "lesoes_valores": json.dumps(lesoes_valores),
            "lesoes_percentuais": json.dumps(lesoes_percentuais),
            "lesoes_diabetes_labels": json.dumps(lesoes_diabetes_labels),
            "lesoes_diabetes_sim": json.dumps(lesoes_diabetes_sim),
            "lesoes_diabetes_nao": json.dumps(lesoes_diabetes_nao),
            "total_consultas_com_lesao": total_consultas_com_lesao,
            "total_com_diabetes": total_com_diabetes,
            "total_sem_diabetes": total_sem_diabetes,
            "ultimos_agendamentos": ultimos_agendamentos,
        },
    )
