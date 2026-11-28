-- Wizard Commander WC-001: identidade, sessões e triagem.
-- NÃO executar em produção; aplicar SOMENTE após validação independente
-- da identidade do Neon de homologação e backup da branch.
BEGIN;
CREATE SCHEMA IF NOT EXISTS str_servicos;
CREATE TABLE IF NOT EXISTS str_servicos.contas (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  nome VARCHAR(160) NOT NULL,
  email VARCHAR(254) NOT NULL,
  senha_hash TEXT NOT NULL,
  papel VARCHAR(16) NOT NULL CHECK (papel IN ('CLIENTE', 'PROFISSIONAL')),
  email_confirmado BOOLEAN NOT NULL DEFAULT FALSE,
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT contas_nome_tamanho CHECK (char_length(trim(nome)) >= 2)
);
CREATE UNIQUE INDEX IF NOT EXISTS contas_email_lower_unique
 ON str_servicos.contas (lower(email));
CREATE TABLE IF NOT EXISTS str_servicos.sessoes (
  token_hash CHAR(64) PRIMARY KEY,
  conta_id UUID NOT NULL REFERENCES str_servicos.contas(id) ON DELETE CASCADE,
  expira_em TIMESTAMPTZ NOT NULL,
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS sessoes_conta ON str_servicos.sessoes(conta_id);
CREATE TABLE IF NOT EXISTS str_servicos.candidaturas_profissionais (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  conta_id UUID NOT NULL UNIQUE REFERENCES str_servicos.contas(id) ON DELETE CASCADE,
  cidade VARCHAR(120) NOT NULL,
  uf CHAR(2) NOT NULL,
  especialidade VARCHAR(160) NOT NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'PENDENTE'
    CHECK (status IN ('PENDENTE','APROVADO','REJEITADO','SUSPENSO')),
  analisado_em TIMESTAMPTZ,
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS str_servicos.auditoria_aprovacoes (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  candidatura_id UUID NOT NULL REFERENCES str_servicos.candidaturas_profissionais(id),
  status_novo VARCHAR(16) NOT NULL,
  registrado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMIT;
