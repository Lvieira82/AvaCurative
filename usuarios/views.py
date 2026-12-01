from django.shortcuts import render
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User


def login_view(request):

    erro = None

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user:
            login(request, user)
            return redirect('home')

        erro = 'Usuário ou senha inválidos.'

    return render(
        request,
        'usuarios/login.html',
        {
            'erro': erro
        }
    )


def logout_view(request):

    logout(request)

    return redirect('login')


def cadastro_usuario(request):

    erro = None

    if request.method == 'POST':

        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            erro = 'Usuário já existe.'

        else:
            User.objects.create_user(
                username=username,
                email=email,
                password=password
            )

            return redirect('login')

    return render(
        request,
        'usuarios/cadastro.html',
        {
            'erro': erro
        }
    )

from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404


def _pode_gerenciar_usuarios(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


@login_required
@user_passes_test(_pode_gerenciar_usuarios)
def lista_usuarios(request):
    termo = request.GET.get("q", "").strip()
    usuarios = User.objects.all().order_by("username")
    if termo:
        from django.db.models import Q
        usuarios = usuarios.filter(
            Q(username__icontains=termo) | Q(email__icontains=termo)
            | Q(first_name__icontains=termo) | Q(last_name__icontains=termo)
        )
    return render(request, "usuarios/lista.html", {"usuarios": usuarios, "termo": termo})


@login_required
@user_passes_test(_pode_gerenciar_usuarios)
def editar_usuario(request, id):
    usuario = get_object_or_404(User, id=id)
    if request.method == "POST":
        usuario.username = request.POST.get("username", "").strip()
        usuario.email = request.POST.get("email", "").strip()
        usuario.first_name = request.POST.get("first_name", "").strip()
        usuario.last_name = request.POST.get("last_name", "").strip()
        usuario.is_active = request.POST.get("is_active") == "on"
        usuario.is_staff = request.POST.get("is_staff") == "on"
        senha = request.POST.get("password", "")
        erro = None
        if not usuario.username or not usuario.email:
            erro = "Usuário e e-mail são obrigatórios."
        elif User.objects.exclude(pk=usuario.pk).filter(username__iexact=usuario.username).exists():
            erro = "Nome de usuário já utilizado."
        elif senha:
            try:
                validate_password(senha, usuario)
            except ValidationError as exc:
                erro = " ".join(exc.messages)
        if erro:
            messages.error(request, erro)
        else:
            if senha:
                usuario.set_password(senha)
            usuario.save()
            messages.success(request, "Usuário atualizado.")
            return redirect("lista_usuarios")
    return render(request, "usuarios/editar.html", {"usuario": usuario})


@login_required
@user_passes_test(_pode_gerenciar_usuarios)
def novo_usuario(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        senha = request.POST.get("password", "")
        if not username or not email or not senha:
            messages.error(request, "Preencha usuário, e-mail e senha.")
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, "Nome de usuário já cadastrado.")
        else:
            try:
                usuario = User(
                    username=username, email=email,
                    first_name=request.POST.get("first_name", "").strip(),
                    last_name=request.POST.get("last_name", "").strip(),
                    is_active=request.POST.get("is_active") == "on",
                    is_staff=request.POST.get("is_staff") == "on",
                )
                validate_password(senha, usuario)
                usuario.set_password(senha)
                usuario.save()
                messages.success(request, "Usuário criado.")
                return redirect("lista_usuarios")
            except ValidationError as exc:
                messages.error(request, " ".join(exc.messages))
    return render(request, "usuarios/novo.html")
