from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from datetime import timedelta
from django.utils import timezone

from .models import Assunto, Emprestimo, Exemplar, Obra, SolicitacaoContribuicao

Usuario = get_user_model()


class FluxoEmprestimoTestCase(TestCase):
    def setUp(self) -> None:
        self.estudante = Usuario.objects.create_user(
            username='ana',
            password='senha-forte-123',
            email='ana@grad.ufsc.br',
            first_name='Ana',
            curso=Usuario.Curso.CIENCIA_INFORMACAO,
        )
        self.outro_estudante = Usuario.objects.create_user(
            username='bruno',
            password='senha-forte-123',
            email='bruno@grad.ufsc.br',
            first_name='Bruno',
        )
        self.gestor = Usuario.objects.create_user(
            username='gestor',
            password='senha-forte-123',
            email='gestor@ufsc.br',
            is_staff=True,
        )

        self.assunto_ri = Assunto.objects.create(nome='Recuperação da Informação')
        self.obra = Obra.objects.create(
            titulo='Introdução à Recuperação da Informação',
            autor='Christopher D. Manning',
            ano_publicacao=2008,
        )
        self.obra.assuntos.add(self.assunto_ri)
        self.exemplar = Exemplar.objects.create(
            obra=self.obra,
            codigo_tombamento='CIN-0001',
        )

    def test_ciclo_completo_emprestimo_atualiza_exemplar(self) -> None:
        emprestimo = Emprestimo.objects.create(exemplar=self.exemplar, usuario=self.estudante)

        emprestimo.aprovar(self.gestor)
        self.exemplar.refresh_from_db()
        self.assertEqual(emprestimo.status, Emprestimo.Status.APROVADO)
        self.assertEqual(self.exemplar.status, Exemplar.Status.RESERVADO)

        emprestimo.registrar_retirada(self.gestor)
        self.exemplar.refresh_from_db()
        self.assertEqual(emprestimo.status, Emprestimo.Status.EM_ANDAMENTO)
        self.assertIsNotNone(emprestimo.data_prevista_devolucao)
        self.assertEqual(self.exemplar.status, Exemplar.Status.EMPRESTADO)

        emprestimo.registrar_devolucao()
        self.exemplar.refresh_from_db()
        self.assertEqual(emprestimo.status, Emprestimo.Status.DEVOLVIDO)
        self.assertIsNotNone(emprestimo.devolvido_em)
        self.assertEqual(self.exemplar.status, Exemplar.Status.DISPONIVEL)

    def test_impede_aprovar_dois_pedidos_para_mesmo_exemplar(self) -> None:
        pedido_1 = Emprestimo.objects.create(exemplar=self.exemplar, usuario=self.estudante)
        pedido_2 = Emprestimo.objects.create(exemplar=self.exemplar, usuario=self.outro_estudante)

        pedido_1.aprovar(self.gestor)
        with self.assertRaises(ValidationError):
            pedido_2.aprovar(self.gestor)

    def test_cancelar_reserva_aprovada_libera_exemplar(self) -> None:
        emprestimo = Emprestimo.objects.create(exemplar=self.exemplar, usuario=self.estudante)
        emprestimo.aprovar(self.gestor)

        emprestimo.cancelar()
        self.exemplar.refresh_from_db()
        self.assertEqual(emprestimo.status, Emprestimo.Status.CANCELADO)
        self.assertEqual(self.exemplar.status, Exemplar.Status.DISPONIVEL)

    def test_busca_catalogo_por_titulo_e_assunto(self) -> None:
        outra_obra = Obra.objects.create(titulo='Arquivologia Contemporânea', autor='Autor X')
        url = reverse('acervo:catalogo')

        resp = self.client.get(url, {'q': 'Recuperação'})
        self.assertContains(resp, self.obra.titulo)
        self.assertNotContains(resp, outra_obra.titulo)

        resp_assunto = self.client.get(url, {'assunto': self.assunto_ri.slug})
        self.assertContains(resp_assunto, self.obra.titulo)
        self.assertNotContains(resp_assunto, outra_obra.titulo)

    def test_controle_acesso_painel_gestao_e_fluxo_web(self) -> None:
        self.client.force_login(self.estudante)
        resp_negado = self.client.get(reverse('acervo:painel_gestao'))
        self.assertEqual(resp_negado.status_code, 403)

        resp_solicitar = self.client.post(
            reverse('acervo:solicitar_emprestimo', args=[self.exemplar.pk])
        )
        self.assertRedirects(resp_solicitar, reverse('acervo:meus_emprestimos'))
        emp = Emprestimo.objects.get()

        # Outro usuário não pode cancelar pedido alheio
        self.client.force_login(self.outro_estudante)
        resp_404 = self.client.post(reverse('acervo:cancelar_emprestimo', args=[emp.pk]))
        self.assertEqual(resp_404.status_code, 404)

        # Gestor acessa o painel e aprova
        self.client.force_login(self.gestor)
        resp_painel = self.client.get(reverse('acervo:painel_gestao'))
        self.assertEqual(resp_painel.status_code, 200)
        self.assertContains(resp_painel, 'CIN-0001')

        self.client.post(reverse('acervo:aprovar_emprestimo', args=[emp.pk]))
        emp.refresh_from_db()
        self.assertEqual(emp.status, Emprestimo.Status.APROVADO)

    def test_limite_emprestimos_ativos(self) -> None:
        obra_2 = Obra.objects.create(titulo='Livro 2', autor='Autor B')
        exemplar_2 = Exemplar.objects.create(obra=obra_2, codigo_tombamento='CIN-0002')
        obra_3 = Obra.objects.create(titulo='Livro 3', autor='Autor C')
        exemplar_3 = Exemplar.objects.create(obra=obra_3, codigo_tombamento='CIN-0003')

        self.client.force_login(self.estudante)
        self.client.post(reverse('acervo:solicitar_emprestimo', args=[self.exemplar.pk]))
        self.client.post(reverse('acervo:solicitar_emprestimo', args=[exemplar_2.pk]))
        self.client.post(reverse('acervo:solicitar_emprestimo', args=[exemplar_3.pk]))

        # Conferir: só 2 foram criados (o 3º foi bloqueado)
        total = Emprestimo.objects.filter(usuario=self.estudante).count()
        self.assertEqual(total, 2)

    def test_renovar_emprestimo(self) -> None:
        emprestimo = Emprestimo.objects.create(exemplar=self.exemplar, usuario=self.estudante)
        emprestimo.aprovar(self.gestor)
        emprestimo.registrar_retirada(self.gestor)
        prazo_inicial = emprestimo.data_prevista_devolucao

        emprestimo.renovar()
        self.assertEqual(emprestimo.data_prevista_devolucao, prazo_inicial + timedelta(days=14))

        emprestimo.data_prevista_devolucao = timezone.localdate() - timedelta(days=1)
        emprestimo.save(update_fields=['data_prevista_devolucao'])
        with self.assertRaises(ValidationError):
            emprestimo.renovar()

    def test_fluxo_contribuicao_dois_passos_cataloga_no_recebimento(self) -> None:
        self.client.force_login(self.estudante)
        resp = self.client.post(
            reverse('acervo:solicitar_contribuicao'),
            {
                'titulo': 'Hands-On Machine Learning',
                'autor': 'Aurélien Géron',
                'editora': "O'Reilly",
                'ano_publicacao': 2022,
                'isbn': '9781098125974',
                'tipo_contribuicao': Exemplar.TipoDisponibilizacao.TEMPORARIA_2S,
                'estado_conservacao': Exemplar.EstadoConservacao.OTIMO,
                'assuntos': [self.assunto_ri.pk],
            },
        )
        self.assertRedirects(resp, reverse('acervo:minhas_contribuicoes'))
        contrib = SolicitacaoContribuicao.objects.get()
        self.assertEqual(contrib.status, SolicitacaoContribuicao.Status.PENDENTE)

        # Estudante comum não pode aprovar nem confirmar recebimento
        self.assertEqual(
            self.client.post(reverse('acervo:aprovar_contribuicao', args=[contrib.pk])).status_code,
            403,
        )

        # Passo 1 da gestão: aprovar proposta (ainda não cria Obra nem Exemplar)
        self.client.force_login(self.gestor)
        self.client.post(reverse('acervo:aprovar_contribuicao', args=[contrib.pk]))
        contrib.refresh_from_db()
        self.assertEqual(contrib.status, SolicitacaoContribuicao.Status.APROVADA)
        self.assertFalse(Obra.objects.filter(titulo='Hands-On Machine Learning').exists())

        # Passo 2 da gestão: confirmar recebimento físico → gera Obra + Exemplar disponível
        self.client.post(reverse('acervo:confirmar_recebimento_contribuicao', args=[contrib.pk]))
        contrib.refresh_from_db()
        self.assertEqual(contrib.status, SolicitacaoContribuicao.Status.RECEBIDA)
        self.assertIsNotNone(contrib.exemplar_gerado)
        self.assertEqual(contrib.exemplar_gerado.codigo_tombamento, 'CIN-0002')
        self.assertEqual(contrib.exemplar_gerado.status, Exemplar.Status.DISPONIVEL)
        self.assertEqual(contrib.exemplar_gerado.doador, self.estudante)
        self.assertEqual(
            contrib.exemplar_gerado.tipo_disponibilizacao,
            Exemplar.TipoDisponibilizacao.TEMPORARIA_2S,
        )

    def test_contribuicao_reaproveita_obra_existente_ao_receber(self) -> None:
        contrib = SolicitacaoContribuicao.objects.create(
            contribuinte=self.outro_estudante,
            titulo=self.obra.titulo,
            autor=self.obra.autor,
            tipo_contribuicao=Exemplar.TipoDisponibilizacao.DOACAO,
        )
        contrib.aprovar(self.gestor)
        exemplar_novo = contrib.confirmar_recebimento(self.gestor)

        self.assertEqual(Obra.objects.filter(titulo=self.obra.titulo).count(), 1)
        self.assertEqual(exemplar_novo.obra, self.obra)
        self.assertEqual(self.obra.total_exemplares, 2)