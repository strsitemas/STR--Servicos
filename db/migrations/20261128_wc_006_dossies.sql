-- WC006: somente Neon HML validado, com snapshot anterior. Sem alteração das contas existentes.
CREATE TABLE str_servicos.dossies_profissionais (
 conta_id uuid PRIMARY KEY REFERENCES str_servicos.contas(id) ON DELETE CASCADE,
 dados_cifrados text, revisao integer NOT NULL DEFAULT 0 CHECK(revisao>=0),
 etapa text NOT NULL DEFAULT 'RASCUNHO' CHECK(etapa IN('RASCUNHO','ENVIADO','CORRECAO','APROVADO','REJEITADO','SUSPENSO')),
 mensagem_cifrada text, atualizado_em timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE str_servicos.anexos_profissionais (
 conta_id uuid NOT NULL REFERENCES str_servicos.dossies_profissionais(conta_id) ON DELETE CASCADE,
 tipo text NOT NULL CHECK(tipo IN('FOTO','IDENTIDADE_FRENTE','IDENTIDADE_VERSO','ANTECEDENTES')),
 conteudo_cifrado text NOT NULL CHECK(octet_length(conteudo_cifrado)<=1400000),
 mime text NOT NULL CHECK(mime IN('image/jpeg','image/png','application/pdf')),
 tamanho integer NOT NULL CHECK(tamanho BETWEEN 12 AND 1048576),
 sha256 char(64) NOT NULL, verificacao text NOT NULL DEFAULT 'PENDENTE' CHECK(verificacao IN('PENDENTE','ACEITO','RECUSADO')),
 motivo_cifrado text, atualizado_em timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(conta_id,tipo)
);
CREATE TABLE str_servicos.eventos_dossie (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 conta_id uuid NOT NULL REFERENCES str_servicos.dossies_profissionais(conta_id) ON DELETE CASCADE,
 ator_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 acao text NOT NULL, detalhe_cifrado text, criado_em timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX eventos_dossie_conta_data ON str_servicos.eventos_dossie(conta_id,criado_em DESC);
CREATE TABLE str_servicos.administradores_str (
 conta_id uuid PRIMARY KEY REFERENCES str_servicos.contas(id) ON DELETE CASCADE,
 ativo boolean NOT NULL DEFAULT true, senha_inicial_hash char(64), concedido_em timestamptz NOT NULL DEFAULT now()
);
