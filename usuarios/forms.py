from django.contrib.auth.forms import UserCreationForm

from .models import Usuario


class CadastroUsuarioForm(UserCreationForm):
    """Formulário de registro para novos membros da comunidade."""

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
