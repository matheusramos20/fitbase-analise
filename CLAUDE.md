# Contexto do projeto fitbase-analise

Este arquivo resume o que foi combinado numa conversa no Claude (claude.ai) em 16/12/2026.
Leia antes de mexer no projeto.

## Quem sou e por que este projeto existe

Sou o Matheus, formado em Ciência da Computação (IESB, 2024), hoje em suporte de TI e migrando para Dados.
Este projeto é o meu principal portfólio em Dados: mostra Python, SQL e análise de dados, e avança para
ML, IA generativa e nuvem.
Quero **aprender enquanto o projeto evolui**: explique o que fizer e por quê, em português.

## Estado atual (21/12/2026)

- Remoto: https://github.com/matheusramos20/fitbase-analise
- Branches: `main` com as Fases 1 a 4 e os dados do app (PRs #1 a #5, merge commits; os commits da `dados-app`
  entraram pelo PR #3, da `fase3-ml`, que foi criada em cima dela). Próxima etapa: criar uma branch nova a partir da `main`.
  Para conferir merges, usar `git fetch` + `git log origin/main` (o `gh` não está instalado).
- Parte 1, meus treinos em PostgreSQL:
  - `data/workouts.csv` → `python -m src.carregar_dados` (upsert idempotente; `--recarregar` limpa tudo) →
    tabelas `grupos_musculares`, `exercicios`, `treinos`, `series`
  - Schema em `sql/schema/` (`01_tabelas.sql`, `02_indices.sql`, `03_views.sql`, `04_views_bi.sql`), montado no Docker e executado na 1ª subida
  - Views: `vw_series_detalhadas`, `vw_resumo_treino`, `vw_progressao_exercicio`, `vw_volume_por_grupo`,
    `vw_1rm_estimado` (Fase 3); para o Power BI, em modelo estrela: `vw_bi_series` (fato), `vw_bi_treinos`, `vw_bi_exercicios`.
    Banco já existente: aplicar views novas (trocar o arquivo para `04_views_bi.sql`) com
    `docker exec fitbase-postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /docker-entrypoint-initdb.d/03_views.sql'`
    (`docker compose exec -T` desta versão beta engole a saída).
  - `sql/consultas/01_basicas.sql`, `sql/consultas/02_analiticas.sql` e `notebooks/02_analise_treinos_sql.ipynb`: JOINs,
    subqueries, CTEs, ROW_NUMBER, RANK × DENSE_RANK, LAG + COALESCE, LEAD, NTILE, CASE, gráficos com seaborn/matplotlib
  - `notebooks/01_exploracao_treinos.ipynb`: exploração inicial do CSV com pandas
  - `notebooks/04_desempenho_indices.ipynb`: EXPLAIN ANALYZE com 1 milhão de linhas num schema `benchmark` temporário
    (índice em exercicio_id: 27x mais rápido)
  - Grupos padronizados na carga (`GRUPOS_PADRONIZADOS`): Quadriceps e Isquiotibiais → Pernas. O CSV bruto não é editado.
  - **Duas fontes de treinos (17/12/2026, branch `dados-app`):** `data/workouts.csv` (registro manual, 16 treinos, jan–fev/2026)
    e `data/workouts_app.csv` (130 treinos de dez/2025 a set/2026, gerado por `python -m src.converter_app` a partir de
    `data/brutos/treinos_app.csv`, que fica fora do Git por ter horários). Total no banco: 146 treinos, 54 exercícios, 2.134 séries.
  - Decisões do Matheus: nos dias que existem nas duas fontes, vale o registro manual; os dados do app são convertidos para o
    formato do workouts.csv (sem aquecimento, sem séries de 0 reps, séries renumeradas, nome do treino em `observacao`).
  - `data/mapa_exercicios_app.csv` traduz os exercícios do app. Os 7 que têm nome igual ao registro manual ganharam o
    equipamento no nome (ex.: "Extensora (Máquina)") porque as cargas não são comparáveis entre as fontes.
  - Grupos: Peito, Costas, Pernas, Ombro, Braços, Abdômen.
  - `notebooks/05_1rm_e_previsao_carga.ipynb` + `src/features.py` (Fase 3): 1RM por Epley; regressão da próxima carga
    (o baseline "repete a última" venceu: MAE 0,36 kg); classificação "a carga sobe?" com dois alvos: `sobe` (> atual,
    AUC ~0,72, inflado por retornos depois de dias leves) e `progride` (> máx. das 3 últimas, AUC ~0,6, regra simples
    `reps_top_min` empata com os modelos). Divisão temporal com corte em 2026-06-01 e teste de vazamento.
- Parte 2, dataset público de academia:
  - `data/gym_members_exercise_tracking.csv` e `notebooks/03_wrangling_gym.ipynb` (Dias 8 a 12): outliers (IQR), correlações
    (duração × calorias ≈ 0,91), análise por tipo de treino, experiência e gordura corporal
  - `notebooks/06_regressao_calorias.ipynb` (Fase 3): Pipelines + KFold; modelo físico kcal = duração × (a + b·BPM + c·idade)
    por gênero (6 coeficientes, MAE ~21 kcal CV, 17,5 no teste) ≈ HistGradientBoosting (18) > Random Forest (34).
    Dataset sintético: calorias geradas por fórmula (R² 0,99, peso não influencia). Tipo de treino e experiência não
    mudam kcal/hora: as diferenças do notebook 03 vêm da duração (confusão).
- `.env` usa as variáveis `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`, lidas por `src/db.py`
  (`get_connection()` / `get_engine()`), e `DB_READ_USER` / `DB_READ_PASSWORD` do usuário só de leitura
  (`get_engine_leitura()`, usado pelo dashboard). Os notebooks importam de `src` com `sys.path.append('..')`.
  `DB_SSLMODE` (opcional, `require` no Neon) e `FITBASE_ENV` (escolhe outro arquivo, ex.: `.env.nuvem`; variáveis já
  definidas no ambiente têm prioridade, que é como o Streamlit Cloud entrega os secrets). `.env.*` está no .gitignore.
- Banco do projeto: `docker compose up -d` sobe o PostgreSQL 16 na porta **5433** (o PostgreSQL 18 local do Windows usa a 5432).
- Recriar o banco: o Docker Compose instalado (2.0.0-beta) **ignora o `-v`** de `docker compose down -v`. Usar
  `docker compose down` e depois `docker volume rm fitbase-project_fitbase_dados`, e então `up -d` e a carga.
- Senha do `fituser` já foi trocada (17/12/2026), por uma senha aleatória que só está no `.env`. A senha antiga continua no
  histórico do Git, mas não funciona mais.

- Dashboard (Fase 4): `streamlit run dashboard/app.py` (porta 8501). `dashboard/app.py` (st.navigation), `dashboard/dados.py`
  (cache, cores por grupo, meses e números em português), `dashboard/paginas/` (visão geral, progressão, pronto para subir).
  Consultas em `src/consultas.py` (sem Streamlit). Usuário `fit_leitura` criado por `python -m src.criar_usuario_leitura`:
  SELECT só nas views `vw_*`, `default_transaction_read_only = on`; rodar de novo ao criar view nova.
  O Streamlit não recarrega módulos auxiliares (`dados.py`) ao salvar: reiniciar o servidor depois de mudar eles.
- Power BI (Fase 4): o Matheus monta seguindo `powerbi/GUIA_POWER_BI.md` (conexão `localhost:5433` com `fit_leitura`,
  modo Importar, calendário e medidas em DAX, números de conferência). O `.pbix` vai para `powerbi/fitbase.pbix`.
  Power BI Desktop ainda não instalado em 20/12/2026. O Docker Desktop precisa estar aberto (o banco cai quando ele fecha).
- Nuvem (Fase 4, branch `fase4-nuvem`): guia em `nuvem/GUIA_NUVEM.md`. Neon (PostgreSQL 16, região EUA, banco `neondb`,
  conexão direta) + Streamlit Community Cloud (`dashboard/app.py`, Python 3.13, deps em `dashboard/requirements.txt`,
  secrets só com DB_READ_* + host/porta/banco + `DB_SSLMODE`). `python -m src.criar_schema` monta um banco vazio
  (trava se já houver séries; `--recriar` apaga). Contas no Neon e no Streamlit Cloud: o Matheus cria.

## Problemas ainda abertos

1. Resolvido (17/12/2026): `nbclient` está no `.venv` e no requirements; os notebooks rodam com o kernel do próprio `.venv`.
2. Soma dos dois lados (confirmado pelo Matheus para halteres e máquinas articuladas): `src/converter_app.py` divide por 2
   as séries a partir de `soma_desde` com peso acima de `soma_acima_kg` (colunas do mapa). Supino Inclinado (Halteres) 40 kg,
   Rosca Martelo 30, Remada Alta (Halteres) 18 (desde 06/04/2026); Puxada Frente (Máquina) 50 (desde 15/04/2026);
   Remada Articulada 60 (desde 11/12/2025); Rosca Bayesiana (Cabo) 15 (desde 30/06/2026, confirmado na Fase 3).
   250 séries no total. Varredura "série com o dobro de outra na mesma sessão" não achou outros casos. Padrão do projeto: peso por halter / por lado.
   Rosca Martelo resolvida (Matheus, 17/12/2026): desde abril alternava halter de 16 kg e máquina (registrada como
   soma ~50 kg), com o mesmo nome no app. A coluna `exercicio_soma` do mapa manda as séries da soma para
   "Rosca Martelo (Máquina)"; as demais ficam em "Rosca Martelo (Halteres)". Sessão mista = erro na conversão.

## Plano

**Fase 1, organização (feita em 16/12/2026; mergeada na `main` pelo PR #1):**
- Pastas: `data/`, `sql/`, `src/`, `notebooks/`, `assets/`
- `src/db.py` lendo o `.env` (manter os nomes `DB_*`), com `get_connection()` e `get_engine()`
- `src/carregar_dados.py` no lugar de `03_popular.py`: sem senha, transação única com rollback, trava contra duplicação
- `.env.example`, `requirements.txt` (incluir seaborn), `docker-compose.yml` (PostgreSQL 16 que roda o schema na 1ª subida)
- Correções nos notebooks (caminhos relativos `../`, bugs acima, sem `%pip install`)
- README completo: as duas partes, perguntas de negócio, resultados, diagrama de arquitetura e ER em Mermaid,
  decisões de modelagem (CASCADE × RESTRICT, CHECK, UNIQUE), como rodar, estrutura, próximos passos
- Depois: Pull Request de `analise-semanal` para `main`

**Fase 2, banco (feita em 17/12/2026, mergeada pelo PR #2):** grupos unificados
(tabela `grupos_musculares` + FK pela chave natural), UNIQUE em series, CHECKs, índice em `series.exercicio_id`,
4 views, carga com upsert, notebook 04 de desempenho.
**Fase 3, ML (feita em 17/12/2026, mergeada pelos PRs #3 e #4):** view `vw_1rm_estimado`,
`src/features.py`, notebooks 05 e 06, scikit-learn e nbclient no requirements.
**Fase 4, dashboard (Streamlit e base do Power BI mergeados pelo PR #5 em 21/12/2026):**
3 páginas, usuário só de leitura, `src/consultas.py`, streamlit e plotly no requirements. Power BI: views
`04_views_bi.sql` e guia prontos em 20/12/2026, relatório a montar pelo Matheus. Nuvem: código e guia prontos em
21/12/2026 na branch `fase4-nuvem` (testados num banco vazio local), deploy a fazer pelo Matheus.
**Fase 5 (opcional), IA generativa:** perguntas em português viram SQL, com usuário do banco só de leitura.

## Regras

- **Não faça commit, push nem merge.** Eu reviso no VS Code e faço os commits.
- Antes de mover ou apagar arquivos, mostre o plano e espere eu aprovar.
- Não publique dados pessoais nem senhas. `.env` nunca vai para o Git.
- Teste o que alterar (rodar o script ou notebook) e diga o resultado.
