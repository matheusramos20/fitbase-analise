-- 03_views.sql: consultas salvas com nome, usadas como se fossem tabelas.
-- Base para os notebooks e, na Fase 4, para o Streamlit e o Power BI.

-- Cada série com data, exercício, grupo e volume (peso × repetições).
-- É o JOIN de 3 tabelas que aparece em quase toda análise.
CREATE OR REPLACE VIEW vw_series_detalhadas AS
SELECT
  s.id            AS serie_id,
  t.id            AS treino_id,
  t.data,
  e.nome          AS exercicio,
  e.grupo_muscular,
  s.numero_serie,
  s.repeticoes,
  s.peso_kg,
  s.repeticoes * s.peso_kg AS volume
FROM series s
JOIN treinos    t ON t.id = s.treino_id
JOIN exercicios e ON e.id = s.exercicio_id;

-- Um resumo por treino, com quartil de intensidade (1 = mais leve, 4 = mais pesado).
CREATE OR REPLACE VIEW vw_resumo_treino AS
SELECT
  t.id                       AS treino_id,
  t.data,
  t.duracao_min,
  COUNT(s.id)                AS total_series,
  SUM(s.repeticoes)          AS total_repeticoes,
  SUM(s.repeticoes * s.peso_kg) AS volume_total,
  NTILE(4) OVER (ORDER BY SUM(s.repeticoes * s.peso_kg)) AS quartil_intensidade
FROM treinos t
JOIN series s ON s.treino_id = t.id
GROUP BY t.id, t.data, t.duracao_min;

-- Carga máxima de cada exercício por treino, comparada com o treino anterior.
-- variacao_kg é NULL na primeira vez que o exercício aparece (não há anterior).
CREATE OR REPLACE VIEW vw_progressao_exercicio AS
WITH carga AS (
  SELECT
    e.nome AS exercicio,
    e.grupo_muscular,
    t.data,
    MAX(s.peso_kg) AS peso_max
  FROM series s
  JOIN exercicios e ON e.id = s.exercicio_id
  JOIN treinos    t ON t.id = s.treino_id
  GROUP BY e.nome, e.grupo_muscular, t.data
)
SELECT
  exercicio,
  grupo_muscular,
  data,
  peso_max,
  LAG(peso_max) OVER (PARTITION BY exercicio ORDER BY data)            AS peso_max_anterior,
  peso_max - LAG(peso_max) OVER (PARTITION BY exercicio ORDER BY data) AS variacao_kg
FROM carga;

-- Volume total por grupo muscular, com ranking.
CREATE OR REPLACE VIEW vw_volume_por_grupo AS
SELECT
  e.grupo_muscular,
  COUNT(s.id)                   AS total_series,
  SUM(s.repeticoes * s.peso_kg) AS volume_total,
  RANK() OVER (ORDER BY SUM(s.repeticoes * s.peso_kg) DESC) AS ranking
FROM series s
JOIN exercicios e ON e.id = s.exercicio_id
GROUP BY e.grupo_muscular;
