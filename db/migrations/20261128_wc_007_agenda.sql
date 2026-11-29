CREATE TABLE str_servicos.agendas_profissionais (
 conta_id uuid PRIMARY KEY REFERENCES str_servicos.contas(id) ON DELETE CASCADE,
 revisao integer NOT NULL CHECK(revisao>0),
 janelas jsonb NOT NULL CHECK(jsonb_typeof(janelas)='array' AND jsonb_array_length(janelas)<=56),
 bloqueios jsonb NOT NULL CHECK(jsonb_typeof(bloqueios)='array' AND jsonb_array_length(bloqueios)<=366),
 pausa boolean NOT NULL, atualizado_em timestamptz NOT NULL DEFAULT now()
);
