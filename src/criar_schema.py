"""Cria o schema do projeto (tabelas, índices e views) num banco vazio.

No Docker, os arquivos de sql/schema/ rodam sozinhos na 1ª subida do container. Num banco gerenciado
(como o Neon) não existe essa 1ª subida, então este script faz o mesmo: roda os .sql em ordem
(01_tabelas, 02_indices, 03_views, 04_views_bi), numa transação única.

Uso (banco da nuvem, credenciais em .env.nuvem):
    PowerShell:  $env:FITBASE_ENV = ".env.nuvem"; python -m src.criar_schema
Depois: python -m src.carregar_dados e python -m src.criar_usuario_leitura (com o mesmo FITBASE_ENV).

Trava de segurança: 01_tabelas.sql começa com DROP TABLE. Se o banco já tiver séries carregadas, o script
para e só continua com --recriar (que apaga tudo e recria do zero).
"""

import argparse
import sys

from src.db import ARQUIVO_ENV, RAIZ_PROJETO, _config, get_connection

PASTA_SCHEMA = RAIZ_PROJETO / "sql" / "schema"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--recriar", action="store_true",
                        help="apaga as tabelas e os dados existentes e recria tudo")
    args = parser.parse_args()

    c = _config()
    print(f"Banco: {c['DB_NAME']} em {c['DB_HOST']}:{c['DB_PORT']} (credenciais de {ARQUIVO_ENV.name})")

    arquivos = sorted(PASTA_SCHEMA.glob("*.sql"))
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.series') IS NOT NULL")
        if cur.fetchone()[0]:
            cur.execute("SELECT count(*) FROM series")
            n = cur.fetchone()[0]
            if n and not args.recriar:
                print(f"O banco já tem {n} séries. Nada foi alterado. "
                      "Para apagar tudo e recriar, rode de novo com --recriar.")
                return 1
        for arquivo in arquivos:
            cur.execute(arquivo.read_text(encoding="utf-8"))
            print(f"  ok  {arquivo.name}")
    # O "with" da conexão faz commit se tudo deu certo e rollback se algum arquivo falhou.
    print(f"Schema criado: {len(arquivos)} arquivos. Próximo passo: python -m src.carregar_dados")
    return 0


if __name__ == "__main__":
    sys.exit(main())
