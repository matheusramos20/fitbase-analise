"""Conexão com o PostgreSQL do projeto.

Lê as credenciais do arquivo .env (na raiz do projeto) e oferece:
- get_connection(): conexão psycopg2, para scripts que fazem INSERT/transações
- get_engine():     engine do SQLAlchemy, para o pandas (pd.read_sql)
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
load_dotenv(RAIZ_PROJETO / ".env")

VARIAVEIS = ("DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME")


def _config() -> dict:
    """Lê as variáveis DB_* e falha com uma mensagem clara se faltar alguma."""
    faltando = [v for v in VARIAVEIS if not os.getenv(v)]
    if faltando:
        raise RuntimeError(
            f"Faltam variáveis no .env: {', '.join(faltando)}. "
            "Copie o .env.example para .env e preencha os valores."
        )
    return {v: os.getenv(v) for v in VARIAVEIS}


def get_connection():
    """Conexão psycopg2. Quem chama decide quando fazer commit() ou rollback()."""
    c = _config()
    return psycopg2.connect(
        user=c["DB_USER"],
        password=c["DB_PASSWORD"],
        host=c["DB_HOST"],
        port=c["DB_PORT"],
        dbname=c["DB_NAME"],
    )


def get_engine() -> Engine:
    """Engine do SQLAlchemy, usada pelo pandas para ler consultas."""
    c = _config()
    # URL.create monta a string de conexão escapando caracteres especiais
    # da senha (como @ ou #), que quebrariam uma f-string simples.
    url = URL.create(
        "postgresql+psycopg2",
        username=c["DB_USER"],
        password=c["DB_PASSWORD"],
        host=c["DB_HOST"],
        port=int(c["DB_PORT"]),
        database=c["DB_NAME"],
    )
    return create_engine(url)
