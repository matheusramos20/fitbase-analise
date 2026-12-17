"""Carrega data/workouts.csv e data/workouts_app.csv nas tabelas exercicios, treinos e series.

workouts.csv     -> treinos registrados à mão
workouts_app.csv -> treinos do app, já convertidos por src/converter_app.py

Uso (a partir da raiz do projeto):
    python -m src.carregar_dados               # insere o que é novo, atualiza o que mudou
    python -m src.carregar_dados --recarregar  # apaga tudo e carrega do zero

A carga é idempotente: rodar 1 ou 10 vezes dá o mesmo resultado.
E é uma transação única: ou entra tudo, ou nada (rollback).
"""

import argparse
import sys
from collections import Counter

import pandas as pd

from src.db import RAIZ_PROJETO, get_connection

CAMINHOS_CSV = [
    RAIZ_PROJETO / "data" / "workouts.csv",
    RAIZ_PROJETO / "data" / "workouts_app.csv",
]

# O CSV original não é alterado (dado bruto não se edita): a padronização
# acontece aqui, na etapa de transformação. Músculos específicos viram o
# grupo amplo, como já acontece com Peito, Costas e Ombro.
GRUPOS_PADRONIZADOS = {
    "Quadriceps": "Pernas",
    "Quadríceps": "Pernas",
    "Isquiotibiais": "Pernas",
}

# Em cada upsert, RETURNING (xmax = 0) diz se a linha foi inserida (True) ou
# atualizada (False). Linhas que já existiam iguais não voltam nada, por causa
# do WHERE ... IS DISTINCT FROM: o Postgres nem reescreve a linha.
SQL_EXERCICIO = """
    INSERT INTO exercicios (nome, grupo_muscular)
    VALUES (%s, %s)
    ON CONFLICT (nome) DO UPDATE
        SET grupo_muscular = EXCLUDED.grupo_muscular
        WHERE exercicios.grupo_muscular IS DISTINCT FROM EXCLUDED.grupo_muscular
    RETURNING (xmax = 0)
"""

SQL_TREINO = """
    INSERT INTO treinos (data, duracao_min, observacao)
    VALUES (%s, %s, %s)
    ON CONFLICT (data) DO UPDATE
        SET duracao_min = EXCLUDED.duracao_min,
            observacao  = EXCLUDED.observacao
        WHERE (treinos.duracao_min, treinos.observacao)
              IS DISTINCT FROM (EXCLUDED.duracao_min, EXCLUDED.observacao)
    RETURNING (xmax = 0)
"""

SQL_SERIE = """
    INSERT INTO series (treino_id, exercicio_id, numero_serie, repeticoes, peso_kg)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT ON CONSTRAINT series_unica DO UPDATE
        SET repeticoes = EXCLUDED.repeticoes,
            peso_kg    = EXCLUDED.peso_kg
        WHERE (series.repeticoes, series.peso_kg)
              IS DISTINCT FROM (EXCLUDED.repeticoes, EXCLUDED.peso_kg)
    RETURNING (xmax = 0)
"""


def ler_csv() -> pd.DataFrame:
    """Lê os CSVs que existirem, junta e limpa."""
    partes = [pd.read_csv(c).assign(arquivo=c.name) for c in CAMINHOS_CSV if c.exists()]
    df = pd.concat(partes, ignore_index=True)
    df["data"] = pd.to_datetime(df["data"]).dt.date

    # Um treino por dia: o mesmo dia em dois arquivos misturaria treinos diferentes
    dias_repetidos = df.groupby("data")["arquivo"].nunique()
    if (dias_repetidos > 1).any():
        raise ValueError(f"Dias presentes em mais de um CSV: {list(dias_repetidos[dias_repetidos > 1].index)}")

    df["observacao"] = df["observacao"].fillna("")
    df["exercicio"] = df["exercicio"].str.strip().str.title()
    df["grupo_muscular"] = df["grupo_muscular"].str.strip().replace(GRUPOS_PADRONIZADOS)
    return df


def upsert(cur, sql: str, valores: tuple, contagem: Counter) -> None:
    """Executa um upsert e conta se a linha foi inserida, atualizada ou já estava igual."""
    cur.execute(sql, valores)
    linha = cur.fetchone()
    if linha is None:
        contagem["sem mudança"] += 1
    elif linha[0]:
        contagem["inseridas"] += 1
    else:
        contagem["atualizadas"] += 1


def carregar_exercicios(cur, df: pd.DataFrame) -> Counter:
    contagem = Counter()
    exercicios = df[["exercicio", "grupo_muscular"]].drop_duplicates(subset="exercicio")
    for row in exercicios.itertuples(index=False):
        upsert(cur, SQL_EXERCICIO, (row.exercicio, row.grupo_muscular), contagem)
    return contagem


def carregar_treinos(cur, df: pd.DataFrame) -> Counter:
    contagem = Counter()
    treinos = df[["data", "duracao_min", "observacao"]].drop_duplicates(subset="data")
    for row in treinos.itertuples(index=False):
        upsert(cur, SQL_TREINO, (row.data, int(row.duracao_min), row.observacao), contagem)
    return contagem


def carregar_series(cur, df: pd.DataFrame) -> Counter:
    # Busca os ids gerados pelo banco para montar as chaves estrangeiras
    cur.execute("SELECT nome, id FROM exercicios")
    id_exercicio = dict(cur.fetchall())
    cur.execute("SELECT data, id FROM treinos")
    id_treino = dict(cur.fetchall())

    contagem = Counter()
    for row in df.itertuples(index=False):
        valores = (
            id_treino[row.data],
            id_exercicio[row.exercicio],
            int(row.serie),
            int(row.repeticoes),
            float(row.peso_kg),
        )
        upsert(cur, SQL_SERIE, valores, contagem)
    return contagem


def resumo(nome: str, c: Counter) -> str:
    return (f"{nome:<11} {c['inseridas']:>4} inseridas | "
            f"{c['atualizadas']:>4} atualizadas | {c['sem mudança']:>4} sem mudança")


def main() -> int:
    parser = argparse.ArgumentParser(description="Carrega os treinos no PostgreSQL.")
    parser.add_argument(
        "--recarregar",
        action="store_true",
        help="apaga os dados existentes e carrega tudo do zero",
    )
    args = parser.parse_args()

    try:
        df = ler_csv()
    except ValueError as erro:
        print(f"ERRO: nada foi carregado.\n{erro}")
        return 2
    for arquivo, n in df["arquivo"].value_counts(sort=False).items():
        print(f"CSV lido: {n} linhas de {arquivo}")

    conn = get_connection()
    try:
        # "with conn" abre uma transação: commit se o bloco terminar bem,
        # rollback automático se qualquer linha lançar exceção.
        with conn, conn.cursor() as cur:
            if args.recarregar:
                # RESTART IDENTITY zera os SERIAL. grupos_musculares não entra:
                # é a lista oficial, definida no schema.
                cur.execute("TRUNCATE series, treinos, exercicios RESTART IDENTITY")
                print("Tabelas limpas (--recarregar).")

            linhas = [
                resumo("exercícios", carregar_exercicios(cur, df)),
                resumo("treinos", carregar_treinos(cur, df)),
                resumo("séries", carregar_series(cur, df)),
            ]

        print("\n".join(linhas))
        print("Transação confirmada.")
        return 0
    except Exception as erro:
        print(f"ERRO: a carga foi desfeita (rollback), o banco não mudou.\n{erro}")
        return 2
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
