-- WC-M03B | Rate limit distribuído por janela fixa. Executar SÓ em HML
-- após verificar destino, backup e governança de migrações.
BEGIN;
CREATE TABLE IF NOT EXISTS str_servicos.limites_requisicoes (
  chave_hash CHAR(64) NOT NULL,
  janela BIGINT NOT NULL,
  total INTEGER NOT NULL DEFAULT 1 CHECK (total >= 1),
  atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (chave_hash, janela)
);
CREATE INDEX IF NOT EXISTS limites_requisicoes_atualizado_idx
 ON str_servicos.limites_requisicoes(atualizado_em);
COMMIT;
