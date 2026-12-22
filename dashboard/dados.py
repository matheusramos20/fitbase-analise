"""Acesso aos dados do dashboard, com cache.

- st.cache_resource guarda UM engine (conexão) para o app inteiro: abrir conexão a cada clique é lento.
- st.cache_data guarda o RESULTADO de cada consulta por 10 minutos: trocar de página ou mexer num
  filtro não vai ao banco de novo. Depois de uma carga nova, os dados aparecem em até 10 minutos
  (ou na hora, pelo menu ⋮ → "Clear cache").
"""

import pandas as pd
import streamlit as st

from src import consultas
from src.db import get_engine_leitura

# Uma cor fixa por grupo muscular, igual em todos os gráficos
CORES_GRUPO = {
    "Pernas": "#4C78A8",
    "Costas": "#F58518",
    "Peito": "#54A24B",
    "Braços": "#E45756",
    "Ombro": "#72B7B2",
    "Abdômen": "#B279A2",
}


MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def mes_pt(data) -> str:
    """Timestamp -> 'dez/25'. O Plotly e o strftime escrevem os meses em inglês."""
    return f"{MESES[data.month - 1]}/{data:%y}"


def num(valor: float, casas: int = 1) -> str:
    """183.6 -> '183,6' (vírgula decimal, como no Brasil)."""
    return f"{valor:.{casas}f}".replace(".", ",")


def eixo_meses_pt(fig, datas) -> None:
    """Troca os rótulos de data do eixo x de um gráfico Plotly por meses em português, um por mês."""
    meses = pd.date_range(datas.min().to_period("M").to_timestamp(), datas.max(), freq="MS")
    fig.update_xaxes(tickvals=meses, ticktext=[mes_pt(m) for m in meses])


@st.cache_resource
def engine():
    try:
        return get_engine_leitura()
    except RuntimeError as erro:
        st.error(f"{erro}\n\nCrie o usuário de leitura com `python -m src.criar_usuario_leitura`.")
        st.stop()


@st.cache_data(ttl="10m")
def resumo_treinos():
    return consultas.resumo_treinos(engine())


@st.cache_data(ttl="10m")
def volume_mensal_por_grupo():
    return consultas.volume_mensal_por_grupo(engine())


@st.cache_data(ttl="10m")
def rm_estimado():
    return consultas.rm_estimado(engine())


@st.cache_data(ttl="10m")
def prontidao(limite_reps: int, ativos_dias: int | None):
    return consultas.prontidao(engine(), limite_reps=limite_reps, ativos_dias=ativos_dias)
