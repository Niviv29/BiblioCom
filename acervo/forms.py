from django import forms
from .models import Obra

class ObraForm(forms.ModelForm):
    class Meta:
        model = Obra
        fields = ['titulo', 'subtitulo', 'autor', 'editora', 
                  'ano_publicacao', 'edicao', 
                  'isbn', 'idioma', 'sinopse', 'assuntos']
        widgets = {
            'assuntos': forms.CheckboxSelectMultiple(),
        }