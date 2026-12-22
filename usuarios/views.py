from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import CadastroUsuarioForm


def cadastro(request):
    """Cadastra um novo estudante/leitor e inicia sua sessão."""
    if request.user.is_authenticated:
        return redirect('acervo:catalogo')

    if request.method == 'POST':
        form = CadastroUsuarioForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(request, f'Bem-vindo(a), {usuario.nome_exibicao}! Conta criada com sucesso.')
            return redirect('acervo:catalogo')
    else:
        form = CadastroUsuarioForm()

    return render(request, 'usuarios/cadastro.html', {'form': form})
