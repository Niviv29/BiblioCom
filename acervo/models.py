from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from django.utils.text import slugify


PRAZO_PADRAO_DIAS = 14


class Assunto(models.Model):
    """Descritor temático ou palavra-chave para indexação das obras."""

    nome = models.CharField(max_length=100, unique=True, verbose_name='Nome')
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        ordering = ['nome']
        verbose_name = 'Assunto'
        verbose_name_plural = 'Assuntos'

    def save(self, *args, **kwargs) -> None:
        if not self.slug:
            self.slug = slugify(self.nome)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.nome


class Obra(models.Model):
    """Registro bibliográfico abstrato de um livro ou material do acervo."""

    titulo = models.CharField(max_length=255, verbose_name='Título')
    subtitulo = models.CharField(max_length=255, blank=True, verbose_name='Subtítulo')
    autor = models.CharField(max_length=255, verbose_name='Autor(es)')
    editora = models.CharField(max_length=150, blank=True, verbose_name='Editora')
    ano_publicacao = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name='Ano de publicação',
    )
    edicao = models.CharField(max_length=50, blank=True, verbose_name='Edição')
    isbn = models.CharField(max_length=20, blank=True, db_index=True, verbose_name='ISBN')
    idioma = models.CharField(max_length=50, default='Português', verbose_name='Idioma')
    sinopse = models.TextField(blank=True, verbose_name='Sinopse / Resumo')
    assuntos = models.ManyToManyField(
        Assunto,
        blank=True,
        related_name='obras',
        verbose_name='Assuntos',
    )
    criado_em = models.DateTimeField(auto_now_add=True, verbose_name='Criado em')
    atualizado_em = models.DateTimeField(auto_now=True, verbose_name='Atualizado em')

    class Meta:
        ordering = ['titulo']
        verbose_name = 'Obra'
        verbose_name_plural = 'Obras'

    @property
    def total_exemplares(self) -> int:
        return self.exemplares.count()

    @property
    def exemplares_disponiveis(self) -> int:
        return self.exemplares.filter(status=Exemplar.Status.DISPONIVEL).count()

    def __str__(self) -> str:
        return f'{self.titulo} — {self.autor}'


class Exemplar(models.Model):
    """Cópia física individual vinculada a uma Obra do acervo comunitário."""

    class Status(models.TextChoices):
        DISPONIVEL = 'DISPONIVEL', 'Disponível'
        RESERVADO = 'RESERVADO', 'Reservado (aguardando retirada)'
        EMPRESTADO = 'EMPRESTADO', 'Emprestado'
        INDISPONIVEL = 'INDISPONIVEL', 'Indisponível'

    class EstadoConservacao(models.TextChoices):
        OTIMO = 'OTIMO', 'Ótimo'
        BOM = 'BOM', 'Bom'
        REGULAR = 'REGULAR', 'Regular'
        DANIFICADO = 'DANIFICADO', 'Com avarias'

    obra = models.ForeignKey(
        Obra,
        on_delete=models.PROTECT,
        related_name='exemplares',
        verbose_name='Obra',
    )
    codigo_tombamento = models.CharField(
        max_length=40,
        unique=True,
        verbose_name='Código do exemplar',
        help_text='Identificação única da cópia física (ex.: CIN-0001).',
    )
    doador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='exemplares_doados',
        verbose_name='Doador (usuário)',
    )
    doador_nome_avulso = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='Nome do doador (sem conta)',
    )
    localizacao = models.CharField(
        max_length=100,
        blank=True,
        default='Acervo CIN',
        verbose_name='Localização física',
    )
    estado_conservacao = models.CharField(
        max_length=20,
        choices=EstadoConservacao.choices,
        default=EstadoConservacao.BOM,
        verbose_name='Estado de conservação',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DISPONIVEL,
        db_index=True,
        verbose_name='Situação',
    )
    observacoes = models.TextField(blank=True, verbose_name='Observações')
    cadastrado_em = models.DateTimeField(auto_now_add=True, verbose_name='Cadastrado em')

    class Meta:
        ordering = ['codigo_tombamento']
        verbose_name = 'Exemplar'
        verbose_name_plural = 'Exemplares'

    @property
    def esta_disponivel(self) -> bool:
        return self.status == self.Status.DISPONIVEL

    def __str__(self) -> str:
        return f'{self.codigo_tombamento} — {self.obra.titulo}'


class Emprestimo(models.Model):
    """Movimentação de solicitação, aprovação, retirada e devolução de um exemplar."""

    class Status(models.TextChoices):
        SOLICITADO = 'SOLICITADO', 'Solicitado (aguardando aprovação)'
        APROVADO = 'APROVADO', 'Aprovado (aguardando retirada)'
        EM_ANDAMENTO = 'EM_ANDAMENTO', 'Em andamento (retirado)'
        DEVOLVIDO = 'DEVOLVIDO', 'Devolvido'
        RECUSADO = 'RECUSADO', 'Recusado'
        CANCELADO = 'CANCELADO', 'Cancelado'

    exemplar = models.ForeignKey(
        Exemplar,
        on_delete=models.PROTECT,
        related_name='emprestimos',
        verbose_name='Exemplar',
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='emprestimos',
        verbose_name='Solicitante',
    )
    responsavel_aprovacao = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='emprestimos_gerenciados',
        verbose_name='Responsável pela aprovação',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SOLICITADO,
        db_index=True,
        verbose_name='Situação',
    )
    solicitado_em = models.DateTimeField(auto_now_add=True, verbose_name='Solicitado em')
    aprovado_em = models.DateTimeField(null=True, blank=True, verbose_name='Aprovado em')
    retirado_em = models.DateTimeField(null=True, blank=True, verbose_name='Retirado em')
    data_prevista_devolucao = models.DateField(
        null=True,
        blank=True,
        verbose_name='Devolução prevista',
    )
    devolvido_em = models.DateTimeField(null=True, blank=True, verbose_name='Devolvido em')
    observacao_usuario = models.TextField(blank=True, verbose_name='Observação do solicitante')
    observacao_admin = models.TextField(blank=True, verbose_name='Observação da gestão')

    class Meta:
        ordering = ['-solicitado_em']
        verbose_name = 'Empréstimo'
        verbose_name_plural = 'Empréstimos'

    @property
    def esta_atrasado(self) -> bool:
        return (
            self.status == self.Status.EM_ANDAMENTO
            and self.data_prevista_devolucao is not None
            and timezone.localdate() > self.data_prevista_devolucao
        )

    @transaction.atomic
    def aprovar(self, responsavel) -> None:
        """Aprova a solicitação e reserva o exemplar físico para retirada."""
        exemplar = Exemplar.objects.select_for_update().get(pk=self.exemplar_id)
        if self.status != self.Status.SOLICITADO:
            raise ValidationError('Apenas solicitações pendentes podem ser aprovadas.')
        if exemplar.status != Exemplar.Status.DISPONIVEL:
            raise ValidationError('Este exemplar não está mais disponível para reserva.')

        self.status = self.Status.APROVADO
        self.responsavel_aprovacao = responsavel
        self.aprovado_em = timezone.now()
        self.save(update_fields=['status', 'responsavel_aprovacao', 'aprovado_em'])

        exemplar.status = Exemplar.Status.RESERVADO
        exemplar.save(update_fields=['status'])

    @transaction.atomic
    def registrar_retirada(self, responsavel, prazo_dias: int = PRAZO_PADRAO_DIAS) -> None:
        """Confirma que o solicitante retirou o livro fisicamente."""
        exemplar = Exemplar.objects.select_for_update().get(pk=self.exemplar_id)
        if self.status != self.Status.APROVADO:
            raise ValidationError('O empréstimo precisa estar aprovado antes da retirada.')

        agora = timezone.now()
        self.status = self.Status.EM_ANDAMENTO
        self.responsavel_aprovacao = self.responsavel_aprovacao or responsavel
        self.retirado_em = agora
        self.data_prevista_devolucao = timezone.localdate(agora) + timedelta(days=prazo_dias)
        self.save(
            update_fields=[
                'status',
                'responsavel_aprovacao',
                'retirado_em',
                'data_prevista_devolucao',
            ]
        )

        exemplar.status = Exemplar.Status.EMPRESTADO
        exemplar.save(update_fields=['status'])

    @transaction.atomic
    def registrar_devolucao(self) -> None:
        """Registra a devolução física e torna o exemplar disponível novamente."""
        exemplar = Exemplar.objects.select_for_update().get(pk=self.exemplar_id)
        if self.status != self.Status.EM_ANDAMENTO:
            raise ValidationError('Apenas empréstimos em andamento podem ser devolvidos.')

        self.status = self.Status.DEVOLVIDO
        self.devolvido_em = timezone.now()
        self.save(update_fields=['status', 'devolvido_em'])

        exemplar.status = Exemplar.Status.DISPONIVEL
        exemplar.save(update_fields=['status'])

    @transaction.atomic
    def recusar(self, responsavel, motivo: str = '') -> None:
        """Recusa uma solicitação pendente."""
        if self.status != self.Status.SOLICITADO:
            raise ValidationError('Apenas solicitações pendentes podem ser recusadas.')

        self.status = self.Status.RECUSADO
        self.responsavel_aprovacao = responsavel
        if motivo:
            self.observacao_admin = motivo
        self.save(update_fields=['status', 'responsavel_aprovacao', 'observacao_admin'])

    @transaction.atomic
    def cancelar(self) -> None:
        """Cancela uma solicitação ou reserva antes da retirada."""
        exemplar = Exemplar.objects.select_for_update().get(pk=self.exemplar_id)
        if self.status not in (self.Status.SOLICITADO, self.Status.APROVADO):
            raise ValidationError('Este empréstimo não pode mais ser cancelado.')

        era_aprovado = self.status == self.Status.APROVADO
        self.status = self.Status.CANCELADO
        self.save(update_fields=['status'])

        if era_aprovado and exemplar.status == Exemplar.Status.RESERVADO:
            exemplar.status = Exemplar.Status.DISPONIVEL
            exemplar.save(update_fields=['status'])

    @transaction.atomic
    def renovar(self, dias: int = PRAZO_PADRAO_DIAS) -> None:
        if self.status != self.Status.EM_ANDAMENTO:
            raise ValidationError('Apenas empréstimos em andamento podem ser renovados')
        if self.esta_atrasado:
            raise ValidationError('Empréstimos atrasados não podem ser renovados')
        if self.data_prevista_devolucao is None:
            raise ValidationError('Data prevista de devolução não definida')

        self.data_prevista_devolucao += timedelta(days=dias)
        self.save(update_fields=['data_prevista_devolucao'])

    def __str__(self) -> str:
        return f'{self.exemplar.codigo_tombamento} → {self.usuario} ({self.get_status_display()})'
