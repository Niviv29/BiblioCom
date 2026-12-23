from django import forms

from .models import Obra, SolicitacaoContribuicao


class ObraForm(forms.ModelForm):
    class Meta:
        model = Obra
        fields = [
            'titulo',
            'subtitulo',
            'autor',
            'editora',
            'ano_publicacao',
            'edicao',
            'isbn',
            'idioma',
            'sinopse',
            'assuntos',
        ]
        widgets = {
            'assuntos': forms.CheckboxSelectMultiple(),
        }


class SolicitacaoContribuicaoForm(forms.ModelForm):
    """Formulário para estudantes solicitarem a contribuição de um livro físico."""

    class Meta:
        model = SolicitacaoContribuicao
        fields = [
            'titulo',
            'autor',
            'editora',
            'ano_publicacao',
            'isbn',
            'tipo_contribuicao',
            'estado_conservacao',
            'assuntos',
            'sinopse',
            'observacao_contribuinte',
        ]
        widgets = {
            'assuntos': forms.CheckboxSelectMultiple(),
            'sinopse': forms.Textarea(attrs={'rows': 3}),
            'observacao_contribuinte': forms.Textarea(
                attrs={
                    'rows': 2,
                    'placeholder': 'Ex.: Posso entregar no CED às terças ou quintas à tarde.',
                }
            ),
        }
