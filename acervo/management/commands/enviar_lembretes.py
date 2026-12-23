from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from acervo.models import Emprestimo
from acervo.notificacoes import notificar_lembrete_prazo


class Command(BaseCommand):
    help = 'Envia lembretes por e-mail para empréstimos atrasados ou próximos do vencimento.'

    def handle(self, *args, **options) -> None:
        limite = timezone.localdate() + timedelta(days=2)
        emprestimos = Emprestimo.objects.filter(
            status=Emprestimo.Status.EM_ANDAMENTO,
            data_prevista_devolucao__lte=limite,
        ).select_related('exemplar__obra', 'usuario')

        enviados = 0
        for emp in emprestimos:
            if notificar_lembrete_prazo(emp):
                enviados += 1

        self.stdout.write(self.style.SUCCESS(f'{enviados} lembrete(s) enviado(s).'))