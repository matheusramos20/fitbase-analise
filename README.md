# fitbase-analise

Análise de dados de treinos de academia em duas partes: **meus próprios treinos**, modelados e consultados em
**PostgreSQL**, e um **dataset público** com 973 sessões de alunos de academia, tratado e explorado com **pandas**.
Nas duas partes, modelos de **Machine Learning** com scikit-learn (Fase 3), sempre comparados com um baseline.

**Stack:** Python 3.13 · pandas · SQLAlchemy · psycopg2 · PostgreSQL 16 (Docker e Neon) · scikit-learn · Streamlit ·
Plotly · Power BI · matplotlib · seaborn · Jupyter

---

## Parte 1: meus treinos em PostgreSQL

**146 treinos em 9 meses** (dez/2025 a set/2026): 54 exercícios e 2.134 séries com repetições e carga, vindos de
duas fontes:

| Fonte | Arquivo | Treinos | Séries |
|---|---|---|---|
| Registro manual (jan–fev/2026) | `data/workouts.csv` | 16 | 114 |
| App de treino, exportado e convertido | `data/workouts_app.csv` | 130 | 2.020 |

Os dois CSVs viram um banco relacional normalizado, e as análises são feitas em SQL.

**Perguntas de negócio**
- Quais exercícios e grupos musculares concentram mais volume (carga × repetições)?
- Minha carga está progredindo de um treino para o outro?
- Com que frequência eu treino e quantos dias passo sem treinar?
- Quais treinos foram os mais intensos?

**SQL praticado:** JOINs (INNER/LEFT), subqueries, GROUP BY/HAVING, CTEs, `CASE`, e as funções de janela
`ROW_NUMBER`, `RANK` × `DENSE_RANK`, `LAG` + `COALESCE`, `LEAD` e `NTILE`.

**Resultados**
- **Frequência:** cerca de 16 treinos por mês (dez/2025 a ago/2026), com 66 minutos e 15 séries de trabalho por
  sessão, em média.
- **Progressão de carga em 9 meses** (carga máxima, primeira × última sessão): Supino Inclinado com halteres +46%
  (24 → 35 kg por halter), Leg Press +25% (160 → 200 kg), Adutora +24%, Crucifixo na máquina +21%, Puxada Frente
  na máquina +18% (35 → 41,25 kg por lado), Agachamento Hack +17% (120 → 140 kg), Extensora +17%.
- **Desequilíbrio de volume:** "Pernas" concentra 3 vezes o volume de "Costas", e mais de 4 vezes o de "Peito"
  (516,6 mil × 165,1 mil × 120,8 mil kg·reps). Isso acontece em parte porque os exercícios de perna usam cargas
  maiores.

**Correção da soma dos dois lados**

Em alguns exercícios com halteres e máquinas articuladas (carregadas por lado), parte das séries foi registrada
como **soma dos dois lados** (60 kg = 2 × 30 kg). Na transição, a mesma sessão chegou a ter as duas formas: no
Supino Inclinado, série 1 com 60 kg e séries 2 e 3 com 30 e 35,5 kg. Por isso a correção olha o valor de cada
série, e não só a data. Para cada exercício afetado, o mapa tem um limite (`soma_acima_kg`) e uma data de início
(`soma_desde`). As séries a partir dessa data e acima do limite são divididas por 2. Tudo fica no padrão
**"peso por halter / por lado"**:

| Exercício | Limite | Desde | Séries corrigidas | Exemplo |
|---|---|---|---|---|
| Supino Inclinado (Halteres) | 40 kg | 06/04/2026 | 27 | 70 → 35 kg |
| Rosca Martelo → (Máquina) | 30 kg | 06/04/2026 | 56 | 50 → 25 kg |
| Remada Alta (Halteres) | 18 kg | 06/04/2026 | 23 | 24 → 12 kg |
| Puxada Frente (Máquina) | 50 kg | 15/04/2026 | 56 | 82 → 41 kg |
| Remada Articulada | 60 kg | 11/12/2025 (desde o início) | 80 | 100 → 50 kg |
| Rosca Bayesiana (Cabo) | 15 kg | 30/06/2026 | 8 | 25 → 12,5 kg |

São 250 séries corrigidas no total. A Rosca Bayesiana apareceu na Fase 3: o 1RM estimado dela subia 127%, e a
1ª série de cada sessão tinha exatamente o dobro das outras. Uma varredura em todos os exercícios ("alguma série
com o dobro de outra na mesma sessão?") não achou outros casos.

**Rosca Martelo: dois equipamentos com o mesmo nome no app.** A partir de abril, a Rosca Martelo foi feita às
vezes com halteres de 16 kg e às vezes na máquina, sempre registrada no app como "Hammer Curl (Dumbbell)". As
sessões na máquina foram registradas como soma (34–55 kg). Nenhuma sessão mistura os dois tipos, então a série
que cai na regra da soma vai para outro exercício, indicado na coluna `exercicio_soma` do mapa:
**Rosca Martelo (Halteres)** (73 séries, 14 → 16 kg) e **Rosca Martelo (Máquina)** (56 séries, 17–27,5 kg por
lado). Se uma sessão misturar os dois tipos, a conversão para com erro.

**Limitações dos dados**
- As cargas do registro manual e do app não são comparáveis nos mesmos exercícios (a Extensora tem ~58 kg num e
  ~117 kg no outro, provavelmente máquinas diferentes). Por isso os exercícios do app levam o equipamento no nome
  e têm histórico separado.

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
  semanal (0,58) e o BPM médio (0,34). Olhando o total de calorias, a idade quase não influencia; nas calorias
  **por hora**, ela pesa (ver "Machine Learning").
- **HIIT** tem a maior média de calorias, mas a diferença entre os tipos de treino é pequena: duração e
  intensidade pesam mais. A Fase 3 confirmou: as calorias por hora são praticamente iguais em todos os tipos.
- **Os mais experientes têm menos gordura corporal.** Isso não acontece porque eles queimam calorias mais rápido,
  e sim porque fazem treinos mais longos e mantêm uma rotina mais constante.
- *Limitação:* são correlações, não relações de causa e efeito.

---

## Machine Learning (Fase 3)

Regra seguida nos dois notebooks: todo modelo é comparado com um **baseline** (uma regra simples, sem
aprendizado). Um modelo que não vence o baseline não tem valor.

### Meus treinos: 1RM estimado e previsão de carga (`notebooks/05_1rm_e_previsao_carga.ipynb`)

- **1RM estimado** pela fórmula de Epley, `peso × (1 + reps/30)`, na view `vw_1rm_estimado` (séries de até 12
  repetições). Junta peso e repetições num número só. **24 dos 29 exercícios** com 10+ sessões ficaram mais
  fortes: Tríceps Francês +52%, Supino Inclinado com halteres +37%, Crucifixo na máquina +26%, Leg Press +25%.
  **As remadas estagnaram** (Remada Articulada +0%, Remada Curvada −5%).
- **Prever a carga da próxima sessão (regressão):** o baseline "repete a última carga" erra **0,36 kg** em média e
  venceu Ridge (0,95 kg) e Random Forest (0,82 kg). A carga só muda em 21% das sessões; tentar antecipar
  mudanças só acrescenta erro.
- **Prever quando a carga sobe (classificação):** o sinal real é o número de repetições na carga máxima
  (progressão dupla): com 5 repetições a carga sobe em 2% das vezes; com 10, em 27%.
- **A definição do alvo pesou mais que o algoritmo.** Com o alvo "a próxima carga é maior que a atual", a
  regressão logística chega a AUC 0,72 (validação cruzada temporal). Mas boa parte disso era prever a **volta**
  ao peso normal depois de um dia mais leve. Contando só progressão de verdade (superar a maior carga das 3
  últimas sessões), todos caem para AUC ~0,57–0,64, e uma **regra simples** com as repetições empata com os
  modelos. É ela que vai para o dashboard.
- **Cuidados contra vazamento de dados:** divisão temporal (treino até mai/2026, teste de jun a set), sem
  embaralhar; linhas de treino cujo alvo cai no período de teste são descartadas; e um teste que confirma que
  cortar o futuro não muda as features do passado. As features ficam em `src/features.py`.

![1RM estimado](assets/1rm_estimado.png)
![Chance de subir a carga](assets/chance_de_subir.png)

### Dataset público: regressão de calorias (`notebooks/06_regressao_calorias.ipynb`)

| Modelo | Erro médio (MAE, validação cruzada) | R² |
|---|---|---|
| Média (piso) | 212 kcal | 0,00 |
| Linear, só duração | 89 kcal | 0,82 |
| Linear, sessão + aluno (todas as colunas: igual) | 30 kcal | 0,98 |
| Random Forest | 34 kcal | 0,97 |
| HistGradientBoosting | 18 kcal | 0,99 |
| **Modelo físico: duração × (BPM, idade), por gênero** | **21 kcal** | **0,99** |

- Dividindo as calorias pela duração, o mecanismo aparece: **kcal/hora ≈ a + b·BPM médio − c·idade**, com
  coeficientes diferentes para homens e mulheres. Um modelo com só **6 coeficientes**, construído a partir disso,
  quase empata com o HistGradientBoosting e vence a Random Forest. No teste final (20% separados desde o início),
  o modelo físico errou **17,5 kcal** (R² 0,994).
- **Tipo de treino e experiência não mudam as calorias por hora.** O "HIIT queima mais" e o "nível 3 queima
  mais" vinham da **duração** das sessões (variável de confusão): o nível 3 treina 1,76 h por sessão, contra
  1,01 h do nível 1.
- **Por que desconfiar de um R² de 0,99:** o dataset é sintético, e as calorias parecem ter sido geradas por uma
  fórmula que o modelo reencontrou. Um sinal disso: o peso corporal não acrescenta nada ao modelo, o que não
  faz sentido na fisiologia real. O modelo descreve este dataset, não o corpo humano.

![Calorias: previsto × real](assets/calorias_previsto_real.png)

---

## Dashboard (Fase 4)

Um app em **Streamlit** (`dashboard/`), com gráficos interativos em **Plotly**, que lê as views do PostgreSQL:

| Página | O que mostra |
|---|---|
| **Visão geral** | Treinos por semana, duração média, séries por treino, maior pausa; treinos por mês e volume mensal por grupo muscular |
| **Progressão** | Para o exercício escolhido: 1RM estimado de cada sessão, média móvel e carga máxima; variação desde o início |
| **Pronto para subir?** | A última sessão de cada exercício ativo e um sinal (subir / quase lá / manter) pela regra das repetições na carga máxima, com o limite ajustável |

**Decisões:**
- **Usuário só de leitura** (`fit_leitura`), criado por `src/criar_usuario_leitura.py`: faz `SELECT` apenas nas
  views (não enxerga as tabelas), toda transação dele é somente leitura, e ele não cria nem apaga nada. É o
  **princípio do menor privilégio**: um painel que só mostra dados não deve poder alterá-los. A senha fica no `.env`.
- **Consultas fora da tela:** `src/consultas.py` devolve DataFrames prontos e não depende do Streamlit, então pode
  ser testado e reaproveitado (notebooks, Fase 5). O dashboard só desenha.
- **Cache:** a conexão é criada uma vez (`st.cache_resource`) e o resultado de cada consulta fica guardado por
  10 minutos (`st.cache_data`): trocar de página não vai ao banco de novo.
- **Regra simples no lugar de modelo:** o sinal "pronto para subir?" usa a regra que, no notebook 05, se saiu
  tão bem quanto os modelos e é fácil de explicar. O painel avisa que é um guia, não uma previsão.

![Dashboard: visão geral](assets/dashboard_visao_geral.jpg)
![Dashboard: progressão](assets/dashboard_progressao.jpg)
![Dashboard: pronto para subir?](assets/dashboard_pronto_para_subir.jpg)

### Power BI

O mesmo banco também alimenta um relatório no **Power BI Desktop**, com o mesmo usuário só de leitura. Para ele
há três views em **modelo estrela** (`sql/schema/04_views_bi.sql`): a fato `vw_bi_series` (uma linha por série,
com volume e 1RM de Epley) e as dimensões `vw_bi_treinos` e `vw_bi_exercicios`. O calendário e as medidas
(treinos por semana, volume contra o mês anterior com `CALCULATE` + `DATEADD`) ficam em DAX. O passo a passo
completo, com os números para conferir, está em [`powerbi/GUIA_POWER_BI.md`](powerbi/GUIA_POWER_BI.md).

### Na nuvem

O dashboard pode ser publicado com um link público: banco num **PostgreSQL gerenciado (Neon)** e app no
**Streamlit Community Cloud**, os dois no plano gratuito. O código é o mesmo do ambiente local; só mudam as
variáveis de ambiente:

- `src/db.py` lê `DB_SSLMODE` (o Neon exige SSL) e `FITBASE_ENV`, que escolhe outro arquivo de credenciais
  (`.env.nuvem`) para rodar os scripts contra a nuvem sem mexer no `.env` local.
- `src/criar_schema.py` monta o banco vazio (no Docker isso acontece sozinho na 1ª subida), com uma trava que
  impede apagar um banco que já tem dados.
- O app público recebe só o **usuário só de leitura**, pelos *secrets* do Streamlit, que viram variáveis de
  ambiente. A senha que grava dados nunca sai do computador.
- `dashboard/requirements.txt` tem só as 7 bibliotecas do app, para o deploy ser rápido.

Passo a passo em [`nuvem/GUIA_NUVEM.md`](nuvem/GUIA_NUVEM.md).

---

## Arquitetura

```mermaid
flowchart LR
    X[Exportação do app<br/>data/brutos/] -->|src/converter_app.py<br/>+ mapa_exercicios_app.csv| Y[data/workouts_app.csv]
    A[data/workouts.csv] -->|src/carregar_dados.py| B[(PostgreSQL 16<br/>Docker)]
    Y -->|src/carregar_dados.py| B
    S[sql/schema/<br/>tabelas · índices · views] -->|1ª subida do container| B
    B -->|src/db.py · SQLAlchemy| C[notebooks/02_analise_treinos_sql]
    B --> H[notebooks/04_desempenho_indices]
    B -->|src/features.py| M[notebooks/05_1rm_e_previsao_carga]
    A --> D[notebooks/01_exploracao_treinos]
    E[data/gym_members_exercise_tracking.csv] --> F[notebooks/03_wrangling_gym]
    E --> N[notebooks/06_regressao_calorias]
    C --> G[assets/analise_treinos.png]
    B -->|usuário só de leitura<br/>src/consultas.py| P[dashboard/ · Streamlit]
    B -->|views vw_bi_*| Q[Power BI]
    B -.->|src/criar_schema.py + carga<br/>FITBASE_ENV=.env.nuvem| NE[(Neon<br/>PostgreSQL gerenciado)]
    NE -->|só leitura · SSL| SC[Streamlit Community Cloud<br/>link público]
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
- **Conversão da exportação do app (`src/converter_app.py`):** o arquivo do app tem outro formato (nomes em
  inglês, datas como "1 de set. de 2026, 10:30", séries de aquecimento). O conversor o transforma no formato de
  `workouts.csv` e informa quantas linhas cada regra removeu:
  - Sessões com menos de 10 minutos (registro iniciado e abandonado) saem.
  - Dias que já existem no registro manual saem: o registro original prevalece.
  - Aquecimento e séries com 0 repetições saem, porque o registro manual só tem séries de trabalho.
  - Peso 0 só fica nos abdominais (peso do corpo). Cardio sai.
  - Séries registradas como soma dos dois lados voltam para peso por halter / por lado (ver "Correção da soma
    dos dois lados").
  - As séries são renumeradas 1, 2, 3...
  - Os nomes são traduzidos por `data/mapa_exercicios_app.csv`, uma tabela editável. Um exercício novo fora do
    mapa interrompe a conversão, em vez de entrar com o nome errado.
  - A exportação bruta fica em `data/brutos/`, **fora do Git**, porque tem o horário de cada treino. Só a versão
    convertida, sem horários, é versionada.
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

Consultas salvas no banco (`sql/schema/03_views.sql` e `04_views_bi.sql`), usadas como tabelas pelos notebooks
e pelos dashboards:

| View | O que entrega |
|---|---|
| `vw_series_detalhadas` | Cada série com data, exercício, grupo e volume (peso × reps): o JOIN das 3 tabelas pronto |
| `vw_resumo_treino` | Por treino: séries, repetições, volume total e quartil de intensidade (`NTILE`) |
| `vw_progressao_exercicio` | Carga máxima por exercício e data, comparada com o treino anterior (`LAG`) |
| `vw_volume_por_grupo` | Volume total e ranking por grupo muscular (`RANK`) |
| `vw_1rm_estimado` | Por exercício e treino: carga máxima e 1RM estimado por Epley (`MAX ... FILTER`) |
| `vw_bi_series`, `vw_bi_treinos`, `vw_bi_exercicios` | Modelo estrela para o Power BI: fato de séries e dimensões de treino e exercício |

## Desempenho

`notebooks/04_desempenho_indices.ipynb` mede os índices com `EXPLAIN ANALYZE`:

| Cenário | Leitura | Tempo (mediana) |
|---|---|---|
| Banco real com 114 séries (1 página), busca por exercício | Seq Scan | 0,04 ms |
| Banco real com 2.134 séries (16 páginas), mesma busca | Bitmap Index Scan | 0,03 ms |
| 1 milhão de séries, busca por `treino_id` (índice composto) | Index Scan | 0,03 ms |
| 1 milhão de séries, busca por `exercicio_id` **sem** índice | Parallel Seq Scan | 61 ms |
| 1 milhão de séries, busca por `exercicio_id` **com** índice | Bitmap Index Scan | 1,5 ms (**~40x mais rápido**) |
| 1 milhão de séries, consulta que traz 90% das linhas, **com** índice | Parallel Seq Scan | 244 ms |

- O planejador decide pelo custo. Com 114 séries numa página de 8 KB, ele **ignorava** o índice, e estava certo.
  Depois dos dados do app, a mesma busca passou a usar o índice.
- Se a consulta traz quase todas as linhas (baixa seletividade), o índice é ignorado mesmo numa tabela grande.
- O ganho exato varia entre execuções (entre 27x e 40x nas rodadas feitas), por isso o notebook usa a mediana.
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

# Opcional: nova exportação do app? Salve em data/brutos/treinos_app.csv e converta antes da carga
python -m src.converter_app

# Banco criado antes de uma view nova? Os scripts de sql/schema/ só rodam na 1ª subida; aplique as views assim:
docker exec fitbase-postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /docker-entrypoint-initdb.d/03_views.sql'
docker exec fitbase-postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /docker-entrypoint-initdb.d/04_views_bi.sql'

# 5. Abra os notebooks em notebooks/ (VS Code ou Jupyter) e rode de cima para baixo

# 6. Dashboard: crie o usuário só de leitura (rode de novo se criar uma view nova) e abra o app
python -m src.criar_usuario_leitura
streamlit run dashboard/app.py    # abre em http://localhost:8501

# 7. Opcional, nuvem (Neon + Streamlit Community Cloud): ver nuvem/GUIA_NUVEM.md
```

## Estrutura

```
fitbase-analise/
├── data/
│   ├── workouts.csv               # treinos registrados à mão
│   ├── workouts_app.csv           # treinos do app, já convertidos
│   ├── mapa_exercicios_app.csv    # tradução dos exercícios do app (editável)
│   ├── gym_members_exercise_tracking.csv  # dataset público (Parte 2)
│   └── brutos/                    # exportações do app (fora do Git)
├── sql/
│   ├── schema/                    # roda sozinho na criação do banco (Docker), em ordem
│   │   ├── 01_tabelas.sql         # tabelas, FKs, CHECKs, UNIQUEs
│   │   ├── 02_indices.sql         # índices
│   │   ├── 03_views.sql           # views
│   │   └── 04_views_bi.sql        # views em modelo estrela para o Power BI
│   └── consultas/                 # SQLs de estudo, para rodar à mão
│       ├── 01_basicas.sql         # contagens, máximos, JOINs simples
│       └── 02_analiticas.sql      # CTEs e funções de janela
├── src/
│   ├── db.py                      # conexão (lê o .env)
│   ├── converter_app.py           # exportação do app → formato do workouts.csv
│   ├── carregar_dados.py          # CSV → PostgreSQL: upsert idempotente em transação única
│   ├── features.py                # features e alvos dos modelos de carga (Fase 3)
│   ├── consultas.py               # consultas do dashboard (só views)
│   ├── criar_usuario_leitura.py   # cria o usuário só de leitura do banco
│   └── criar_schema.py            # monta o schema num banco vazio (nuvem)
├── dashboard/
│   ├── app.py                     # entrada do Streamlit: páginas e menu
│   ├── dados.py                   # cache, cores e formatação em português
│   ├── paginas/                   # visão geral, progressão, pronto para subir
│   └── requirements.txt           # dependências só do app (usadas no deploy)
├── powerbi/
│   └── GUIA_POWER_BI.md           # passo a passo do relatório no Power BI
├── nuvem/
│   └── GUIA_NUVEM.md              # passo a passo do deploy (Neon + Streamlit Community Cloud)
├── notebooks/
│   ├── 01_exploracao_treinos.ipynb
│   ├── 02_analise_treinos_sql.ipynb
│   ├── 03_wrangling_gym.ipynb
│   ├── 04_desempenho_indices.ipynb # EXPLAIN ANALYZE com 1 milhão de linhas
│   ├── 05_1rm_e_previsao_carga.ipynb # 1RM, regressão e classificação da carga
│   └── 06_regressao_calorias.ipynb # regressão de calorias (dataset público)
├── assets/                # imagens dos notebooks e telas do dashboard
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Próximos passos

1. **Montar o relatório do Power BI** seguindo o guia e publicar os prints aqui.
2. **Publicar na nuvem** seguindo o guia e colocar o link do dashboard no topo deste README.
   Depois: agendar a atualização dos dados (ex.: GitHub Actions).
3. **Registrar esforço percebido (RPE)** nos treinos: provavelmente explica parte do que os modelos de carga
   não capturam.
4. **IA generativa:** perguntas em português viram SQL, executadas com o usuário só de leitura.
