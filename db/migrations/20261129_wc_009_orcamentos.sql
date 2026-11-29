CREATE TABLE str_servicos.orcamentos_servico (
 solicitacao_id uuid NOT NULL REFERENCES str_servicos.solicitacoes_servico(id),
 revisao integer NOT NULL CHECK(revisao>0),
 revisao_solicitacao integer NOT NULL CHECK(revisao_solicitacao>0),
 ator_conta_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 status text NOT NULL CHECK(status IN ('ENVIADO','ACEITO','RECUSADO','ALTERACAO_SOLICITADA')),
 mao_obra integer NOT NULL CHECK(mao_obra BETWEEN 1 AND 100000000),
 materiais integer NOT NULL CHECK(materiais BETWEEN 0 AND 100000000),
 deslocamento integer NOT NULL CHECK(deslocamento BETWEEN 0 AND 100000000),
 adicionais integer NOT NULL CHECK(adicionais BETWEEN 0 AND 100000000),
 desconto integer NOT NULL CHECK(desconto BETWEEN 0 AND 100000000),
 total integer GENERATED ALWAYS AS (mao_obra+materiais+deslocamento+adicionais-desconto) STORED,
 validade date NOT NULL, observacao text NOT NULL CHECK(char_length(observacao)<=1000),
 criado_em timestamptz NOT NULL DEFAULT now(),
 CHECK (mao_obra+materiais+deslocamento+adicionais-desconto>0),
 PRIMARY KEY(solicitacao_id,revisao)
);

CREATE FUNCTION str_servicos.wc45_orcamento(p_ator uuid,p_id uuid,p_rev integer,p_srev integer,p_acao text,p_mao integer,p_mat integer,p_desl integer,p_add integer,p_desc integer,p_validade date,p_obs text)
RETURNS text LANGUAGE plpgsql SET search_path=pg_catalog,str_servicos AS $$
DECLARE s str_servicos.solicitacoes_servico%ROWTYPE; o str_servicos.orcamentos_servico%ROWTYPE; n integer; hoje date := (clock_timestamp() AT TIME ZONE 'America/Sao_Paulo')::date; papel text;
BEGIN
 SELECT * INTO s FROM str_servicos.solicitacoes_servico WHERE id=p_id AND p_ator IN (cliente_conta_id,prestador_conta_id) FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NAO_ENCONTRADO'; END IF;
 SELECT c.papel INTO papel FROM str_servicos.contas c WHERE c.id=p_ator AND c.email_confirmado AND NOT EXISTS(SELECT 1 FROM str_servicos.administradores_str a WHERE a.conta_id=c.id AND a.ativo);
 IF papel IS NULL OR (p_ator=s.prestador_conta_id AND papel<>'PROFISSIONAL') OR (p_ator=s.cliente_conta_id AND papel<>'CLIENTE') THEN RETURN 'PROIBIDO'; END IF;
 IF s.status<>'ACEITA' OR s.revisao<>p_srev OR s.data+s.inicio <= (clock_timestamp() AT TIME ZONE 'America/Sao_Paulo') THEN RETURN 'CONFLITO'; END IF;
 SELECT * INTO o FROM str_servicos.orcamentos_servico WHERE solicitacao_id=p_id ORDER BY revisao DESC LIMIT 1;
 n:=coalesce(o.revisao,0);
 IF n<>p_rev OR n>=2147483646 OR o.status='ACEITO' THEN RETURN 'CONFLITO'; END IF;
 IF p_acao='enviar' THEN
  IF papel<>'PROFISSIONAL' THEN RETURN 'PROIBIDO'; END IF;
  IF p_mao IS NULL OR p_mat IS NULL OR p_desl IS NULL OR p_add IS NULL OR p_desc IS NULL OR p_validade IS NULL OR p_obs IS NULL OR p_mao NOT BETWEEN 1 AND 100000000 OR p_mat NOT BETWEEN 0 AND 100000000 OR p_desl NOT BETWEEN 0 AND 100000000 OR p_add NOT BETWEEN 0 AND 100000000 OR p_desc NOT BETWEEN 0 AND 100000000 OR p_mao+p_mat+p_desl+p_add-p_desc<=0 OR p_validade<hoje OR p_validade>least(hoje+30,s.data) OR char_length(p_obs)>1000 THEN RETURN 'INVALIDO'; END IF;
  INSERT INTO str_servicos.orcamentos_servico(solicitacao_id,revisao,revisao_solicitacao,ator_conta_id,status,mao_obra,materiais,deslocamento,adicionais,desconto,validade,observacao) VALUES(p_id,n+1,s.revisao,p_ator,'ENVIADO',p_mao,p_mat,p_desl,p_add,p_desc,p_validade,p_obs);
 ELSE
  IF papel<>'CLIENTE' THEN RETURN 'PROIBIDO'; END IF;
  IF n=0 OR o.status<>'ENVIADO' OR o.revisao_solicitacao<>s.revisao OR o.validade<hoje THEN RETURN 'CONFLITO'; END IF;
  IF p_acao NOT IN ('aceitar','recusar','alterar') OR p_obs IS NULL OR char_length(p_obs)>1000 THEN RETURN 'INVALIDO'; END IF;
  INSERT INTO str_servicos.orcamentos_servico(solicitacao_id,revisao,revisao_solicitacao,ator_conta_id,status,mao_obra,materiais,deslocamento,adicionais,desconto,validade,observacao) VALUES(p_id,n+1,s.revisao,p_ator,CASE p_acao WHEN 'aceitar' THEN 'ACEITO' WHEN 'recusar' THEN 'RECUSADO' ELSE 'ALTERACAO_SOLICITADA' END,o.mao_obra,o.materiais,o.deslocamento,o.adicionais,o.desconto,o.validade,p_obs);
 END IF;
 RETURN 'OK';
END $$;
