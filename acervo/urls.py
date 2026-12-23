from django.urls import path

from . import views

app_name = 'acervo'

urlpatterns = [
    path('', views.catalogo, name='catalogo'),
    path('obras/<int:pk>/', views.obra_detalhe, name='obra_detalhe'),
    path('exemplares/<int:exemplar_id>/solicitar/', views.solicitar_emprestimo, name='solicitar_emprestimo'),
    path('meus-emprestimos/', views.meus_emprestimos, name='meus_emprestimos'),
    path('emprestimos/<int:emprestimo_id>/cancelar/', views.cancelar_emprestimo, name='cancelar_emprestimo'),
    path('gestao/', views.painel_gestao, name='painel_gestao'),
    path('gestao/emprestimos/<int:emprestimo_id>/aprovar/', views.aprovar_emprestimo, name='aprovar_emprestimo'),
    path('gestao/emprestimos/<int:emprestimo_id>/recusar/', views.recusar_emprestimo, name='recusar_emprestimo'),
    path('gestao/emprestimos/<int:emprestimo_id>/retirar/', views.registrar_retirada, name='registrar_retirada'),
    path('gestao/emprestimos/<int:emprestimo_id>/devolver/', views.registrar_devolucao, name='registrar_devolucao'),
    path('gestao/obras/nova/', views.cadastrar_obra, name='cadastrar_obra'),
    path('emprestimos/<int:emprestimo_id>/renovar/', views.renovar_emprestimo, name='renovar_emprestimo'),
    path('contribuir/', views.solicitar_contribuicao, name='solicitar_contribuicao'),
    path('minhas-contribuicoes/', views.minhas_contribuicoes, name='minhas_contribuicoes'),
    path('contribuicoes/<int:contribuicao_id>/cancelar/', views.cancelar_contribuicao, name='cancelar_contribuicao'),
    path('gestao/contribuicoes/<int:contribuicao_id>/aprovar/', views.aprovar_contribuicao, name='aprovar_contribuicao'),
    path('gestao/contribuicoes/<int:contribuicao_id>/recusar/', views.recusar_contribuicao, name='recusar_contribuicao'),
    path('gestao/contribuicoes/<int:contribuicao_id>/receber/', views.confirmar_recebimento_contribuicao, name='confirmar_recebimento_contribuicao'),
]