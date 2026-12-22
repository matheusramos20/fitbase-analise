"""Progressão: 1RM estimado e carga máxima de um exercício ao longo do tempo."""

import plotly.graph_objects as go
import streamlit as st

import dados

st.title("Progressão por exercício")
st.caption("1RM estimado pela fórmula de Epley: peso × (1 + repetições / 30), em séries de até 12 repetições.")

rm = dados.rm_estimado().dropna(subset=["e1rm"])
sessoes = rm.groupby("exercicio").size()
rm = rm[rm["exercicio"].isin(sessoes[sessoes >= 3].index)]  # com menos de 3 sessões não há tendência

c1, c2 = st.columns([1, 2])
grupos = ["Todos"] + sorted(rm["grupo_muscular"].unique())
grupo = c1.selectbox("Grupo muscular", grupos)
opcoes = sorted((rm if grupo == "Todos" else rm[rm["grupo_muscular"] == grupo])["exercicio"].unique())
padrao = opcoes.index("Agachamento Hack") if "Agachamento Hack" in opcoes else 0
exercicio = c2.selectbox("Exercício", opcoes, index=padrao)

serie = rm[rm["exercicio"] == exercicio].sort_values("data")
inicio, atual = serie["e1rm"].head(3).mean(), serie["e1rm"].tail(3).mean()

m1, m2, m3, m4 = st.columns(4)
m1.metric("1RM estimado atual", f"{dados.num(atual)} kg", f"{(atual / inicio - 1) * 100:+.0f}% desde o início",
          help="Média das 3 últimas sessões contra a média das 3 primeiras: suaviza um dia bom ou ruim.",
          border=True)
m2.metric("Carga máxima atual", f"{dados.num(serie['peso_max'].iloc[-1], 2).removesuffix(',00')} kg", border=True)
m3.metric("Sessões", len(serie), border=True)
m4.metric("Desde", dados.mes_pt(serie["data"].min()), border=True,
          help=f"Última sessão em {serie['data'].max():%d/%m/%Y}")

fig = go.Figure()
fig.add_scatter(x=serie["data"], y=serie["e1rm"], mode="markers", name="1RM estimado da sessão",
                marker={"size": 7, "opacity": 0.5})
fig.add_scatter(x=serie["data"], y=serie["e1rm"].rolling(5, min_periods=1).mean(), mode="lines",
                name="1RM: média das últimas 5")
fig.add_scatter(x=serie["data"], y=serie["peso_max"], mode="lines", line={"dash": "dash", "shape": "hv"},
                name="Carga máxima")
fig.update_layout(title=exercicio, yaxis_title="kg", hovermode="x unified",
                  legend={"orientation": "h", "y": -0.15}, separators=",.")
dados.eixo_meses_pt(fig, serie["data"])
st.plotly_chart(fig, width="stretch")
st.caption("Quando a carga máxima fica parada e o 1RM sobe, as repetições estão aumentando: é progressão também.")

with st.expander("Sessões deste exercício"):
    st.dataframe(
        serie.sort_values("data", ascending=False)[["data", "series", "peso_max", "e1rm"]],
        hide_index=True,
        column_config={
            "data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
            "series": st.column_config.NumberColumn("Séries"),
            "peso_max": st.column_config.NumberColumn("Carga máxima (kg)", format="localized"),
            "e1rm": st.column_config.NumberColumn("1RM estimado (kg)", format="localized"),
        },
    )
