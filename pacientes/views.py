from django.shortcuts import render
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Paciente
from .forms import PacienteForm
from django.http import JsonResponse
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
            if request.POST.get('acao') == 'salvar_consultar':
                consulta = Consulta.objects.create(
                    paciente=paciente,
                    status="RASCUNHO",
                    descricao="",
                )
                return redirect('editar_consulta', id=consulta.id)
            return redirect('home')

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

    return render(
        request,
        "pacientes/buscar.html"
    )
    
@login_required
def autocomplete_pacientes(request):

    termo = request.GET.get("q", "")

    pacientes = (
        Paciente.objects
        .filter(nome__icontains=termo)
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
            paciente = form.save()
            from django.contrib import messages
            messages.success(request, "Cadastro do paciente atualizado.")
            if request.POST.get('acao') == 'salvar_consultar':
                consulta = Consulta.objects.create(
                    paciente=paciente,
                    status="RASCUNHO",
                    descricao="",
                )
                return redirect('editar_consulta', id=consulta.id)
            return redirect("arquivo_paciente", id=paciente.id)
    else:
        form = PacienteForm(instance=paciente)
    return render(request, "pacientes/form_paciente.html", {"form": form, "paciente": paciente, "edicao": True})
