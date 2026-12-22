"""Conexão com o PostgreSQL do projeto.

Lê as credenciais do arquivo .env (na raiz do projeto) e oferece:
- get_connection():      conexão psycopg2, para scripts que fazem INSERT/transações
- get_engine():          engine do SQLAlchemy, para o pandas (pd.read_sql)
- get_engine_leitura():  engine com o usuário só de leitura (DB_READ_*), para o dashboard.
                         Esse usuário só consegue fazer SELECT nas views (ver src/criar_usuario_leitura.py).

Outro banco (ex.: o da nuvem): defina FITBASE_ENV com o nome de outro arquivo, como .env.nuvem.
  PowerShell:  $env:FITBASE_ENV = ".env.nuvem"; python -m src.criar_schema
Opcional: DB_SSLMODE (ex.: require), obrigatório em bancos gerenciados como o Neon.
Variáveis que já existem no ambiente têm prioridade sobre o arquivo: é assim que o Streamlit Community
Cloud entrega as credenciais (os "secrets" viram variáveis de ambiente).
"""

import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine

# Raiz do projeto = pasta acima de src/. Assim o .env é encontrado
# não importa de qual pasta o script ou notebook foi executado.
RAIZ_PROJETO = Path(__file__).resolve().parents[1]
ARQUIVO_ENV = RAIZ_PROJETO / os.getenv("FITBASE_ENV", ".env")
load_dotenv(ARQUIVO_ENV)

VARIAVEIS = ("DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME")
VARIAVEIS_LEITURA = ("DB_READ_USER", "DB_READ_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME")


def _config(variaveis=VARIAVEIS) -> dict:
    """Lê as variáveis pedidas e falha com uma mensagem clara se faltar alguma."""
    faltando = [v for v in variaveis if not os.getenv(v)]
    if faltando:
        raise RuntimeError(
            f"Faltam variáveis em {ARQUIVO_ENV.name}: {', '.join(faltando)}. "
            "Copie o .env.example para .env e preencha os valores."
        )
    c = {v: os.getenv(v) for v in variaveis}
    # SSL: o Neon e outros bancos gerenciados exigem conexão criptografada ("require").
    # Sem a variável, vale o padrão do libpq ("prefer"), que funciona no Docker local, sem SSL.
    c["DB_SSLMODE"] = os.getenv("DB_SSLMODE") or "prefer"
    return c


def get_connection():
    """Conexão psycopg2. Quem chama decide quando fazer commit() ou rollback()."""
    c = _config()
    return psycopg2.connect(
        user=c["DB_USER"],
        password=c["DB_PASSWORD"],
        host=c["DB_HOST"],
        port=c["DB_PORT"],
        dbname=c["DB_NAME"],
        sslmode=c["DB_SSLMODE"],
    )


def _engine(usuario: str, senha: str, c: dict) -> Engine:
    # URL.create monta a string de conexão escapando caracteres especiais
    # da senha (como @ ou #), que quebrariam uma f-string simples.
    url = URL.create(
        "postgresql+psycopg2",
        username=usuario,
        password=senha,
        host=c["DB_HOST"],
        port=int(c["DB_PORT"]),
        database=c["DB_NAME"],
        query={"sslmode": c["DB_SSLMODE"]},
    )
    # pool_pre_ping: testa a conexão antes de usar. No Neon o banco "dorme" depois de 5 min parado,
    # e uma conexão guardada no pool pode ter caído; o teste descarta e abre outra.
    return create_engine(url, pool_pre_ping=True)


def get_engine() -> Engine:
    """Engine do SQLAlchemy, usada pelo pandas para ler consultas."""
    c = _config()
    return _engine(c["DB_USER"], c["DB_PASSWORD"], c)


def get_engine_leitura() -> Engine:
    """Engine com o usuário só de leitura: SELECT nas views e nada mais."""
    c = _config(VARIAVEIS_LEITURA)
    return _engine(c["DB_READ_USER"], c["DB_READ_PASSWORD"], c)
