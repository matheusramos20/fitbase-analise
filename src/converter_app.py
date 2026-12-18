"""Converte a exportação do app de treino para o formato de data/workouts.csv.

Uso (a partir da raiz do projeto):
    python -m src.converter_app                      # lê data/brutos/treinos_app.csv
    python -m src.converter_app caminho/export.csv   # outro arquivo exportado

Gera data/workouts_app.csv, que o src/carregar_dados.py carrega junto com data/workouts.csv.
O arquivo bruto nunca é alterado: toda a padronização acontece aqui e pode ser refeita.

Regras de padronização (cada uma informa quantas linhas removeu):
  1. Sessões com menos de 10 minutos são descartadas (registro iniciado e abandonado).
  2. Dias que já existem em data/workouts.csv são descartados: o registro original prevalece.
  3. Séries de aquecimento (warmup) são descartadas: o workouts.csv só tem séries de trabalho.
  4. Séries com 0 repetições são descartadas (falha sem repetição completa ou linha vazia).
  5. Exercícios sem tradução no mapa (ex.: cardio) são descartados.
  6. Séries com peso 0 são descartadas, exceto abdominais (peso do corpo).
  7. As séries são renumeradas 1, 2, 3... por exercício em cada treino.
  8. Correção da soma dos dois lados: em alguns exercícios com halteres e máquinas articuladas,
     parte das séries foi registrada como a soma dos dois lados (ex.: 60 kg = 2 × 30 kg). Para cada
     exercício com soma_acima_kg e soma_desde preenchidos no mapa, as séries a partir de soma_desde
     com peso acima de soma_acima_kg são divididas por 2. Tudo fica no padrão "peso por halter /
     por lado". Se a coluna exercicio_soma estiver preenchida, as séries registradas como soma eram
     de outro equipamento com o mesmo nome no app (ex.: Rosca Martelo feita na máquina) e passam
     para esse exercício. Uma sessão que misture os dois tipos interrompe a conversão.
"""

import re
import sys

import pandas as pd

from src.db import RAIZ_PROJETO

PASTA_DADOS = RAIZ_PROJETO / "data"
BRUTO_PADRAO = PASTA_DADOS / "brutos" / "treinos_app.csv"
CAMINHO_MAPA = PASTA_DADOS / "mapa_exercicios_app.csv"
CAMINHO_ORIGINAL = PASTA_DADOS / "workouts.csv"
CAMINHO_SAIDA = PASTA_DADOS / "workouts_app.csv"

DURACAO_MINIMA_MIN = 10
GRUPOS_PESO_CORPORAL = {"Abdômen"}

MESES = {"jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6,
         "jul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dez": 12}


def converter_data(texto: str) -> pd.Timestamp:
    """'1 de set. de 2026, 10:30' -> Timestamp(2026-09-01 10:30)."""
    m = re.fullmatch(r"(\d{1,2}) de (\w{3})\.? de (\d{4}), (\d{1,2}):(\d{2})", texto.strip())
    if not m:
        raise ValueError(f"Data em formato inesperado: {texto!r}")
    dia, mes, ano, hora, minuto = m.groups()
    return pd.Timestamp(int(ano), MESES[mes.lower()], int(dia), int(hora), int(minuto))


def remover(df: pd.DataFrame, manter: pd.Series, motivo: str, relatorio: list) -> pd.DataFrame:
    """Aplica um filtro e registra quantas linhas saíram e por quê."""
    relatorio.append((motivo, int((~manter).sum())))
    return df[manter].copy()


def converter(caminho_bruto) -> tuple[pd.DataFrame, list]:
    bruto = pd.read_csv(caminho_bruto)
    mapa = pd.read_csv(CAMINHO_MAPA, keep_default_na=False, dtype=str)
    incompletas = mapa[(mapa["soma_acima_kg"] == "") != (mapa["soma_desde"] == "")]
    if not incompletas.empty:
        raise ValueError("No mapa, soma_acima_kg e soma_desde devem ser preenchidas juntas: "
                         + ", ".join(incompletas["exercicio"]))
    sem_regra = mapa[(mapa["exercicio_soma"] != "") & (mapa["soma_acima_kg"] == "")]
    if not sem_regra.empty:
        raise ValueError("No mapa, exercicio_soma exige soma_acima_kg e soma_desde: "
                         + ", ".join(sem_regra["exercicio"]))
    relatorio = []

    df = bruto.copy()
    df["inicio"] = df["start_time"].map(converter_data)
    df["fim"] = df["end_time"].map(converter_data)
    df["data"] = df["inicio"].dt.date
    df["duracao_min"] = ((df["fim"] - df["inicio"]).dt.total_seconds() / 60).round().astype(int)
    df["ordem"] = range(len(df))  # ordem original das séries dentro do treino

    # 1. Sessões curtas demais
    df = remover(df, df["duracao_min"] >= DURACAO_MINIMA_MIN,
                 f"sessões com menos de {DURACAO_MINIMA_MIN} min", relatorio)

    # 2. Dias já registrados no workouts.csv: o original prevalece
    dias_originais = set(pd.to_datetime(pd.read_csv(CAMINHO_ORIGINAL)["data"]).dt.date)
    df = remover(df, ~df["data"].isin(dias_originais),
                 "dias que já existem no workouts.csv", relatorio)

    # 3 e 4. Aquecimento e séries sem repetição
    df = remover(df, df["set_type"] != "warmup", "séries de aquecimento", relatorio)
    df = remover(df, df["reps"] > 0, "séries com 0 repetições", relatorio)

    # 5. Tradução pelo mapa (exercício ausente do mapa = erro: o mapa precisa ser atualizado)
    desconhecidos = sorted(set(df["exercise_title"]) - set(mapa["exercicio_app"]))
    if desconhecidos:
        raise ValueError(
            "Exercícios sem linha em data/mapa_exercicios_app.csv: " + ", ".join(desconhecidos)
        )
    df = df.merge(mapa, left_on="exercise_title", right_on="exercicio_app", how="left")
    df = remover(df, df["exercicio"] != "", "exercícios sem tradução (ex.: cardio)", relatorio)

    # 6. Peso 0 só faz sentido com peso do corpo
    df = remover(df, (df["weight_kg"] > 0) | df["grupo_muscular"].isin(GRUPOS_PESO_CORPORAL),
                 "séries com peso 0 (fora abdominais)", relatorio)

    # 8. Soma dos dois lados -> peso por lado (só séries a partir da data e acima do limite)
    limite = pd.to_numeric(df["soma_acima_kg"], errors="coerce")
    desde = pd.to_datetime(df["soma_desde"], errors="coerce").dt.date
    eh_soma = limite.notna() & (df["data"] >= desde) & (df["weight_kg"] > limite)
    df.loc[eh_soma, "weight_kg"] = df.loc[eh_soma, "weight_kg"] / 2

    # Soma que indica outro equipamento: a série muda de exercício (sessão inteira de um tipo só)
    troca = eh_soma & (df["exercicio_soma"] != "")
    candidatas = df[(df["exercicio_soma"] != "") & (df["data"] >= desde)]
    tipos = troca[candidatas.index].groupby([candidatas["data"], candidatas["exercicio"]]).nunique()
    if (tipos > 1).any():
        raise ValueError("Sessão misturando os dois equipamentos (soma e por halter): "
                         + ", ".join(f"{d} {e}" for d, e in tipos[tipos > 1].index))
    df.loc[troca, "exercicio"] = df.loc[troca, "exercicio_soma"]
    correcoes = df[eh_soma].groupby("exercicio").size()

    # Um treino por dia (treinos.data é UNIQUE no banco)
    sessoes_por_dia = df.groupby("data")["start_time"].nunique()
    if (sessoes_por_dia > 1).any():
        raise ValueError(f"Mais de uma sessão no mesmo dia: {list(sessoes_por_dia[sessoes_por_dia > 1].index)}")

    # 7. Renumera as séries por exercício dentro de cada treino, na ordem original
    df = df.sort_values(["inicio", "ordem"])
    df["serie"] = df.groupby(["data", "exercicio"]).cumcount() + 1

    saida = pd.DataFrame({
        "data": pd.to_datetime(df["data"]).dt.strftime("%Y-%m-%d"),
        "exercicio": df["exercicio"],
        "grupo_muscular": df["grupo_muscular"],
        "serie": df["serie"],
        "repeticoes": df["reps"].astype(int),
        "peso_kg": df["weight_kg"],
        "duracao_min": df["duracao_min"],
        "observacao": df["title"],  # nome do treino no app (Upper, Lower...)
    })
    return saida, relatorio, correcoes


def main() -> int:
    caminho_bruto = sys.argv[1] if len(sys.argv) > 1 else BRUTO_PADRAO
    try:
        saida, relatorio, correcoes = converter(caminho_bruto)
    except (ValueError, FileNotFoundError) as erro:
        print(f"ERRO: nada foi gravado.\n{erro}")
        return 2

    print("Linhas removidas na padronização:")
    for motivo, n in relatorio:
        print(f"  {n:>5}  {motivo}")
    print("\nSéries convertidas de soma dos dois lados para peso por lado (÷ 2):")
    for exercicio, n in correcoes.items():
        print(f"  {n:>5}  {exercicio}")
    print(f"\nResultado: {saida['data'].nunique()} treinos, {saida['exercicio'].nunique()} exercícios, "
          f"{len(saida)} séries ({saida['data'].min()} a {saida['data'].max()})")

    saida.to_csv(CAMINHO_SAIDA, index=False, encoding="utf-8")
    print(f"Gravado em {CAMINHO_SAIDA.relative_to(RAIZ_PROJETO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
