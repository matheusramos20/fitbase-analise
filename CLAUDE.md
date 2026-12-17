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
  - `assets/workouts.csv` → `03_popular.py` → tabelas `exercicios`, `treinos`, `series` (`02_modelar.sql`)
  - `03_queries.sql`, `04_queryanalise.sql` e `04_analise.ipynb`: JOINs, subqueries, CTEs, ROW_NUMBER, RANK × DENSE_RANK,
    LAG + COALESCE, LEAD, NTILE, CASE, gráficos com seaborn/matplotlib
- Parte 2, dataset público de academia:
  - `data/gym_members_exercise_tracking.csv` e `05_wrangling_gym.ipynb` (Dias 8 a 12): outliers (IQR), correlações
    (duração × calorias ≈ 0,91), análise por tipo de treino, experiência e gordura corporal
- `.env` usa as variáveis `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME` (o 04 já lê via python-dotenv).

## Problemas encontrados

1. `03_popular.py` ainda tem a senha escrita no código (`fitbase123`) e faz `commit()` por tabela (carga pode ficar pela metade).
2. Rodar `03_popular.py` duas vezes duplica as séries (falta UNIQUE em `series`).
3. Não existem `.env.example` nem `requirements.txt`, apesar de o README citá-los. README muito curto.
4. Numeração confusa (dois arquivos `03_`), `01_explorar.py` é só um esboço, `04_analise.ipynb` tem uma célula `%pip install seaborn`.
5. `grupo_muscular` mistura categorias (Pernas × Quadriceps × Isquiotibiais), o que distorce o volume por grupo.
6. Em `01_explorar.ipynb`: `value_counts` sem parênteses e um SettingWithCopyWarning (falta `.copy()`).

## Plano

**Antes de tudo:** commitar e dar push no trabalho pendente (Dias 11 e 12 e a pasta `data/`).

**Fase 1, organização (próxima):**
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
