-- WC-013: política comercial, executar apenas em HML com backup e gate fechado.
DO $$
DECLARE c text; n integer;
BEGIN
 LOCK TABLE str_servicos.planos_portal IN ACCESS EXCLUSIVE MODE;
 IF NOT EXISTS (SELECT 1 FROM str_servicos.planos_portal WHERE codigo='AVULSO' AND preco_centavos=500 AND dias=0 AND NOT ativo) OR NOT EXISTS (SELECT 1 FROM str_servicos.planos_portal WHERE codigo='MENSAL' AND preco_centavos=2500 AND dias=30 AND NOT ativo) THEN RAISE EXCEPTION 'Catalogo anterior divergente'; END IF;
 SELECT count(*), min(conname) INTO n,c FROM pg_constraint WHERE conrelid='str_servicos.planos_portal'::regclass AND contype='c' AND pg_get_constraintdef(oid) LIKE '%AVULSO%' AND pg_get_constraintdef(oid) LIKE '%dias = 0%';
 IF n<>1 THEN RAISE EXCEPTION 'Restricao anterior nao identificada'; END IF;
 EXECUTE format('ALTER TABLE str_servicos.planos_portal DROP CONSTRAINT %I',c);
 UPDATE str_servicos.planos_portal SET preco_centavos=800,dias=7,beneficios='Sete dias de acesso ao portal, sem mensalidade.',revisao=revisao+1,atualizado_em=now() WHERE codigo='AVULSO';
 ALTER TABLE str_servicos.planos_portal ADD CONSTRAINT planos_portal_modalidade_wc013 CHECK ((codigo='EXPERIMENTAL' AND preco_centavos=0 AND dias>0) OR (codigo='AVULSO' AND preco_centavos>0 AND dias=7) OR (codigo='MENSAL' AND preco_centavos>0 AND dias>0));
END $$;
