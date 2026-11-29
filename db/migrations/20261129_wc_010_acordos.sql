CREATE TABLE str_servicos.acordos_servico (
 solicitacao_id uuid NOT NULL REFERENCES str_servicos.solicitacoes_servico(id),
 revisao integer NOT NULL CHECK(revisao>0),
 revisao_orcamento integer NOT NULL,
 ator_conta_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 status text NOT NULL CHECK(status IN ('PROPOSTO','FORMALIZADO','RECUSADO')),
 snapshot jsonb NOT NULL CHECK(jsonb_typeof(snapshot)='object'),
 criado_em timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(solicitacao_id,revisao),
 FOREIGN KEY(solicitacao_id,revisao_orcamento) REFERENCES str_servicos.orcamentos_servico(solicitacao_id,revisao)
);

CREATE FUNCTION str_servicos.wc46_acordo(p_ator uuid,p_id uuid,p_rev integer,p_orc integer,p_acao text,p_responsabilidades text,p_cancelamento text)
RETURNS text LANGUAGE plpgsql SET search_path=pg_catalog,str_servicos AS $$
DECLARE s str_servicos.solicitacoes_servico%ROWTYPE; o str_servicos.orcamentos_servico%ROWTYPE; a str_servicos.acordos_servico%ROWTYPE; n integer; papel text; dados jsonb; nome_cliente text; nome_prestador text; nome_servico text; obs_proposta text;
BEGIN
 SELECT * INTO s FROM str_servicos.solicitacoes_servico WHERE id=p_id AND p_ator IN (cliente_conta_id,prestador_conta_id) FOR UPDATE;
 IF NOT FOUND THEN RETURN 'NAO_ENCONTRADO'; END IF;
 SELECT c.papel INTO papel FROM str_servicos.contas c WHERE c.id=p_ator AND c.email_confirmado AND NOT EXISTS(SELECT 1 FROM str_servicos.administradores_str ad WHERE ad.conta_id=c.id AND ad.ativo);
 IF papel IS NULL OR (p_ator=s.cliente_conta_id AND papel<>'CLIENTE') OR (p_ator=s.prestador_conta_id AND papel<>'PROFISSIONAL') THEN RETURN 'PROIBIDO'; END IF;
 IF s.status<>'ACEITA' OR s.data+s.inicio <= (clock_timestamp() AT TIME ZONE 'America/Sao_Paulo') THEN RETURN 'CONFLITO'; END IF;
 SELECT * INTO o FROM str_servicos.orcamentos_servico WHERE solicitacao_id=p_id ORDER BY revisao DESC LIMIT 1;
 IF NOT FOUND OR o.status<>'ACEITO' OR o.revisao<>p_orc OR o.revisao_solicitacao<>s.revisao THEN RETURN 'CONFLITO'; END IF;
 SELECT * INTO a FROM str_servicos.acordos_servico WHERE solicitacao_id=p_id ORDER BY revisao DESC LIMIT 1;
 n:=coalesce(a.revisao,0);
 IF p_rev IS NULL OR n<>p_rev OR n>=2147483646 OR a.status='FORMALIZADO' THEN RETURN 'CONFLITO'; END IF;
 IF p_acao='propor' THEN
  IF papel<>'PROFISSIONAL' THEN RETURN 'PROIBIDO'; END IF;
  IF p_responsabilidades IS NULL OR p_cancelamento IS NULL OR char_length(trim(p_responsabilidades)) NOT BETWEEN 5 AND 2000 OR char_length(trim(p_cancelamento)) NOT BETWEEN 5 AND 2000 THEN RETURN 'INVALIDO'; END IF;
  SELECT nome INTO nome_cliente FROM str_servicos.contas WHERE id=s.cliente_conta_id;
  SELECT nome INTO nome_prestador FROM str_servicos.contas WHERE id=s.prestador_conta_id;
  SELECT nome INTO nome_servico FROM str_servicos.servicos WHERE id=s.servico_id;
  SELECT observacao INTO obs_proposta FROM str_servicos.orcamentos_servico WHERE solicitacao_id=p_id AND status='ENVIADO' AND revisao<o.revisao ORDER BY revisao DESC LIMIT 1;
  dados:=jsonb_build_object('versao_termos',1,'contratante',nome_cliente,'prestador',nome_prestador,'servico',nome_servico,'data',to_char(s.data,'YYYY-MM-DD'),'inicio',to_char(s.inicio,'HH24:MI'),'fim',to_char(s.fim,'HH24:MI'),'endereco',s.endereco,'detalhes',s.detalhes,'mao_obra',o.mao_obra,'materiais',o.materiais,'deslocamento',o.deslocamento,'adicionais',o.adicionais,'desconto',o.desconto,'total',o.total,'condicoes_orcamento',coalesce(obs_proposta,''),'observacao_aceite',o.observacao,'responsabilidades',trim(p_responsabilidades),'cancelamento',trim(p_cancelamento),'pagamento','Diretamente entre as partes; a STR não recebe nem repassa o valor do serviço.');
  INSERT INTO str_servicos.acordos_servico(solicitacao_id,revisao,revisao_orcamento,ator_conta_id,status,snapshot) VALUES(p_id,n+1,o.revisao,p_ator,'PROPOSTO',dados);
 ELSIF p_acao IN ('confirmar','recusar') THEN
  IF papel<>'CLIENTE' THEN RETURN 'PROIBIDO'; END IF;
  IF n=0 OR a.status<>'PROPOSTO' OR a.revisao_orcamento<>o.revisao THEN RETURN 'CONFLITO'; END IF;
  INSERT INTO str_servicos.acordos_servico(solicitacao_id,revisao,revisao_orcamento,ator_conta_id,status,snapshot) VALUES(p_id,n+1,o.revisao,p_ator,CASE WHEN p_acao='confirmar' THEN 'FORMALIZADO' ELSE 'RECUSADO' END,a.snapshot);
 ELSE RETURN 'INVALIDO'; END IF;
 RETURN 'OK';
END $$;
