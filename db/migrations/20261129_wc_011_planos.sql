CREATE TABLE str_servicos.planos_portal (
 codigo text PRIMARY KEY CHECK(codigo IN ('EXPERIMENTAL','AVULSO','MENSAL')),
 preco_centavos integer NOT NULL CHECK(preco_centavos BETWEEN 0 AND 1000000),
 dias integer NOT NULL CHECK(dias BETWEEN 0 AND 365),
 ativo boolean NOT NULL DEFAULT true,
 beneficios text NOT NULL CHECK(length(beneficios) BETWEEN 5 AND 1000),
 revisao integer NOT NULL DEFAULT 1 CHECK(revisao>0),
 atualizado_em timestamptz NOT NULL DEFAULT now(),
 CHECK((codigo='EXPERIMENTAL' AND preco_centavos=0 AND dias>0) OR (codigo='AVULSO' AND preco_centavos>0 AND dias=0) OR (codigo='MENSAL' AND preco_centavos>0 AND dias>0))
);

CREATE TABLE str_servicos.planos_portal_historico (
 codigo text NOT NULL REFERENCES str_servicos.planos_portal(codigo),
 revisao integer NOT NULL, ator_conta_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 anterior jsonb NOT NULL, novo jsonb NOT NULL, criado_em timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(codigo,revisao)
);

INSERT INTO str_servicos.planos_portal(codigo,preco_centavos,dias,ativo,beneficios) VALUES
 ('EXPERIMENTAL',0,30,true,'Experimente os recursos do portal sem cobrança.'),
 ('AVULSO',500,0,false,'Uma liberação de negociação, sem mensalidade.'),
 ('MENSAL',2500,30,false,'Acesso às negociações durante o período do plano.');
