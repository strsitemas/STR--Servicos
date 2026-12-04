CREATE TABLE str_servicos.pagamentos_portal (
 id uuid PRIMARY KEY, conta_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 plano text NOT NULL REFERENCES str_servicos.planos_portal(codigo),
 preco_centavos integer NOT NULL CHECK(preco_centavos>0), stripe_price text NOT NULL,
 checkout_id text UNIQUE, status text NOT NULL DEFAULT 'PENDENTE' CHECK(status IN ('PENDENTE','PAGO','EXPIRADO')),
 criado_em timestamptz NOT NULL DEFAULT now(), atualizado_em timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE str_servicos.pagamentos_eventos (
 evento_id text PRIMARY KEY, pagamento_id uuid NOT NULL REFERENCES str_servicos.pagamentos_portal(id),
 tipo text NOT NULL, criado_em timestamptz NOT NULL DEFAULT now()
);
