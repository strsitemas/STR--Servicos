-- STR WC-M03A: tokens de ação de curta duração, sem armazenar o token puro.
-- PENDENTE de aplicação apenas na branch Neon HML, após gate formal.
BEGIN;
CREATE TABLE IF NOT EXISTS str_servicos.tokens_conta (
  token_hash CHAR(64) PRIMARY KEY,
  conta_id UUID NOT NULL REFERENCES str_servicos.contas(id) ON DELETE CASCADE,
  finalidade VARCHAR(24) NOT NULL
    CHECK (finalidade IN ('CONFIRMAR_EMAIL', 'REDEFINIR_SENHA')),
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
  expira_em TIMESTAMPTZ NOT NULL,
  consumido_em TIMESTAMPTZ,
  CONSTRAINT tokens_expiracao CHECK (expira_em > criado_em)
);
CREATE INDEX IF NOT EXISTS tokens_conta_pendentes_idx
  ON str_servicos.tokens_conta(conta_id, finalidade, criado_em DESC)
  WHERE consumido_em IS NULL;
COMMIT;
