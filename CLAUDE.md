# Contexto do projeto fitbase-analise

Este arquivo resume o que foi combinado numa conversa no Claude (claude.ai) em 16/12/2026.
Leia antes de mexer no projeto.

## Quem sou e por que este projeto existe

Sou o Matheus, formado em Ciência da Computação (IESB, 2024), hoje em suporte de TI e migrando para Dados.
Este projeto é o meu principal portfólio para um processo de trainee em Tecnologia/Dados (início abr/2027),
que pede Python, SQL, análise de dados e valoriza ML, IA generativa e nuvem.
Quero **aprender enquanto o projeto evolui**: explique o que fizer e por quê, em português.

## Estado atual (16/12/2026)

- Remoto: https://github.com/matheusramos20/fitbase-analise
- Branches: `main` (Fase 1 incluída via PR #1, merge commit) e `fase2-banco` (Fase 2, criada a partir do
  último commit da `analise-semanal`, que já está na `main`).
- Parte 1, meus treinos em PostgreSQL:
  - `data/workouts.csv` → `python -m src.carregar_dados` (upsert idempotente; `--recarregar` limpa tudo) →
    tabelas `grupos_musculares`, `exercicios`, `treinos`, `series`
  - Schema em `sql/schema/` (`01_tabelas.sql`, `02_indices.sql`, `03_views.sql`), montado no Docker e executado na 1ª subida
  - Views: `vw_series_detalhadas`, `vw_resumo_treino`, `vw_progressao_exercicio`, `vw_volume_por_grupo`
  - `sql/consultas/01_basicas.sql`, `sql/consultas/02_analiticas.sql` e `notebooks/02_analise_treinos_sql.ipynb`: JOINs,
    subqueries, CTEs, ROW_NUMBER, RANK × DENSE_RANK, LAG + COALESCE, LEAD, NTILE, CASE, gráficos com seaborn/matplotlib
  - `notebooks/01_exploracao_treinos.ipynb`: exploração inicial do CSV com pandas
  - `notebooks/04_desempenho_indices.ipynb`: EXPLAIN ANALYZE com 1 milhão de linhas num schema `benchmark` temporário
    (índice em exercicio_id: 27x mais rápido)
  - Grupos padronizados na carga (`GRUPOS_PADRONIZADOS`): Quadriceps e Isquiotibiais → Pernas. O CSV bruto não é editado.
- Parte 2, dataset público de academia:
  - `data/gym_members_exercise_tracking.csv` e `notebooks/03_wrangling_gym.ipynb` (Dias 8 a 12): outliers (IQR), correlações
    (duração × calorias ≈ 0,91), análise por tipo de treino, experiência e gordura corporal
- `.env` usa as variáveis `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`, lidas por `src/db.py`
  (`get_connection()` / `get_engine()`). Os notebooks importam de `src` com `sys.path.append('..')`.
- Banco do projeto: `docker compose up -d` sobe o PostgreSQL 16 na porta **5433** (o PostgreSQL 18 local do Windows usa a 5432).
- Recriar o banco: o Docker Compose instalado (2.0.0-beta) **ignora o `-v`** de `docker compose down -v`. Usar
  `docker compose down` e depois `docker volume rm fitbase-project_fitbase_dados`, e então `up -d` e a carga.
- Senha do `fituser` já foi trocada (17/12/2026), por uma senha aleatória que só está no `.env`. A senha antiga continua no
  histórico do Git, mas não funciona mais.

## Problemas ainda abertos

1. Testes dos notebooks: o `.venv` não tem nbconvert/nbclient; os notebooks foram executados por um ambiente temporário.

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

**Fase 2, banco (feita em 17/12/2026 na branch `fase2-banco`, aguardando revisão e commit):** grupos unificados
(tabela `grupos_musculares` + FK pela chave natural), UNIQUE em series, CHECKs, índice em `series.exercicio_id`,
4 views, carga com upsert, notebook 04 de desempenho.
**Fase 3, ML:** estimativa de 1RM (Epley) e modelo baseline de previsão de carga; na Parte 2, regressão de calorias.
**Fase 4, dashboard:** Streamlit e depois Power BI ligado ao PostgreSQL.
**Fase 5 (opcional), IA generativa:** perguntas em português viram SQL, com usuário do banco só de leitura.

## Regras

- **Não faça commit, push nem merge.** Eu reviso no VS Code e faço os commits.
- Antes de mover ou apagar arquivos, mostre o plano e espere eu aprovar.
- Não publique dados pessoais nem senhas. `.env` nunca vai para o Git.
- Teste o que alterar (rodar o script ou notebook) e diga o resultado.
