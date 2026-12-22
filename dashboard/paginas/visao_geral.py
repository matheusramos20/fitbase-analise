"""Visão geral: frequência, duração e volume dos treinos."""

import plotly.express as px
import streamlit as st

import dados

st.title("Visão geral")

treinos = dados.resumo_treinos()
inicio, fim = treinos["data"].min(), treinos["data"].max()
st.caption(f"{len(treinos)} treinos de {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}")

# Indicadores. Treinos por semana em vez de por mês: o primeiro e o último mês estão incompletos
semanas = ((fim - inicio).days + 1) / 7
pausas = treinos["data"].diff().dt.days - 1
indicadores = [
    ("Treinos", len(treinos), None),
    ("Por semana", f"{len(treinos) / semanas:.1f}".replace(".", ","), "Média de treinos por semana no período"),
    ("Duração", f"{treinos['duracao_min'].mean():.0f} min", "Duração média de um treino"),
    ("Séries", f"{treinos['total_series'].mean():.0f}", "Média de séries de trabalho por treino"),
    ("Maior pausa", f"{pausas.max():.0f} dias",
     f"Dias seguidos sem treinar. A pausa terminou em {treinos.loc[pausas.idxmax(), 'data']:%d/%m/%Y}."),
]
for coluna, (rotulo, valor, ajuda) in zip(st.columns(len(indicadores)), indicadores):
    coluna.metric(rotulo, valor, help=ajuda, border=True)

# Meses como texto em português ("dez/25"), na ordem cronológica
treinos["mes"] = treinos["data"].dt.to_period("M").dt.to_timestamp()
por_mes = treinos.groupby("mes").size().rename("treinos").reset_index()
por_mes["mês"] = por_mes["mes"].map(dados.mes_pt)

volume = dados.volume_mensal_por_grupo()
volume["mês"] = volume["mes"].map(dados.mes_pt)
ordem_meses = {"mês": list(por_mes["mês"]), "grupo_muscular": list(dados.CORES_GRUPO)}

esquerda, direita = st.columns(2)

with esquerda:
    fig = px.bar(por_mes, x="mês", y="treinos", title="Treinos por mês", text="treinos",
                 category_orders=ordem_meses)
    fig.update_layout(xaxis_title=None, yaxis_title=None)
    st.plotly_chart(fig, width="stretch")
    st.caption(f"{dados.mes_pt(inicio)} começa em {inicio:%d/%m} e {dados.mes_pt(fim)} tem só até {fim:%d/%m}.")

with direita:
    fig = px.bar(volume, x="mês", y="volume", color="grupo_muscular", color_discrete_map=dados.CORES_GRUPO,
                 title="Volume por grupo (peso × repetições)", category_orders=ordem_meses)
    fig.update_layout(xaxis_title=None, yaxis_title="kg × reps", legend_title=None,
                      legend={"orientation": "h", "y": -0.15})
    st.plotly_chart(fig, width="stretch")
    st.caption("Pernas domina o volume em parte porque os exercícios de perna usam cargas maiores.")

with st.expander("Treinos mais intensos (maior volume)"):
    st.dataframe(
        treinos.nlargest(10, "volume_total")[["data", "duracao_min", "total_series", "total_repeticoes", "volume_total"]],
        hide_index=True,
        column_config={
            "data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
            "duracao_min": st.column_config.NumberColumn("Duração (min)"),
            "total_series": st.column_config.NumberColumn("Séries"),
            "total_repeticoes": st.column_config.NumberColumn("Repetições"),
            "volume_total": st.column_config.NumberColumn("Volume (kg × reps)", format="localized"),
        },
    )
