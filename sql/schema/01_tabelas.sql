-- 01_tabelas.sql: cria as tabelas do projeto.
-- Roda sozinho na 1ª subida do Docker (junto com 02_indices.sql e 03_views.sql, em ordem).

-- CASCADE também remove as views que dependem destas tabelas
DROP TABLE IF EXISTS series CASCADE;
DROP TABLE IF EXISTS treinos CASCADE;
DROP TABLE IF EXISTS exercicios CASCADE;
DROP TABLE IF EXISTS grupos_musculares CASCADE;

-- Lista oficial de grupos. Qualquer grupo fora dela é recusado pelo banco.
CREATE TABLE grupos_musculares (
  id   SERIAL      PRIMARY KEY,
  nome VARCHAR(50) NOT NULL UNIQUE
);

INSERT INTO grupos_musculares (nome) VALUES
  ('Peito'), ('Costas'), ('Pernas'), ('Ombro'), ('Braços'), ('Abdômen');

CREATE TABLE exercicios (
  id             SERIAL PRIMARY KEY,
  nome           VARCHAR(100) NOT NULL UNIQUE,
  -- FK para a chave natural (nome), não para o id: as consultas continuam
  -- usando e.grupo_muscular como texto, e o banco garante que o valor existe.
  -- ON UPDATE CASCADE: renomear um grupo atualiza todos os exercícios dele.
  grupo_muscular VARCHAR(50)  NOT NULL
    REFERENCES grupos_musculares(nome) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE treinos (
  id          SERIAL  PRIMARY KEY,
  data        DATE    NOT NULL UNIQUE,
  duracao_min INTEGER CHECK (duracao_min > 0),
  observacao  TEXT
);

CREATE TABLE series (
  id           SERIAL  PRIMARY KEY,
  treino_id    INTEGER NOT NULL REFERENCES treinos(id)    ON DELETE CASCADE,
  exercicio_id INTEGER NOT NULL REFERENCES exercicios(id) ON DELETE RESTRICT,
  numero_serie INTEGER NOT NULL CHECK (numero_serie > 0),
  repeticoes   INTEGER NOT NULL,
  peso_kg      NUMERIC(6,2) NOT NULL,
  CHECK (repeticoes > 0 AND peso_kg >= 0),
  -- A mesma série do mesmo exercício no mesmo treino só existe uma vez.
  -- Também cria um índice composto, usado para buscas por treino_id
  -- (regra do prefixo à esquerda).
  CONSTRAINT series_unica UNIQUE (treino_id, exercicio_id, numero_serie)
);
