from django.conf import settings
from django.core.mail import send_mail
from .models import Emprestimo, SolicitacaoContribuicao

def notificar_emprestimo(emprestimo: Emprestimo) -> None:
    titulo = emprestimo.exemplar.obra.titulo
    codigo = emprestimo.exemplar.codigo_tombamento

    if not emprestimo.usuario.email:
        return
    if emprestimo.status == Emprestimo.Status.APROVADO:
        assunto = 'Empréstimo aprovado!'
        mensagem = f'Seu empréstimo do livro "{titulo}" (exemplar {codigo}) foi aprovado! :)'
    elif emprestimo.status == Emprestimo.Status.RECUSADO:
        assunto = 'Empréstimo recusado!'
        mensagem = f'Seu empréstimo do livro "{titulo}" (exemplar {codigo}) foi recusado! :('

        if emprestimo.observacao_admin:
            mensagem += f'\nMotivo: {emprestimo.observacao_admin}'
    else: 
        return
    send_mail(
        subject=assunto,
        message=mensagem,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[emprestimo.usuario.email],
        fail_silently=True,
    )

def notificar_contribuicao(contribuicao: SolicitacaoContribuicao) -> None:
    titulo = contribuicao.titulo

    if not contribuicao.contribuinte.email:
        return
    if contribuicao.status == SolicitacaoContribuicao.Status.APROVADA:
        assunto = 'Contribuição aprovada!'
        mensagem = f'Sua contribuição do livro "{titulo}" foi aprovada! :)'
    elif contribuicao.status == SolicitacaoContribuicao.Status.RECUSADA:
        assunto = 'Contribuição recusada!'
        mensagem = f'Sua contribuição do livro "{titulo}" foi recusada! :('
        if contribuicao.observacao_admin:
            mensagem += f'\nMotivo: {contribuicao.observacao_admin}'
    else:
        return
    send_mail(
        subject=assunto,
        message=mensagem,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[contribuicao.contribuinte.email],
        fail_silently=True,
    )

def notificar_lembrete_prazo(emprestimo: Emprestimo) -> bool:
    if not emprestimo.usuario.email or emprestimo.status != Emprestimo.Status.EM_ANDAMENTO:
        return False

    titulo = emprestimo.exemplar.obra.titulo
    codigo = emprestimo.exemplar.codigo_tombamento
    prazo = emprestimo.data_prevista_devolucao.strftime('%d/%m/%Y')

    if emprestimo.esta_atrasado:
        assunto = f'Empréstimo atrasado: {titulo}'
        mensagem = f'O prazo de devolução de "{titulo}" (exemplar {codigo}) venceu em {prazo}. Por favor, devolva no CIN.'
    else:
        assunto = f'Lembrete de devolução: {titulo}'
        mensagem = f'O prazo de devolução de "{titulo}" (exemplar {codigo}) está próximo: {prazo}. Se precisar de mais tempo, renove em Meus Empréstimos!'

    send_mail(
        subject=assunto,
        message=mensagem,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[emprestimo.usuario.email],
        fail_silently=True,
    )
    return True