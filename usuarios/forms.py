from django.contrib.auth.forms import UserCreationForm
from django import forms
from django.conf import settings

from .models import Usuario


class CadastroUsuarioForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'curso',
            'matricula',
            'telefone',
        )

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['email'].required = True

    def clean_email(self) -> str:
        email = self.cleaned_data['email'].strip().lower()
        if settings.RESTRINGIR_EMAIL_UFSC and not email.endswith(settings.DOMINIOS_EMAIL_UFSC):
            raise forms.ValidationError(
                  'Use seu email institucional (ufsc.br, grad.ufsc.br ou posgrad.ufsc.br) para se cadastrar.'
                )
        return email
