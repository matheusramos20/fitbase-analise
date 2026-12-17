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
- Branch de trabalho: `analise-semanal` (10 commits). A `main` está desatualizada (só o commit inicial).
- Parte 1, meus treinos em PostgreSQL:
  - `data/workouts.csv` → `python -m src.carregar_dados` → tabelas `exercicios`, `treinos`, `series` (`sql/01_schema.sql`)
  - `sql/02_consultas_basicas.sql`, `sql/03_consultas_analiticas.sql` e `notebooks/02_analise_treinos_sql.ipynb`: JOINs,
    subqueries, CTEs, ROW_NUMBER, RANK × DENSE_RANK, LAG + COALESCE, LEAD, NTILE, CASE, gráficos com seaborn/matplotlib
  - `notebooks/01_exploracao_treinos.ipynb`: exploração inicial do CSV com pandas
- Parte 2, dataset público de academia:
  - `data/gym_members_exercise_tracking.csv` e `notebooks/03_wrangling_gym.ipynb` (Dias 8 a 12): outliers (IQR), correlações
    (duração × calorias ≈ 0,91), análise por tipo de treino, experiência e gordura corporal
- `.env` usa as variáveis `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`, lidas por `src/db.py`
  (`get_connection()` / `get_engine()`). Os notebooks importam de `src` com `sys.path.append('..')`.
- Banco do projeto: `docker compose up -d` sobe o PostgreSQL 16 na porta **5433** (o PostgreSQL 18 local do Windows usa a 5432).

## Problemas ainda abertos

1. A senha antiga (`fitbase123`) ficou no histórico do Git. Decisão: trocar a senha do `fituser` em vez de reescrever o histórico.
2. Falta UNIQUE em `series` (hoje o `carregar_dados.py` só se recusa a carregar se já houver dados). Fase 2.
3. `grupo_muscular` mistura categorias (Pernas × Quadriceps × Isquiotibiais), o que distorce o volume por grupo. Fase 2.

## Plano

**Fase 1, organização (feita em 16/12/2026, aguardando revisão e commit):**
- Pastas: `data/`, `sql/`, `src/`, `notebooks/`, `assets/`
- `src/db.py` lendo o `.env` (manter os nomes `DB_*`), com `get_connection()` e `get_engine()`
- `src/carregar_dados.py` no lugar de `03_popular.py`: sem senha, transação única com rollback, trava contra duplicação
- `.env.example`, `requirements.txt` (incluir seaborn), `docker-compose.yml` (PostgreSQL 16 que roda o schema na 1ª subida)
- Correções nos notebooks (caminhos relativos `../`, bugs acima, sem `%pip install`)
- README completo: as duas partes, perguntas de negócio, resultados, diagrama de arquitetura e ER em Mermaid,
  decisões de modelagem (CASCADE × RESTRICT, CHECK, UNIQUE), como rodar, estrutura, próximos passos
- Depois: Pull Request de `analise-semanal` para `main`

**Fase 2, banco:** unificar grupos musculares, UNIQUE em series, índices + EXPLAIN ANALYZE, views.
**Fase 3, ML:** estimativa de 1RM (Epley) e modelo baseline de previsão de carga; na Parte 2, regressão de calorias.
**Fase 4, dashboard:** Streamlit e depois Power BI ligado ao PostgreSQL.
**Fase 5 (opcional), IA generativa:** perguntas em português viram SQL, com usuário do banco só de leitura.

## Regras

- **Não faça commit, push nem merge.** Eu reviso no VS Code e faço os commits.
- Antes de mover ou apagar arquivos, mostre o plano e espere eu aprovar.
- Não publique dados pessoais nem senhas. `.env` nunca vai para o Git.
- Teste o que alterar (rodar o script ou notebook) e diga o resultado.
