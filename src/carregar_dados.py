"""Carrega data/workouts.csv nas tabelas exercicios, treinos e series.

Uso (a partir da raiz do projeto):
    python -m src.carregar_dados               # carga inicial
    python -m src.carregar_dados --recarregar  # apaga tudo e carrega de novo

A carga é uma transação única: ou entra tudo, ou nada (rollback).
"""

import argparse
import sys

import pandas as pd

from src.db import RAIZ_PROJETO, get_connection

CAMINHO_CSV = RAIZ_PROJETO / "data" / "workouts.csv"


def ler_csv() -> pd.DataFrame:
    """Lê e limpa o CSV (mesma limpeza do notebook 01)."""
    df = pd.read_csv(CAMINHO_CSV)
    df["data"] = pd.to_datetime(df["data"]).dt.date
    df["observacao"] = df["observacao"].fillna("")
    df["exercicio"] = df["exercicio"].str.strip().str.title()
    return df


def inserir_exercicios(cur, df: pd.DataFrame) -> int:
    exercicios = df[["exercicio", "grupo_muscular"]].drop_duplicates(subset="exercicio")
    for row in exercicios.itertuples(index=False):
        cur.execute(
            """
            INSERT INTO exercicios (nome, grupo_muscular)
            VALUES (%s, %s)
            ON CONFLICT (nome) DO NOTHING
            """,
            (row.exercicio, row.grupo_muscular),
        )
    return len(exercicios)


def inserir_treinos(cur, df: pd.DataFrame) -> int:
    treinos = df[["data", "duracao_min", "observacao"]].drop_duplicates(subset="data")
    for row in treinos.itertuples(index=False):
        cur.execute(
            """
            INSERT INTO treinos (data, duracao_min, observacao)
            VALUES (%s, %s, %s)
            ON CONFLICT (data) DO NOTHING
            """,
            (row.data, int(row.duracao_min), row.observacao),
        )
    return len(treinos)


def inserir_series(cur, df: pd.DataFrame) -> int:
    # Busca os ids gerados pelo banco para montar as chaves estrangeiras
    cur.execute("SELECT nome, id FROM exercicios")
    id_exercicio = dict(cur.fetchall())
    cur.execute("SELECT data, id FROM treinos")
    id_treino = dict(cur.fetchall())

    for row in df.itertuples(index=False):
        cur.execute(
            """
            INSERT INTO series
                (treino_id, exercicio_id, numero_serie, repeticoes, peso_kg)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                id_treino[row.data],
                id_exercicio[row.exercicio],
                int(row.serie),
                int(row.repeticoes),
                float(row.peso_kg),
            ),
        )
    return len(df)


def main() -> int:
    parser = argparse.ArgumentParser(description="Carrega os treinos no PostgreSQL.")
    parser.add_argument(
        "--recarregar",
        action="store_true",
        help="apaga os dados existentes e carrega tudo de novo",
    )
    args = parser.parse_args()

    df = ler_csv()
    print(f"CSV lido: {len(df)} linhas de {CAMINHO_CSV.name}")

    conn = get_connection()
    try:
        # "with conn" abre uma transação: commit se o bloco terminar bem,
        # rollback automático se qualquer linha lançar exceção.
        with conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM series")
            ja_existentes = cur.fetchone()[0]

            if ja_existentes and not args.recarregar:
                # Trava contra duplicação: rodar duas vezes duplicaria as séries.
                print(
                    f"O banco já tem {ja_existentes} séries. Nada foi alterado.\n"
                    "Para apagar e carregar de novo: python -m src.carregar_dados --recarregar"
                )
                return 1

            if args.recarregar:
                # RESTART IDENTITY zera os SERIAL; CASCADE limpa as tabelas dependentes.
                cur.execute(
                    "TRUNCATE series, treinos, exercicios RESTART IDENTITY CASCADE"
                )
                print("Tabelas limpas (--recarregar).")

            n_ex = inserir_exercicios(cur, df)
            n_tr = inserir_treinos(cur, df)
            n_se = inserir_series(cur, df)

        print(f"OK: {n_ex} exercícios, {n_tr} treinos, {n_se} séries (transação confirmada).")
        return 0
    except Exception as erro:
        print(f"ERRO: a carga foi desfeita (rollback), o banco não mudou.\n{erro}")
        return 2
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
