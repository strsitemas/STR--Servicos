-- WC-015: aplicar somente HML, backup verificado, gate fechado.
DO $$ BEGIN
 LOCK TABLE str_servicos.planos_portal IN ACCESS EXCLUSIVE MODE;
 IF NOT EXISTS (SELECT 1 FROM str_servicos.planos_portal WHERE codigo='AVULSO' AND preco_centavos=800 AND dias=7 AND NOT ativo) OR NOT EXISTS (SELECT 1 FROM str_servicos.planos_portal WHERE codigo='MENSAL' AND preco_centavos=2500 AND dias=30 AND NOT ativo) THEN RAISE EXCEPTION 'Catalogo divergente ou gate aberto'; END IF;
 IF EXISTS(SELECT 1 FROM str_servicos.pagamentos_portal WHERE plano='MENSAL') THEN RAISE EXCEPTION 'Reconciliar pagamentos mensais antigos antes de migrar'; END IF;
 UPDATE str_servicos.planos_portal SET ativo=false,revisao=revisao+1,atualizado_em=now() WHERE codigo='EXPERIMENTAL' AND ativo;
 UPDATE str_servicos.planos_portal SET beneficios='30 dias de acesso, pagamento unico sem renovacao automatica.',revisao=revisao+1,atualizado_em=now() WHERE codigo='MENSAL';
 ALTER TABLE str_servicos.planos_portal ADD CONSTRAINT planos_wc015_avulsos CHECK ((codigo='EXPERIMENTAL' AND NOT ativo) OR (codigo='AVULSO' AND preco_centavos=800 AND dias=7) OR (codigo='MENSAL' AND preco_centavos=2500 AND dias=30));
END $$;
