"""Pronto para subir? Sinal por exercício, pela regra das repetições na carga máxima (notebook 05)."""

import streamlit as st

import dados

st.title("Pronto para subir a carga?")
st.markdown(
    "Na **progressão dupla**, a carga sobe depois que todas as séries pesadas fecham as repetições planejadas. "
    "O sinal olha a **última sessão** de cada exercício: o menor número de repetições entre as séries feitas "
    "com a carga máxima."
)

c1, c2 = st.columns([2, 1])
limite = c1.slider("Repetições para subir", min_value=6, max_value=15, value=10,
                   help="Subir: todas as séries pesadas com pelo menos esse número. Quase lá: uma repetição a menos.")
mostrar_parados = c2.toggle("Mostrar exercícios parados", value=False,
                            help="Por padrão, só entram exercícios feitos nos últimos 30 dias da base.")

tabela = dados.prontidao(limite, None if mostrar_parados else 30)

m1, m2, m3 = st.columns(3)
for coluna, sinal in zip((m1, m2, m3), ("Subir", "Quase lá", "Manter")):
    coluna.metric(sinal, int((tabela["sinal"] == sinal).sum()))

ICONES = {"Subir": "🟢 Subir", "Quase lá": "🟡 Quase lá", "Manter": "⚪ Manter"}
st.dataframe(
    tabela.assign(sinal=tabela["sinal"].map(ICONES)),
    hide_index=True,
    height=min(36 * (len(tabela) + 1) + 3, 700),
    column_order=["sinal", "exercicio", "grupo_muscular", "reps_top_min", "series_top", "peso_max", "e1rm",
                  "data", "dias_desde"],
    column_config={
        "sinal": st.column_config.TextColumn("Sinal"),
        "exercicio": st.column_config.TextColumn("Exercício"),
        "grupo_muscular": st.column_config.TextColumn("Grupo"),
        "reps_top_min": st.column_config.NumberColumn("Reps na carga máx.",
                                                      help="Menor nº de repetições entre as séries com a carga máxima"),
        "series_top": st.column_config.NumberColumn("Séries pesadas"),
        "peso_max": st.column_config.NumberColumn("Carga máx. (kg)", format="localized"),
        "e1rm": st.column_config.NumberColumn("1RM est. (kg)", format="localized"),
        "data": st.column_config.DateColumn("Última sessão", format="DD/MM/YYYY"),
        "dias_desde": st.column_config.NumberColumn("Dias atrás", help="Contados a partir do último treino da base"),
    },
)

st.info(
    "**Um guia, não uma previsão.** No notebook 05, com 10 repetições na carga máxima a carga subiu na sessão "
    "seguinte em ~27% das vezes, contra 2% com 5 repetições. Mas prever a progressão é difícil (AUC ~0,64): "
    "sono, dor e disposição do dia contam, e não estão nos dados. Por isso o painel usa uma regra simples e "
    "explicável, que se saiu tão bem quanto os modelos.",
    icon=":material/info:",
)
