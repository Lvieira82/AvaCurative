from django.shortcuts import render
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import Paciente
from .forms import PacienteForm
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
from consultas.models import (
    Consulta,
    Prescricao,
    FotoConsulta,
)

@login_required
def home(request):

    return render(
        request,
        'home.html'
    )


@login_required
def cadastrar_paciente(request):

    if request.method == 'POST':
        form = PacienteForm(request.POST)

        if form.is_valid():
            paciente = form.save()
            messages.success(request, "Paciente cadastrado com sucesso.")

            if request.POST.get("acao") == "salvar_consultar":
                return redirect("nova_consulta", paciente_id=paciente.id)

            return redirect("home")
        else:
            messages.error(
                request,
                "Não foi possível salvar. Confira os campos destacados e corrija os erros informados."
            )

    else:
        form = PacienteForm()

    return render(
        request,
        'pacientes/form_paciente.html',
        {
            'form': form
        }
    )


@login_required
def buscar_paciente(request):
    """
    Lista pacientes sem alterar os registros:
    - padrão: ordem alfabética, 15 por página;
    - recentes/antigos: 10 registros por solicitação;
    - pesquisa: resultados por nome, em ordem alfabética.
    """
    termo = request.GET.get("q", "").strip()
    modo = request.GET.get("modo", "alfabetica")

    pacientes = Paciente.objects.filter(ativo=True)

    if termo:
        pacientes = pacientes.filter(nome__icontains=termo)

    if modo == "recentes":
        pacientes = pacientes.order_by("-criado_em", "-id")[:10]
        pagina = None
        total_pacientes = pacientes.count()
    elif modo == "antigos":
        pacientes = pacientes.order_by("criado_em", "id")[:10]
        pagina = None
        total_pacientes = pacientes.count()
    else:
        pacientes = pacientes.order_by("nome", "id")
        paginator = Paginator(pacientes, 15)
        pagina = paginator.get_page(request.GET.get("page"))
        pacientes = pagina.object_list
        total_pacientes = paginator.count
        modo = "alfabetica"

    return render(
        request,
        "pacientes/buscar.html",
        {
            "pacientes": pacientes,
            "pagina": pagina,
            "termo": termo,
            "modo": modo,
            "total_pacientes": total_pacientes,
        },
    )
    
@login_required
def autocomplete_pacientes(request):

    termo = request.GET.get("q", "")

    pacientes = (
        Paciente.objects
        .filter(ativo=True, nome__icontains=termo)
        .order_by("nome")[:10]
    )

    dados = []

    for paciente in pacientes:

        data_nascimento = ""

        if paciente.data_nascimento:
            data_nascimento = paciente.data_nascimento.strftime("%d/%m/%Y")

        dados.append({
            "id": paciente.id,
            "nome": paciente.nome,
            "data_nascimento": data_nascimento,
            "url": f"/paciente/{paciente.id}/arquivo/"
        })

    return JsonResponse(dados, safe=False)

@login_required
def arquivo_paciente(request, id):

    paciente = get_object_or_404(
        Paciente,
        id=id
    )

    consultas = (
        Consulta.objects
        .filter(paciente=paciente)
        .prefetch_related(
            "fotos",
            "prescricoes_consulta"
        )
        .order_by("-criada_em")
    )

    prescricoes = (
        Prescricao.objects
        .filter(paciente=paciente)
        .order_by("-criada_em")
    )

    fotos = (
        FotoConsulta.objects
        .filter(consulta__paciente=paciente)
        .select_related("consulta")
        .order_by("-enviada_em")
    )

    return render(
        request,
        "pacientes/arquivo.html",
        {
            "paciente": paciente,
            "consultas": consultas,
            "prescricoes": prescricoes,
            "fotos": fotos,
            "tem_consultas": consultas.exists(),
        }
    )

@login_required
def historico_consultas(request, id):

    paciente = get_object_or_404(
        Paciente,
        id=id
    )

    consultas = (
        Consulta.objects
        .filter(paciente=paciente)
        .order_by("-criada_em")
    )

    return render(
        request,
        "consultas/historico.html",
        {
            "paciente": paciente,
            "consultas": consultas,
        }
    )

@login_required
def editar_paciente(request, id):
    paciente = get_object_or_404(Paciente, id=id)
    if request.method == "POST":
        form = PacienteForm(request.POST, instance=paciente)
        if form.is_valid():
            form.save()
            from django.contrib import messages
            messages.success(request, "Cadastro do paciente atualizado.")
            return redirect("arquivo_paciente", id=paciente.id)
    else:
        form = PacienteForm(instance=paciente)
    return render(request, "pacientes/form_paciente.html", {"form": form, "paciente": paciente, "edicao": True})


@login_required
def alterar_status_paciente(request, id):
    if request.method != "POST":
        return redirect("arquivo_paciente", id=id)
    paciente = get_object_or_404(Paciente, id=id)
    acao = request.POST.get("acao")
    if acao == "inativar":
        paciente.ativo = False
        paciente.save(update_fields=["ativo"])
        messages.success(request, "Cadastro inativado. O histórico clínico foi preservado.")
    elif acao == "reativar":
        paciente.ativo = True
        paciente.save(update_fields=["ativo"])
        messages.success(request, "Cadastro reativado.")
    else:
        messages.error(request, "Ação inválida.")
    return redirect("arquivo_paciente", id=paciente.id)


@login_required
def excluir_paciente(request, id):
    paciente = get_object_or_404(Paciente, id=id)
    if request.method == "POST":
        if (request.POST.get("confirmacao", "").strip() != "EXCLUIR"
                or request.POST.get("nome_confirmado", "").strip().casefold() != paciente.nome.casefold()):
            messages.error(request, "Exclusão não realizada. Confirme o nome completo e digite EXCLUIR.")
            return redirect("arquivo_paciente", id=paciente.id)
        nome = paciente.nome
        with transaction.atomic():
            paciente.delete()
        messages.success(request, f'O cadastro de "{nome}" e seus registros vinculados foram excluídos definitivamente.')
        return redirect("buscar_paciente")
    return render(request, "pacientes/confirmar_exclusao.html", {"paciente": paciente})
