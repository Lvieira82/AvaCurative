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

    total_pacientes = Paciente.objects.filter(ativo=True).count()

    # Distribuição etária dos pacientes ativos, calculada pela idade completa.
    faixas_etarias_labels = ["0 a 19", "20 a 29", "30 a 39", "40 a 49", "50 a 59", "60+"]
    faixas_etarias_valores = [0, 0, 0, 0, 0, 0]
    for nascimento in Paciente.objects.filter(ativo=True).values_list("data_nascimento", flat=True):
        idade = hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))
        if idade <= 19:
            faixas_etarias_valores[0] += 1
        elif idade <= 29:
            faixas_etarias_valores[1] += 1
        elif idade <= 39:
            faixas_etarias_valores[2] += 1
        elif idade <= 49:
            faixas_etarias_valores[3] += 1
        elif idade <= 59:
            faixas_etarias_valores[4] += 1
        else:
            faixas_etarias_valores[5] += 1
    total_consultas = Consulta.objects.count()
    total_prescricoes = Prescricao.objects.count()

    total_consultas_mes = Consulta.objects.filter(
        criada_em__year=hoje.year,
        criada_em__month=hoje.month,
    ).count()

    total_cadastros_mes = Paciente.objects.filter(
        ativo=True,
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

    # Indicadores clínicos consolidados por paciente, não por consulta.
    pacientes_com_lesao = Paciente.objects.filter(lesoes__isnull=False).distinct()
    lesoes_qs = (
        LesaoAtendimento.objects
        .filter(ativo=True, pacientes__ativo=True)
        .annotate(total=Count("pacientes", distinct=True))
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

    lesoes_diabetes_labels = []
    lesoes_diabetes_sim = []
    lesoes_diabetes_nao = []
    for lesao in lesoes_qs:
        pacientes_lesao = Paciente.objects.filter(ativo=True, lesoes=lesao)
        lesoes_diabetes_labels.append(lesao.nome)
        lesoes_diabetes_sim.append(pacientes_lesao.filter(diabetes=True).distinct().count())
        lesoes_diabetes_nao.append(pacientes_lesao.filter(diabetes=False).distinct().count())

    total_consultas_com_lesao = pacientes_com_lesao.count()
    total_com_diabetes = pacientes_com_lesao.filter(diabetes=True).distinct().count()
    total_sem_diabetes = pacientes_com_lesao.filter(diabetes=False).distinct().count()
    total_diabeticos = Paciente.objects.filter(diabetes=True, ativo=True).count()
    total_hipertensos = Paciente.objects.filter(hipertensao=True, ativo=True).count()

    origem_qs = (
        Paciente.objects
        .filter(ativo=True)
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
            "faixas_etarias_labels": json.dumps(faixas_etarias_labels),
            "faixas_etarias_valores": json.dumps(faixas_etarias_valores),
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
            "total_diabeticos": total_diabeticos,
            "total_hipertensos": total_hipertensos,
            "ultimos_agendamentos": ultimos_agendamentos,
        },
    )
