"""Dashboard dos meus treinos (Fase 4).

Rodar a partir da raiz do projeto, com o banco no ar:
    streamlit run dashboard/app.py

Este arquivo é o "roteador": define as páginas e o que aparece em todas elas.
Cada página fica em dashboard/paginas/.
"""

import sys
from pathlib import Path

import streamlit as st

# A raiz do projeto (onde está src/) e a pasta dashboard/ entram no caminho de importação
PASTA_DASHBOARD = Path(__file__).resolve().parent
for pasta in (PASTA_DASHBOARD.parent, PASTA_DASHBOARD):
    if str(pasta) not in sys.path:
        sys.path.append(str(pasta))

st.set_page_config(page_title="fitbase", page_icon=":material/fitness_center:", layout="wide")

paginas = st.navigation([
    st.Page(PASTA_DASHBOARD / "paginas" / "visao_geral.py", title="Visão geral", icon=":material/dashboard:",
            default=True),
    st.Page(PASTA_DASHBOARD / "paginas" / "progressao.py", title="Progressão", icon=":material/trending_up:"),
    st.Page(PASTA_DASHBOARD / "paginas" / "pronto_para_subir.py", title="Pronto para subir?",
            icon=":material/arrow_upward:"),
])

with st.sidebar:
    st.caption("Dados lidos das views do PostgreSQL com um usuário **só de leitura**.")
    st.caption("Cargas de halteres e máquinas articuladas: **por halter / por lado**.")

paginas.run()
