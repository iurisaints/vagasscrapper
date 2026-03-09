# vagasscrapper

Projeto para coletar e armazenar vagas de plataformas como LinkedIn e Gupy (Python + MySQL).

## Estrutura

```text
vagascrapper/
├── .env.example
├── requirements.txt
├── run.py                 # Inicialização: verifica .env, cria tabela se necessário, inicia Streamlit
├── sql/
│   └── create_vagas_table.sql
└── src/
    ├── __init__.py
    ├── app.py              # Dashboard Streamlit
    ├── database.py
    ├── scraper.py          # Varredura LinkedIn + Gupy (Playwright)
    ├── models/
    │   ├── __init__.py
    │   └── vaga.py
    └── repository/
        ├── __init__.py
        └── vaga_repository.py
```

## Configuracao

1. Crie um ambiente virtual:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Instale dependencias:

```bash
pip install -r requirements.txt
```

3. Crie o arquivo `.env` com base no exemplo:

```bash
cp .env.example .env
```

4. Ajuste as variaveis no `.env`:

- `DB_HOST`
- `DB_PORT`
- `DB_USER`
- `DB_PASSWORD`
- `DB_NAME`
- `GUPY_PORTAL_URL` (opcional) — URL do portal Gupy (padrão: https://portal.gupy.io/)

## Banco de Dados

Execute o script SQL em `sql/create_vagas_table.sql` para criar a tabela `vagas`.

## Uso

### Início rápido (recomendado)

Com o `.env` configurado, execute na raiz do projeto:

```bash
python run.py
```

O script verifica se o `.env` existe, cria a tabela `vagas` no MySQL se ainda não existir, e inicia o dashboard Streamlit.

### Teste de conexão

```bash
python src/database.py
```

### Dashboard (Streamlit)

```bash
streamlit run src/app.py
```

No dashboard você pode ver as vagas pendentes, clicar em **Candidatar-se** ou **Ignorar**, e na barra lateral informar **palavras-chave** e **localidade** e usar **Rodar Varredura agora** para disparar o scraper (LinkedIn usa ambos na URL de busca; Gupy usa a localidade quando o portal suportar).

### Scraper (varredura via CLI)

Instale os browsers do Playwright uma vez:

```bash
playwright install chromium
```

Depois execute com palavras-chave (e opcionalmente localidade):

```bash
python src/scraper.py python desenvolvedor
python src/scraper.py python desenvolvedor --localidade "São Paulo"
```
