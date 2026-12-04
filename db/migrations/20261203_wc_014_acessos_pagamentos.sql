-- WC-014: concessao atomica de acesso por pagamento inicial.
-- Aplicar somente em HML apos backup e registro de hash.
DO $$ BEGIN
 IF EXISTS (SELECT 1 FROM str_servicos.pagamentos_portal WHERE status='PAGO') THEN
  RAISE EXCEPTION 'Pagamentos existentes exigem reconciliacao antes da migracao';
 END IF;
END $$;
CREATE TABLE str_servicos.acessos_pagamentos (
 pagamento_id uuid PRIMARY KEY REFERENCES str_servicos.pagamentos_portal(id),
 conta_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 inicio timestamptz NOT NULL,
 fim timestamptz NOT NULL CHECK(fim>inicio),
 dias integer NOT NULL CHECK(dias IN (7,30)),
 criado_em timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX acessos_pagamentos_conta_fim ON str_servicos.acessos_pagamentos(conta_id,fim);
CREATE FUNCTION str_servicos.wc48_confirmar_pagamento(p_id uuid,p_checkout text,p_evento text,p_tipo text,p_status text)
RETURNS boolean LANGUAGE plpgsql SECURITY INVOKER SET search_path=pg_catalog AS $$
DECLARE r str_servicos.pagamentos_portal%ROWTYPE; v_dias integer; v_inicio timestamptz; v_agora timestamptz; v_count integer;
BEGIN
 IF p_status NOT IN ('PAGO','EXPIRADO') OR p_status IS NULL OR p_tipo NOT IN ('checkout.session.completed','checkout.session.async_payment_succeeded','checkout.session.expired') OR p_tipo IS NULL OR p_evento IS NULL OR p_evento !~ '^evt_[A-Za-z0-9_]+$' THEN
  RAISE EXCEPTION 'Evento invalido';
 END IF;
 SELECT * INTO STRICT r FROM str_servicos.pagamentos_portal WHERE id=p_id FOR UPDATE;
 IF r.checkout_id IS DISTINCT FROM p_checkout OR p_checkout IS NULL THEN RAISE EXCEPTION 'Checkout divergente'; END IF;
 INSERT INTO str_servicos.pagamentos_eventos(evento_id,pagamento_id,tipo) VALUES(p_evento,p_id,p_tipo) ON CONFLICT DO NOTHING;
 GET DIAGNOSTICS v_count=ROW_COUNT;
 IF v_count=0 THEN
  IF NOT EXISTS(SELECT 1 FROM str_servicos.pagamentos_eventos WHERE evento_id=p_evento AND pagamento_id=p_id AND tipo=p_tipo) THEN RAISE EXCEPTION 'Evento conflitante'; END IF;
  RETURN false;
 END IF;
 IF r.status='PAGO' THEN RETURN false; END IF;
 IF p_status='EXPIRADO' THEN
  UPDATE str_servicos.pagamentos_portal SET status='EXPIRADO',atualizado_em=now() WHERE id=p_id;
  RETURN false;
 END IF;
 IF r.plano='AVULSO' AND r.preco_centavos=800 THEN v_dias=7;
 ELSIF r.plano='MENSAL' AND r.preco_centavos=2500 THEN v_dias=30;
 ELSE RAISE EXCEPTION 'Politica comercial divergente'; END IF;
 -- Serializa compras concorrentes da mesma conta.
 PERFORM 1 FROM str_servicos.contas WHERE id=r.conta_id FOR NO KEY UPDATE;
 v_agora=clock_timestamp();
 SELECT greatest(v_agora,coalesce(max(fim),v_agora)) INTO v_inicio FROM str_servicos.acessos_pagamentos WHERE conta_id=r.conta_id;
 INSERT INTO str_servicos.acessos_pagamentos(pagamento_id,conta_id,inicio,fim,dias)
 VALUES(p_id,r.conta_id,v_inicio,v_inicio+v_dias*interval '24 hours',v_dias);
 UPDATE str_servicos.pagamentos_portal SET status='PAGO',atualizado_em=v_agora WHERE id=p_id;
 RETURN true;
END $$;
