# fitbase-analise

Análise de dados de treinos de academia em duas partes: **meus próprios treinos**, modelados e consultados em
**PostgreSQL**, e um **dataset público** com 973 sessões de alunos de academia, tratado e explorado com **pandas**.

**Stack:** Python 3.13 · pandas · SQLAlchemy · psycopg2 · PostgreSQL 16 (Docker) · matplotlib · seaborn · Jupyter

---

## Parte 1: meus treinos em PostgreSQL

Registrei 16 treinos (jan–fev/2026): 12 exercícios e 114 séries com repetições e carga. O CSV vira um banco
relacional normalizado, e as análises são feitas em SQL.

**Perguntas de negócio**
- Quais exercícios e grupos musculares concentram mais volume (carga × repetições)?
- Minha carga está progredindo de um treino para o outro?
- Com que frequência eu treino e quantos dias passo sem treinar?
- Quais treinos foram os mais intensos?

**SQL praticado:** JOINs (INNER/LEFT), subqueries, GROUP BY/HAVING, CTEs, `CASE`, e as funções de janela
`ROW_NUMBER`, `RANK` × `DENSE_RANK`, `LAG` + `COALESCE`, `LEAD` e `NTILE`.

**Resultados**
- **Progressão de carga:** Leg Press e Supino Reto têm tendência clara de subida.
- **Desequilíbrio de volume:** "Pernas" concentra **mais que o dobro** do volume de "Peito" e de "Costas"
  (45.195 × 20.939 × 19.834 kg·reps).
- **Volume é puxado pela carga:** a correlação entre peso e volume da série é de 0,95. Entre peso e repetições
  ela é negativa, mas fraca (−0,27).

![Análise dos treinos](assets/analise_treinos.png)

## Parte 2: dataset público de academia

[Gym Members Exercise Dataset](https://www.kaggle.com/datasets/valakhorasani/gym-members-exercise-dataset) (Kaggle):
973 sessões com idade, gênero, BPM, duração, calorias, tipo de treino, % de gordura e nível de experiência.

**Perguntas de negócio**
- O que mais explica as calorias gastas numa sessão?
- Algum tipo de treino gasta mais calorias?
- Pessoas mais experientes têm um perfil corporal diferente? Por quê?

**Tratamento:** checagem de nulos e tipos, outliers de calorias e IMC pelo método do IQR (outliers sinalizados em
colunas próprias e removidos numa cópia `gym_clean`), e criação de métricas como calorias por hora.

**Resultados**
- **A duração da sessão é o principal fator:** correlação de **0,91** com as calorias. Depois vêm a frequência
  semanal (0,58) e o BPM médio (0,34). A idade quase não influencia.
- **HIIT** tem a maior média de calorias, mas a diferença entre os tipos de treino é pequena: duração e
  intensidade pesam mais.
- **Os mais experientes têm menos gordura corporal.** Isso não acontece porque eles queimam calorias mais rápido,
  e sim porque fazem treinos mais longos e mantêm uma rotina mais constante.
- *Limitação:* são correlações, não relações de causa e efeito.

---

## Arquitetura

```mermaid
flowchart LR
    A[data/workouts.csv] -->|src/carregar_dados.py| B[(PostgreSQL 16<br/>Docker)]
    S[sql/schema/<br/>tabelas · índices · views] -->|1ª subida do container| B
    B -->|src/db.py · SQLAlchemy| C[notebooks/02_analise_treinos_sql]
    B --> H[notebooks/04_desempenho_indices]
    A --> D[notebooks/01_exploracao_treinos]
    E[data/gym_members_exercise_tracking.csv] --> F[notebooks/03_wrangling_gym]
    C --> G[assets/analise_treinos.png]
```

## Modelo de dados

```mermaid
erDiagram
    GRUPOS_MUSCULARES ||--o{ EXERCICIOS : "classifica"
    TREINOS ||--o{ SERIES : "tem"
    EXERCICIOS ||--o{ SERIES : "aparece em"
    GRUPOS_MUSCULARES {
        int id PK
        varchar nome UK
    }
    TREINOS {
        int id PK
        date data UK
        int duracao_min
        text observacao
    }
    EXERCICIOS {
        int id PK
        varchar nome UK
        varchar grupo_muscular FK
    }
    SERIES {
        int id PK
        int treino_id FK
        int exercicio_id FK
        int numero_serie
        int repeticoes
        numeric peso_kg
    }
```

**Decisões de modelagem**
- **Três tabelas normalizadas:** o nome e o grupo de cada exercício ficam guardados uma única vez, e as séries
  só apontam para eles. Assim não há texto repetido nem grafias diferentes para o mesmo exercício.
- **`ON DELETE CASCADE` em `treinos`:** apagar um treino apaga as séries dele, porque uma série não existe sem o
  treino.
- **`ON DELETE RESTRICT` em `exercicios`:** o banco impede apagar um exercício que já tem séries, para o
  histórico não se perder por acidente.
- **Lista oficial de grupos (`grupos_musculares`):** `exercicios.grupo_muscular` é chave estrangeira para ela.
  O banco recusa grupos fora da lista, como erros de digitação ou "Quadriceps" no lugar de "Pernas".
  - A FK aponta para a **chave natural** (`nome`), não para o `id`. A coluna continua sendo texto, e todas as
    consultas existentes seguem funcionando sem nenhum JOIN a mais.
  - `ON UPDATE CASCADE`: renomear um grupo atualiza todos os exercícios dele.
  - `ON DELETE RESTRICT`: não dá para apagar um grupo em uso.
- **Padronização na carga, não no CSV:** "Quadriceps" e "Isquiotibiais" viram "Pernas" dentro de
  `src/carregar_dados.py`. O dado bruto (`data/workouts.csv`) não é editado: a correção fica na etapa de
  transformação, onde é visível e reproduzível.
- **`CHECK`s:** `repeticoes > 0`, `peso_kg >= 0`, `numero_serie > 0` e `duracao_min > 0`. O próprio banco
  rejeita valores impossíveis, venham de onde vierem.
- **`UNIQUE`:** um treino por dia (`treinos.data`), exercícios sem duplicata (`exercicios.nome`) e cada série
  uma única vez (`series (treino_id, exercicio_id, numero_serie)`).
- **Carga idempotente com upsert:** `src/carregar_dados.py` usa `INSERT ... ON CONFLICT DO UPDATE`. Rodar uma
  ou dez vezes dá o mesmo resultado. Treinos novos no CSV são inseridos, valores corrigidos são atualizados, e
  o que não mudou nem é reescrito (`WHERE ... IS DISTINCT FROM`). Tudo numa transação única: ou entra tudo,
  ou nada (rollback).
- **Índices só onde as consultas precisam:** o PostgreSQL não indexa chaves estrangeiras sozinho.
  - `series.exercicio_id` ganhou índice próprio.
  - `series.treino_id` não precisou: ele é a 1ª coluna do índice composto do UNIQUE, e um índice composto
    atende buscas pela coluna da esquerda (**prefixo à esquerda**).
- **Recriar × migrar:** como o banco é 100% reconstruível a partir do CSV, mudanças de schema são feitas
  recriando o banco. Num sistema em produção, com dados que não podem ser perdidos, o caminho seria uma
  **migração** (`ALTER TABLE ...`) versionada.

## Views

Consultas salvas no banco (`sql/schema/03_views.sql`), usadas como tabelas pelos notebooks e, depois, pelos
dashboards:

| View | O que entrega |
|---|---|
| `vw_series_detalhadas` | Cada série com data, exercício, grupo e volume (peso × reps): o JOIN das 3 tabelas pronto |
| `vw_resumo_treino` | Por treino: séries, repetições, volume total e quartil de intensidade (`NTILE`) |
| `vw_progressao_exercicio` | Carga máxima por exercício e data, comparada com o treino anterior (`LAG`) |
| `vw_volume_por_grupo` | Volume total e ranking por grupo muscular (`RANK`) |

## Desempenho

`notebooks/04_desempenho_indices.ipynb` mede os índices com `EXPLAIN ANALYZE`:

| Cenário | Leitura | Tempo (mediana) |
|---|---|---|
| Banco real (114 séries), busca por exercício | Seq Scan | 0,04 ms |
| 1 milhão de séries, busca por `treino_id` (índice composto) | Index Scan | 0,03 ms |
| 1 milhão de séries, busca por `exercicio_id` **sem** índice | Parallel Seq Scan | 40,8 ms |
| 1 milhão de séries, busca por `exercicio_id` **com** índice | Bitmap Index Scan | 1,5 ms (**27x mais rápido**) |

- Com 114 linhas o planejador **ignora** o índice, e está certo: a tabela inteira cabe numa página de 8 KB.
- O índice tem custo: em 1 milhão de linhas, o índice do UNIQUE ocupa 30 MB, mais da metade da tabela (58 MB).
  Por isso só existem os índices que as consultas usam.

---

## Como rodar

Pré-requisitos: Python 3.11+ e Docker.

```bash
# 1. Ambiente Python
python -m venv .venv
.venv\Scripts\activate            # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

# 2. Credenciais (edite a senha no .env)
copy .env.example .env            # Linux/Mac: cp .env.example .env

# 3. Banco: sobe o PostgreSQL 16 na porta 5433 e cria tabelas, índices e views
docker compose up -d

# 4. Carga dos dados (pode rodar de novo quando quiser: só o que mudou é gravado)
python -m src.carregar_dados      # use --recarregar para apagar e carregar do zero

# 5. Abra os notebooks em notebooks/ (VS Code ou Jupyter) e rode de cima para baixo
```

## Estrutura

```
fitbase-analise/
├── data/                  # CSVs de entrada (treinos e dataset público)
├── sql/
│   ├── schema/                    # roda sozinho na criação do banco (Docker), em ordem
│   │   ├── 01_tabelas.sql         # tabelas, FKs, CHECKs, UNIQUEs
│   │   ├── 02_indices.sql         # índices
│   │   └── 03_views.sql           # views
│   └── consultas/                 # SQLs de estudo, para rodar à mão
│       ├── 01_basicas.sql         # contagens, máximos, JOINs simples
│       └── 02_analiticas.sql      # CTEs e funções de janela
├── src/
│   ├── db.py                      # conexão (lê o .env)
│   └── carregar_dados.py          # CSV → PostgreSQL: upsert idempotente em transação única
├── notebooks/
│   ├── 01_exploracao_treinos.ipynb
│   ├── 02_analise_treinos_sql.ipynb
│   ├── 03_wrangling_gym.ipynb
│   └── 04_desempenho_indices.ipynb # EXPLAIN ANALYZE com 1 milhão de linhas
├── assets/                # imagens geradas pelos notebooks
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Próximos passos

1. **Machine Learning:** estimar a 1RM (fórmula de Epley) e criar um modelo baseline de previsão de carga.
   Na Parte 2, uma regressão de calorias.
2. **Dashboard:** Streamlit e depois Power BI, lendo as views do PostgreSQL.
3. **IA generativa:** perguntas em português viram SQL, com um usuário de banco só de leitura.
