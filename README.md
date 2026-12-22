# Biblioteca Comunitária — CIN / UFSC

Plataforma web para administração e consulta do acervo físico da biblioteca comunitária do Departamento de Ciência da Informação da UFSC (Ciência da Informação, Arquivologia, Biblioteconomia e Ciência de Dados).

## Stack inicial

- **Backend:** Python + Django
- **Banco de dados:** SQLite em desenvolvimento (com migração planejada para PostgreSQL)
- **Frontend:** HTML, CSS e JavaScript (templates Django)

## Como rodar localmente

1. Crie e ative o ambiente virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Instale as dependências:

```powershell
pip install -r requirements.txt
```

3. Aplique as migrações do banco de dados:

```powershell
python manage.py migrate
```

4. (Opcional) Crie um usuário administrador para acessar `/admin/`:

```powershell
python manage.py createsuperuser
```

5. Inicie o servidor de desenvolvimento:

```powershell
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/`.
