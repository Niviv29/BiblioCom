from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Assunto, Emprestimo, Exemplar, Obra
from .forms import ObraForm

STATUS_ATIVOS_SOLICITACAO = (
    Emprestimo.Status.SOLICITADO,
    Emprestimo.Status.APROVADO,
    Emprestimo.Status.EM_ANDAMENTO,
)

LIMITE_EMPRESTIMOS_ATIVOS = 2

def gestor_required(view_func):
    """Restringe o acesso a usuários autenticados com permissão de gestão (is_staff)."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied('Acesso restrito à gestão da biblioteca.')
        return view_func(request, *args, **kwargs)

    return _wrapped


def catalogo(request):
    """Lista e pesquisa obras do acervo com contagem de exemplares disponíveis."""
    query = request.GET.get('q', '').strip()
    assunto_slug = request.GET.get('assunto', '').strip()
    apenas_disponiveis = request.GET.get('disponiveis') == '1'

    obras = (
        Obra.objects.prefetch_related('assuntos')
        .annotate(
            qtd_total=Count('exemplares', distinct=True),
            qtd_disponiveis=Count(
                'exemplares',
                filter=Q(exemplares__status=Exemplar.Status.DISPONIVEL),
                distinct=True,
            ),
        )
        .order_by('titulo')
    )

    if query:
        obras = obras.filter(
            Q(titulo__icontains=query)
            | Q(subtitulo__icontains=query)
            | Q(autor__icontains=query)
            | Q(isbn__icontains=query)
            | Q(assuntos__nome__icontains=query)
        ).distinct()

    if assunto_slug:
        obras = obras.filter(assuntos__slug=assunto_slug)

    if apenas_disponiveis:
        obras = obras.filter(qtd_disponiveis__gt=0)

    assuntos = Assunto.objects.all()

    return render(
        request,
        'acervo/catalogo.html',
        {
            'obras': obras,
            'assuntos': assuntos,
            'query': query,
            'assunto_selecionado': assunto_slug,
            'apenas_disponiveis': apenas_disponiveis,
        },
    )


def obra_detalhe(request, pk: int):
    """Exibe os metadados bibliográficos de uma obra e seus exemplares físicos."""
    obra = get_object_or_404(
        Obra.objects.prefetch_related('assuntos', 'exemplares__doador'),
        pk=pk,
    )
    possui_pedido_ativo = False
    if request.user.is_authenticated:
        possui_pedido_ativo = Emprestimo.objects.filter(
            usuario=request.user,
            exemplar__obra=obra,
            status__in=STATUS_ATIVOS_SOLICITACAO,
        ).exists()

    return render(
        request,
        'acervo/obra_detalhe.html',
        {
            'obra': obra,
            'exemplares': obra.exemplares.all(),
            'possui_pedido_ativo': possui_pedido_ativo,
        },
    )


@login_required
@require_POST
def solicitar_emprestimo(request, exemplar_id: int):
    """Registra uma solicitação de empréstimo para posterior aprovação da gestão."""
    exemplar = get_object_or_404(Exemplar.objects.select_related('obra'), pk=exemplar_id)

    if not exemplar.esta_disponivel:
        messages.error(request, 'Este exemplar não está disponível no momento.')
        return redirect('acervo:obra_detalhe', pk=exemplar.obra_id)

    ja_solicitado = Emprestimo.objects.filter(
        usuario=request.user,
        exemplar__obra=exemplar.obra,
        status__in=STATUS_ATIVOS_SOLICITACAO,
    ).exists()
    if ja_solicitado:
        messages.warning(
            request,
            'Você já possui uma solicitação ou empréstimo ativo para esta obra.',
        )
        return redirect('acervo:obra_detalhe', pk=exemplar.obra_id)

    observacao = request.POST.get('observacao_usuario', '').strip()

    emprestimos_ativos = Emprestimo.objects.filter(
        usuario=request.user,
        status__in=STATUS_ATIVOS_SOLICITACAO,
    ).count()
    if emprestimos_ativos >= LIMITE_EMPRESTIMOS_ATIVOS:
        messages.warning(
            request,
            f'Você atingiu o limite de {LIMITE_EMPRESTIMOS_ATIVOS} empréstimos ativos simultâneos.'
        )
        return redirect('acervo:meus_emprestimos')

    Emprestimo.objects.create(
        exemplar=exemplar,
        usuario=request.user,
        observacao_usuario=observacao,
    )
    messages.success(
        request,
        f'Solicitação enviada para o exemplar {exemplar.codigo_tombamento}! Aguarde a aprovação da gestão.',
    )
    return redirect('acervo:meus_emprestimos')


@login_required
def meus_emprestimos(request):
    """Lista as solicitações, reservas e empréstimos do usuário autenticado."""
    emprestimos = (
        Emprestimo.objects.filter(usuario=request.user)
        .select_related('exemplar__obra', 'responsavel_aprovacao')
    )
    return render(request, 'acervo/meus_emprestimos.html', {'emprestimos': emprestimos})


@login_required
@require_POST
def cancelar_emprestimo(request, emprestimo_id: int):
    """Permite ao próprio usuário cancelar uma solicitação pendente ou reserva aprovada."""
    emprestimo = get_object_or_404(Emprestimo, pk=emprestimo_id, usuario=request.user)
    try:
        emprestimo.cancelar()
        messages.success(request, 'Solicitação cancelada.')
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('acervo:meus_emprestimos')

@login_required
@require_POST
def renovar_emprestimo(request, emprestimo_id: int):
    """Permite ao próprio usuário renovar um empréstimo em andamento e sem atraso."""
    emprestimo = get_object_or_404(Emprestimo, pk=emprestimo_id, usuario=request.user)
    try:
        emprestimo.renovar()
        messages.success(
            request,
            f'Empréstimo renovado! Nova devolução prevista: {emprestimo.data_prevista_devolucao:%d/%m/%Y}.',
        )
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('acervo:meus_emprestimos')

@gestor_required
def painel_gestao(request):
    """Painel operacional restrito à equipe gestora do acervo."""
    status_filtro = request.GET.get('status', '').strip()

    emprestimos = Emprestimo.objects.select_related(
        'exemplar__obra',
        'usuario',
        'responsavel_aprovacao',
    )
    if status_filtro:
        emprestimos = emprestimos.filter(status=status_filtro)

    resumo = {
        'solicitados': Emprestimo.objects.filter(status=Emprestimo.Status.SOLICITADO).count(),
        'aprovados': Emprestimo.objects.filter(status=Emprestimo.Status.APROVADO).count(),
        'em_andamento': Emprestimo.objects.filter(status=Emprestimo.Status.EM_ANDAMENTO).count(),
        'exemplares_disponiveis': Exemplar.objects.filter(status=Exemplar.Status.DISPONIVEL).count(),
        'total_obras': Obra.objects.count(),
    }

    return render(
        request,
        'acervo/painel_gestao.html',
        {
            'emprestimos': emprestimos,
            'resumo': resumo,
            'status_filtro': status_filtro,
            'status_choices': Emprestimo.Status.choices,
        },
    )


def _executar_transicao_gestao(request, emprestimo_id: int, acao, msg_sucesso: str):
    emprestimo = get_object_or_404(Emprestimo, pk=emprestimo_id)
    try:
        acao(emprestimo)
        messages.success(request, msg_sucesso)
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('acervo:painel_gestao')


@gestor_required
@require_POST
def aprovar_emprestimo(request, emprestimo_id: int):
    return _executar_transicao_gestao(
        request,
        emprestimo_id,
        lambda emp: emp.aprovar(request.user),
        'Solicitação aprovada e exemplar reservado para retirada.',
    )


@gestor_required
@require_POST
def recusar_emprestimo(request, emprestimo_id: int):
    motivo = request.POST.get('motivo', '').strip()
    return _executar_transicao_gestao(
        request,
        emprestimo_id,
        lambda emp: emp.recusar(request.user, motivo=motivo),
        'Solicitação recusada.',
    )


@gestor_required
@require_POST
def registrar_retirada(request, emprestimo_id: int):
    return _executar_transicao_gestao(
        request,
        emprestimo_id,
        lambda emp: emp.registrar_retirada(request.user),
        'Retirada física confirmada.',
    )


@gestor_required
@require_POST
def registrar_devolucao(request, emprestimo_id: int):
    return _executar_transicao_gestao(
        request,
        emprestimo_id,
        lambda emp: emp.registrar_devolucao(),
        'Devolução registrada e exemplar liberado no catálogo.',
    )

@gestor_required
def cadastrar_obra(request):
    if request.method == 'POST':
        form = ObraForm(request.POST)
        if form.is_valid():
            obra = form.save()
            messages.success(request, f'Obra "{obra.titulo}" cadastrada com sucesso!')
            return redirect('acervo:obra_detalhe', pk=obra.pk)
    else:
        form = ObraForm()
    return render(request, 'acervo/obra_form.html', {'form': form})