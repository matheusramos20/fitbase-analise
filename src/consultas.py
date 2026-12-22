"""Consultas usadas pelo dashboard (Fase 4). Leem só as views do banco.

Não dependem do Streamlit: recebem um engine do SQLAlchemy e devolvem DataFrames prontos.
Assim podem ser testadas fora do dashboard e reaproveitadas (notebooks, Fase 5).
"""

import pandas as pd
from sqlalchemy import text

from src.features import carregar_sessoes


def _ler(engine, consulta: str) -> pd.DataFrame:
    df = pd.read_sql(text(consulta), engine)
    # NUMERIC do PostgreSQL chega como Decimal: converte para float antes de calcular ou plotar
    for coluna in df.columns:
        if df[coluna].dtype == object and len(df) and type(df[coluna].iloc[0]).__name__ == "Decimal":
            df[coluna] = df[coluna].astype(float)
    if "data" in df.columns:
        df["data"] = pd.to_datetime(df["data"])
    return df


def resumo_treinos(engine) -> pd.DataFrame:
    """Um treino por linha: data, duração, séries, repetições, volume e quartil de intensidade."""
    return _ler(engine, "SELECT * FROM vw_resumo_treino ORDER BY data")


def volume_mensal_por_grupo(engine) -> pd.DataFrame:
    """Volume (peso × repetições) por mês e grupo muscular."""
    return _ler(engine, """
        SELECT date_trunc('month', data)::date AS mes, grupo_muscular, SUM(volume) AS volume
        FROM vw_series_detalhadas
        GROUP BY 1, 2
        ORDER BY 1, 2
    """)


def rm_estimado(engine) -> pd.DataFrame:
    """Carga máxima e 1RM estimado (Epley) por exercício e treino."""
    return _ler(engine, "SELECT * FROM vw_1rm_estimado ORDER BY exercicio, data")


def prontidao(engine, limite_reps: int = 10, min_sessoes: int = 3, ativos_dias: int | None = 30) -> pd.DataFrame:
    """Última sessão de cada exercício e o sinal "pronto para subir?".

    ativos_dias: só exercícios feitos nos últimos N dias da base (None = todos). Os dias contam a
    partir do último treino registrado, não de hoje, para o painel funcionar com dados antigos.

    Regra (notebook 05): a chance de subir a carga cresce com as repetições feitas na carga máxima.
    reps_top_min é o menor número de repetições entre as séries feitas com essa carga, ou seja,
    todas as séries pesadas "fecharam" pelo menos esse número.
      - Subir:      reps_top_min >= limite_reps
      - Quase lá:   reps_top_min == limite_reps - 1
      - Manter:     abaixo disso
    """
    sessoes = carregar_sessoes(engine)
    contagem = sessoes.groupby("exercicio")["treino_id"].transform("count")
    sessoes = sessoes[contagem >= min_sessoes]
    ultima = sessoes.sort_values("data").groupby("exercicio").tail(1).copy()

    ultima["sinal"] = "Manter"
    ultima.loc[ultima["reps_top_min"] == limite_reps - 1, "sinal"] = "Quase lá"
    ultima.loc[ultima["reps_top_min"] >= limite_reps, "sinal"] = "Subir"
    ultima["dias_desde"] = (sessoes["data"].max() - ultima["data"]).dt.days
    if ativos_dias is not None:
        ultima = ultima[ultima["dias_desde"] <= ativos_dias]

    ordem = {"Subir": 0, "Quase lá": 1, "Manter": 2}
    ultima = ultima.sort_values(["sinal", "reps_top_min"], key=lambda s: s.map(ordem) if s.name == "sinal" else -s)
    colunas = ["exercicio", "grupo_muscular", "data", "dias_desde", "peso_max", "reps_top_min",
               "series_top", "e1rm", "sinal"]
    return ultima[colunas].reset_index(drop=True)
