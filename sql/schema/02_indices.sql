-- 02_indices.sql: índices além dos criados automaticamente por PRIMARY KEY e UNIQUE.
--
-- O PostgreSQL NÃO cria índice para chaves estrangeiras sozinho.
--
-- series.treino_id    -> já coberto pelo UNIQUE (treino_id, exercicio_id, numero_serie):
--                        um índice composto atende buscas pela sua 1ª coluna (prefixo à esquerda).
-- series.exercicio_id -> não é a 1ª coluna de nenhum índice, então precisa do seu próprio.
--                        Acelera JOINs e filtros por exercício (ex.: progressão do Agachamento).
--
-- Com poucas linhas o planejador ainda prefere Seq Scan, e está certo.
-- O ganho é medido em notebooks/04_desempenho_indices.ipynb com 1 milhão de linhas.

CREATE INDEX idx_series_exercicio_id ON series (exercicio_id);
