"""Features para os modelos de carga da Fase 3 (notebook 05; na Fase 4, também o dashboard).

Cada linha é um exercício numa sessão. As features usam só o que já se sabe ao fim dessa sessão,
e os alvos descrevem a sessão seguinte do mesmo exercício:
  - alvo_peso: carga máxima na próxima sessão (regressão)
  - sobe:      1 se essa carga for maior que a atual (classificação)
  - progride:  1 se ela superar a maior carga das 3 últimas sessões (progressão de verdade)

Uso:
    from src.features import carregar_sessoes, montar_features, divisao_temporal, FEATURES
    df = montar_features(carregar_sessoes())
    treino, teste = divisao_temporal(df, "2026-06-01")
"""

import pandas as pd
from sqlalchemy import text

from src.db import get_engine

MIN_SESSOES = 10  # exercícios com menos sessões não têm histórico suficiente

FEATURES = [
    "reps_top",            # mais repetições feitas com a carga máxima da sessão
    "reps_top_min",        # menos repetições com a carga máxima (todas as séries "fecharam"?)
    "series_top",          # quantas séries foram feitas com a carga máxima
    "dif_reps_top",        # reps_top atual menos a da sessão anterior
    "var_ultima_pct",      # variação da carga em relação à sessão anterior (0,05 = +5%)
    "acima_media3_pct",    # carga atual em relação à média das 3 últimas sessões
    "sessoes_sem_subir",   # sessões desde a última subida de carga (0 = subiu nesta)
    "dias_desde",          # dias desde a sessão anterior do exercício
    "dias_ate",            # dias até a próxima sessão (conhecido no dia em que se treina)
]

SQL_SESSOES = text("SELECT * FROM vw_1rm_estimado ORDER BY exercicio, data")
SQL_SERIES = text("""
    SELECT exercicio, treino_id, repeticoes, peso_kg
    FROM vw_series_detalhadas
    WHERE peso_kg > 0
""")


def carregar_sessoes(engine=None) -> pd.DataFrame:
    """Uma linha por exercício e sessão: vw_1rm_estimado + repetições na carga máxima."""
    engine = engine or get_engine()
    sessoes = pd.read_sql(SQL_SESSOES, engine)
    series = pd.read_sql(SQL_SERIES, engine)

    # NUMERIC do PostgreSQL chega como Decimal: converte para float antes das contas
    for df, colunas in ((sessoes, ["peso_max", "e1rm"]), (series, ["peso_kg"])):
        df[colunas] = df[colunas].astype(float)
    sessoes["data"] = pd.to_datetime(sessoes["data"])

    # Séries feitas com a carga máxima da sessão ("séries top")
    series["peso_max"] = series.groupby(["exercicio", "treino_id"])["peso_kg"].transform("max")
    top = (series[series["peso_kg"] == series["peso_max"]]
           .groupby(["exercicio", "treino_id"])
           .agg(reps_top=("repeticoes", "max"),
                reps_top_min=("repeticoes", "min"),
                series_top=("repeticoes", "size")))
    return sessoes.join(top, on=["exercicio", "treino_id"])


def montar_features(sessoes: pd.DataFrame, min_sessoes: int = MIN_SESSOES) -> pd.DataFrame:
    """Calcula features e alvos por exercício, sempre olhando só para trás (exceto os alvos)."""
    df = sessoes.sort_values(["exercicio", "data"]).copy()
    df = df[df.groupby("exercicio")["treino_id"].transform("count") >= min_sessoes]
    g = df.groupby("exercicio")

    peso_anterior = g["peso_max"].shift(1)
    df["n_sessao"] = g.cumcount() + 1
    df["dif_reps_top"] = df["reps_top"] - g["reps_top"].shift(1)
    df["var_ultima_pct"] = df["peso_max"] / peso_anterior - 1
    media3 = g["peso_max"].transform(lambda s: s.rolling(3).mean())
    df["acima_media3_pct"] = df["peso_max"] / media3 - 1

    # Sessões desde a última subida: cada subida abre um "bloco", e contamos dentro dele
    subiu = (df["peso_max"] > peso_anterior).astype(int)
    bloco = subiu.groupby(df["exercicio"]).cumsum()
    df["sessoes_sem_subir"] = df.groupby([df["exercicio"], bloco]).cumcount()

    df["dias_desde"] = (df["data"] - g["data"].shift(1)).dt.days
    df["data_proxima"] = g["data"].shift(-1)
    df["dias_ate"] = (df["data_proxima"] - df["data"]).dt.days

    # Alvos: a sessão seguinte do mesmo exercício
    df["alvo_peso"] = g["peso_max"].shift(-1)
    df["sobe"] = (df["alvo_peso"] > df["peso_max"]).astype(int)
    # "sobe" também conta a volta ao peso de sempre depois de um dia mais leve (140 → 120 → 140).
    # "progride" só conta quando a próxima carga supera a maior das 3 últimas sessões.
    maximo_recente = g["peso_max"].transform(lambda s: s.rolling(3, min_periods=1).max())
    df["progride"] = (df["alvo_peso"] > maximo_recente).astype(int)

    # Sem histórico (primeiras sessões) ou sem próxima sessão (última): não dá para usar
    return df.dropna(subset=FEATURES + ["alvo_peso"]).reset_index(drop=True)


def divisao_temporal(df: pd.DataFrame, corte) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Treino = antes do corte; teste = a partir dele. Nada de embaralhar.

    Uma linha de treino cujo alvo (a próxima sessão) já cai no período de teste é descartada:
    senão o modelo aprenderia com uma informação do "futuro".
    """
    corte = pd.Timestamp(corte)
    treino = df[df["data_proxima"] < corte]
    teste = df[df["data"] >= corte]
    return treino, teste
