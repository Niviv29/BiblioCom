from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import Assunto, Avaliacao, Emprestimo, Exemplar, Obra, SolicitacaoContribuicao


@admin.register(Assunto)
class AssuntoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'slug')
    search_fields = ('nome',)
    prepopulated_fields = {'slug': ('nome',)}


class ExemplarInline(admin.TabularInline):
    model = Exemplar
    extra = 1
    fields = ('codigo_tombamento', 'doador', 'doador_nome_avulso', 'estado_conservacao', 'status', 'localizacao')
    autocomplete_fields = ('doador',)


@admin.register(Obra)
class ObraAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'autor', 'ano_publicacao', 'total_exemplares', 'exemplares_disponiveis')
    list_filter = ('idioma', 'ano_publicacao', 'assuntos')
    search_fields = ('titulo', 'subtitulo', 'autor', 'isbn', 'assuntos__nome')
    filter_horizontal = ('assuntos',)
    inlines = (ExemplarInline,)


@admin.register(Exemplar)
class ExemplarAdmin(admin.ModelAdmin):
    list_display = ('codigo_tombamento', 'obra', 'tipo_disponibilizacao', 'status', 'estado_conservacao', 'localizacao')
    list_filter = ('status', 'tipo_disponibilizacao', 'estado_conservacao', 'localizacao')
    search_fields = ('codigo_tombamento', 'obra__titulo', 'obra__autor', 'doador__username')
    autocomplete_fields = ('obra', 'doador')


@admin.register(Emprestimo)
class EmprestimoAdmin(admin.ModelAdmin):
    list_display = (
        'exemplar',
        'usuario',
        'status',
        'solicitado_em',
        'data_prevista_devolucao',
        'esta_atrasado_flag',
    )
    list_filter = ('status', 'solicitado_em', 'data_prevista_devolucao')
    search_fields = (
        'exemplar__codigo_tombamento',
        'exemplar__obra__titulo',
        'usuario__username',
        'usuario__first_name',
        'usuario__matricula',
    )
    autocomplete_fields = ('exemplar', 'usuario', 'responsavel_aprovacao')
    readonly_fields = ('solicitado_em', 'aprovado_em', 'retirado_em', 'devolvido_em')
    actions = (
        'aprovar_selecionados',
        'registrar_retirada_selecionados',
        'registrar_devolucao_selecionados',
        'recusar_selecionados',
    )

    @admin.display(boolean=True, description='Atrasado?')
    def esta_atrasado_flag(self, obj: Emprestimo) -> bool:
        return obj.esta_atrasado

    def _executar_acao_lote(self, request, queryset, fn, msg_sucesso: str) -> None:
        sucesso = 0
        for emprestimo in queryset:
            try:
                fn(emprestimo)
                sucesso += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f'Erro no empréstimo #{emprestimo.pk}: {"; ".join(exc.messages)}',
                    level=messages.ERROR,
                )
        if sucesso:
            self.message_user(request, msg_sucesso.format(qtd=sucesso), level=messages.SUCCESS)

    @admin.action(description='Aprovar solicitações selecionadas')
    def aprovar_selecionados(self, request, queryset) -> None:
        self._executar_acao_lote(
            request,
            queryset,
            lambda emp: emp.aprovar(request.user),
            '{qtd} solicitação(ões) aprovada(s) e reservada(s).',
        )

    @admin.action(description='Confirmar retirada física')
    def registrar_retirada_selecionados(self, request, queryset) -> None:
        self._executar_acao_lote(
            request,
            queryset,
            lambda emp: emp.registrar_retirada(request.user),
            '{qtd} retirada(s) registrada(s).',
        )

    @admin.action(description='Confirmar devolução')
    def registrar_devolucao_selecionados(self, request, queryset) -> None:
        self._executar_acao_lote(
            request,
            queryset,
            lambda emp: emp.registrar_devolucao(),
            '{qtd} devolução(ões) registrada(s).',
        )

    @admin.action(description='Recusar solicitações selecionadas')
    def recusar_selecionados(self, request, queryset) -> None:
        self._executar_acao_lote(
            request,
            queryset,
            lambda emp: emp.recusar(request.user),
            '{qtd} solicitação(ões) recusada(s).',
        )


@admin.register(SolicitacaoContribuicao)
class SolicitacaoContribuicaoAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'autor', 'contribuinte', 'tipo_contribuicao', 'status', 'criada_em')
    list_filter = ('status', 'tipo_contribuicao', 'estado_conservacao', 'criada_em')
    search_fields = ('titulo', 'autor', 'isbn', 'contribuinte__username', 'contribuinte__first_name')
    filter_horizontal = ('assuntos',)
    readonly_fields = ('criada_em', 'analisada_em', 'recebida_em', 'exemplar_gerado')


@admin.register(Avaliacao)
class AvaliacaoAdmin(admin.ModelAdmin):
    list_display = ('obra', 'usuario', 'nota', 'criada_em')
    list_filter = ('nota', 'criada_em')
    search_fields = ('obra__titulo', 'usuario__username', 'comentario')
    autocomplete_fields = ('obra', 'usuario')
    readonly_fields = ('criada_em',)
