from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    assuntos_interesse = models.ManyToManyField(
        'acervo.Assunto',
        blank=True,
        related_name='usuarios_interessados',
        verbose_name='Assuntos de interesse',
    )
    class Curso(models.TextChoices):
        CIENCIA_INFORMACAO = 'CI', 'Ciência da Informação'
        ARQUIVOLOGIA = 'ARQ', 'Arquivologia'
        BIBLIOTECONOMIA = 'BIB', 'Biblioteconomia'
        CIENCIA_DADOS = 'CD', 'Ciência de Dados'
        OUTRO = 'OUTRO', 'Outro curso / comunidade'

    curso = models.CharField(
        max_length=10,
        choices=Curso.choices,
        blank=True,
        verbose_name='Curso',
    )
    matricula = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Matrícula UFSC',
    )
    telefone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Telefone / WhatsApp',
    )

    class Meta:
        verbose_name = 'Usuário'
        verbose_name_plural = 'Usuários'

    @property
    def nome_exibicao(self) -> str:
        """Retorna o nome completo quando preenchido, ou o username."""
        return self.get_full_name().strip() or self.username

    def __str__(self) -> str:
        return self.nome_exibicao
