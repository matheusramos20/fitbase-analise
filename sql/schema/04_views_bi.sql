-- 04_views_bi.sql: views para o Power BI (Fase 4), em modelo estrela.
-- Roda sozinho na 1ª subida do Docker, depois de 03_views.sql.
--
-- Por que views próprias para BI? As views de 03_views.sql já vêm "achatadas" (exercício e grupo
-- repetidos em cada série) ou agregadas. Ferramentas de BI funcionam melhor com um modelo estrela:
--   - tabela FATO: os eventos que se medem e se somam (cada série);
--   - tabelas DIMENSÃO: o contexto pelo qual se filtra e agrupa (treino/data, exercício/grupo).
-- O Power BI liga as tabelas pelos ids e calcula as medidas (DAX) respeitando os filtros.
-- O calendário é criado no próprio Power BI (DAX), como é o costume.
--
-- Relacionamentos no Power BI (todos 1 → muitos, filtro numa direção só):
--   Calendario[Date] → vw_bi_treinos[data] → vw_bi_series[treino_id] ← vw_bi_exercicios[exercicio_id]

-- Dimensão treino: um por dia de treino.
CREATE OR REPLACE VIEW vw_bi_treinos AS
SELECT
  t.id AS treino_id,
  t.data,
  t.duracao_min
FROM treinos t;

-- Dimensão exercício, já com o grupo muscular (desnormalizado de propósito: em BI, uma dimensão
-- "larga" é mais simples de filtrar do que uma cadeia exercício → grupo).
CREATE OR REPLACE VIEW vw_bi_exercicios AS
SELECT
  e.id AS exercicio_id,
  e.nome AS exercicio,
  e.grupo_muscular
FROM exercicios e;

-- Fato: uma linha por série. e1rm é o 1RM estimado da série (Epley), só em séries de até
-- 12 repetições e com peso, como em vw_1rm_estimado. Assim o Power BI pode tirar o máximo
-- por sessão, por mês ou no período todo, conforme o filtro.
CREATE OR REPLACE VIEW vw_bi_series AS
SELECT
  s.id AS serie_id,
  s.treino_id,
  s.exercicio_id,
  s.numero_serie,
  s.repeticoes,
  s.peso_kg,
  s.repeticoes * s.peso_kg AS volume,
  CASE WHEN s.repeticoes <= 12 AND s.peso_kg > 0
       THEN ROUND(s.peso_kg * (1 + s.repeticoes / 30.0), 1)
  END AS e1rm
FROM series s;
