from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Configuração do painel administrativo para usuários da biblioteca."""

    list_display = ('username', 'nome_exibicao', 'email', 'curso', 'matricula', 'is_staff')
    list_filter = ('curso', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'matricula')

    filter_horizontal = ('assuntos_interesse',)
    fieldsets = UserAdmin.fieldsets + (
        ('Vínculo acadêmico', {'fields': ('curso', 'matricula', 'telefone')}),
        ('Interesses de leitura', {'fields': ('assuntos_interesse',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Vínculo acadêmico', {'fields': ('curso', 'matricula', 'telefone')}),
    )
