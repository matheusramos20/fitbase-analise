"""Cria (ou atualiza) o usuário só de leitura do banco, usado pelo dashboard.

Uso (a partir da raiz do projeto, com o banco no ar):
    python -m src.criar_usuario_leitura

Lê DB_READ_USER e DB_READ_PASSWORD do .env e conecta com o usuário dono do banco (DB_USER).
Pode rodar quantas vezes quiser: se o usuário já existe, só a senha e as permissões são refeitas.
Rode de novo sempre que uma view nova for criada, para ela entrar nas permissões.

Princípio do menor privilégio: o dashboard só precisa LER resultados prontos, então o usuário dele
  - faz SELECT apenas nas views vw_* (não enxerga as tabelas brutas);
  - não grava, não apaga e não cria nada;
  - tem toda transação marcada como somente leitura (default_transaction_read_only).
As views continuam funcionando porque, no PostgreSQL, uma view lê as tabelas com as permissões do
dono dela (fituser), não de quem consulta.
"""

import sys

from psycopg2 import sql

from src.db import _config, VARIAVEIS_LEITURA, get_connection

SQL_VIEWS = """
    SELECT table_name FROM information_schema.views
    WHERE table_schema = 'public' AND table_name LIKE 'vw\\_%'
    ORDER BY table_name
"""


def main() -> int:
    try:
        c = _config(VARIAVEIS_LEITURA)
    except RuntimeError as erro:
        print(f"ERRO: {erro}")
        return 2
    usuario = sql.Identifier(c["DB_READ_USER"])

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (c["DB_READ_USER"],))
        existe = cur.fetchone() is not None
        comando = "ALTER ROLE {} WITH LOGIN PASSWORD %s" if existe else "CREATE ROLE {} WITH LOGIN PASSWORD %s"
        cur.execute(sql.SQL(comando).format(usuario), (c["DB_READ_PASSWORD"],))
        cur.execute(sql.SQL("ALTER ROLE {} SET default_transaction_read_only = on").format(usuario))

        # Começa do zero: tira qualquer permissão antiga em tabelas e views, depois concede só o necessário
        cur.execute(sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {}").format(usuario))
        cur.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(c["DB_NAME"]), usuario))
        cur.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(usuario))
        cur.execute(SQL_VIEWS)
        views = [linha[0] for linha in cur.fetchall()]
        for view in views:
            cur.execute(sql.SQL("GRANT SELECT ON {} TO {}").format(sql.Identifier(view), usuario))

    print(f"Usuário {c['DB_READ_USER']} {'atualizado' if existe else 'criado'}: "
          f"SELECT em {len(views)} views ({', '.join(views)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
