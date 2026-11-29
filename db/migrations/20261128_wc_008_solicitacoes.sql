-- WC-008: solicitação comercial anterior à contratação. Aplicar somente após homologação.
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE TABLE str_servicos.solicitacoes_servico (
 id uuid PRIMARY KEY,
 cliente_conta_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 prestador_conta_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 profissional_id uuid NOT NULL REFERENCES str_servicos.profissionais(id),
 servico_id uuid NOT NULL REFERENCES str_servicos.servicos(id),
 data date NOT NULL, inicio time(0) NOT NULL, fim time(0) NOT NULL,
 endereco text NOT NULL CHECK (char_length(endereco) BETWEEN 5 AND 300),
 detalhes text NOT NULL CHECK (char_length(detalhes) BETWEEN 5 AND 1000),
 status text NOT NULL DEFAULT 'PENDENTE' CHECK (status IN ('PENDENTE','CONTRAPROPOSTA','ACEITA','RECUSADA','CANCELADA')),
 revisao integer NOT NULL DEFAULT 1 CHECK (revisao > 0),
 criado_em timestamptz NOT NULL DEFAULT now(), atualizado_em timestamptz NOT NULL DEFAULT now(),
 CHECK (cliente_conta_id <> prestador_conta_id), CHECK (inicio < fim),
 CONSTRAINT wc42_sem_conflito EXCLUDE USING gist (prestador_conta_id WITH =, (tsrange(data+inicio,data+fim,'[)')) WITH &&) WHERE (status='ACEITA')
);
CREATE INDEX wc42_cliente ON str_servicos.solicitacoes_servico(cliente_conta_id, criado_em DESC);
CREATE INDEX wc42_prestador ON str_servicos.solicitacoes_servico(prestador_conta_id, criado_em DESC);
CREATE TABLE str_servicos.solicitacoes_eventos (
 solicitacao_id uuid NOT NULL REFERENCES str_servicos.solicitacoes_servico(id),
 revisao integer NOT NULL, ator_conta_id uuid NOT NULL REFERENCES str_servicos.contas(id),
 status text NOT NULL, data date NOT NULL, inicio time(0) NOT NULL, fim time(0) NOT NULL,
 criado_em timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(solicitacao_id,revisao)
);
-- A leitura e a alteração da agenda concorrem pelo mesmo lock de linha.
CREATE FUNCTION str_servicos.wc42_disponivel(p_cliente uuid,p_profissional uuid,p_servico uuid,p_data date,p_inicio time,p_fim time)
RETURNS uuid LANGUAGE plpgsql SET search_path = pg_catalog, str_servicos AS $$
DECLARE a str_servicos.agendas_profissionais%ROWTYPE; agora timestamp := clock_timestamp() AT TIME ZONE 'America/Sao_Paulo';
BEGIN
 IF p_data IS NULL OR p_inicio IS NULL OR p_fim IS NULL OR p_inicio>=p_fim OR p_data+p_inicio<=agora THEN RETURN NULL; END IF;
 SELECT ag.* INTO a FROM str_servicos.agendas_profissionais ag
 JOIN str_servicos.profissionais pr ON pr.conta_id=ag.conta_id
 JOIN str_servicos.contas cp ON cp.id=pr.conta_id
 JOIN str_servicos.profissional_servicos ps ON ps.profissional_id=pr.id
 JOIN str_servicos.servicos s ON s.id=ps.servico_id
 WHERE pr.id=p_profissional AND s.id=p_servico AND s.ativo AND pr.ativo AND pr.status_validacao='APROVADO'
 AND cp.papel='PROFISSIONAL' AND cp.email_confirmado AND cp.id<>p_cliente
 AND EXISTS(SELECT 1 FROM str_servicos.candidaturas_profissionais ca WHERE ca.conta_id=cp.id AND ca.status='APROVADO')
 AND EXISTS(SELECT 1 FROM str_servicos.clientes cl JOIN str_servicos.contas cc ON cc.id=cl.conta_id WHERE cc.id=p_cliente AND cc.papel='CLIENTE' AND cc.email_confirmado AND cl.ativo)
 AND NOT EXISTS(SELECT 1 FROM str_servicos.administradores_str ad WHERE ad.ativo AND ad.conta_id IN (p_cliente,cp.id))
 FOR UPDATE OF ag;
 IF NOT FOUND THEN RETURN NULL; END IF;
 IF a.pausa OR a.bloqueios ? to_char(p_data,'YYYY-MM-DD') THEN RETURN NULL; END IF;
 IF NOT EXISTS(SELECT 1 FROM jsonb_array_elements(a.janelas) j WHERE (j->>'dia')::integer=extract(dow FROM p_data) AND (j->>'inicio')::time<=p_inicio AND (j->>'fim')::time>=p_fim) THEN RETURN NULL; END IF;
 RETURN a.conta_id;
END $$;
CREATE FUNCTION str_servicos.wc42_criar(p_cliente uuid,p_id uuid,p_profissional uuid,p_servico uuid,p_data date,p_inicio time,p_fim time,p_endereco text,p_detalhes text)
RETURNS jsonb LANGUAGE plpgsql SET search_path = pg_catalog, str_servicos AS $$
DECLARE prestador uuid; s str_servicos.solicitacoes_servico%ROWTYPE;
BEGIN
 -- O mesmo identificador permite retomar uma tentativa incerta sem duplicar a solicitação.
 PERFORM pg_advisory_xact_lock(hashtextextended(p_id::text,42));
 SELECT * INTO s FROM str_servicos.solicitacoes_servico WHERE id=p_id;
 IF FOUND THEN
  IF s.cliente_conta_id=p_cliente AND s.profissional_id=p_profissional AND s.servico_id=p_servico AND s.endereco=p_endereco AND s.detalhes=p_detalhes
  AND EXISTS(SELECT 1 FROM str_servicos.solicitacoes_eventos e WHERE e.solicitacao_id=p_id AND e.revisao=1 AND e.data=p_data AND e.inicio=p_inicio AND e.fim=p_fim) THEN
   RETURN jsonb_build_object('codigo','OK','id',s.id,'status',s.status,'revisao',s.revisao);
  END IF;
  RETURN jsonb_build_object('codigo','CONFLITO');
 END IF;
 prestador:=str_servicos.wc42_disponivel(p_cliente,p_profissional,p_servico,p_data,p_inicio,p_fim);
 IF prestador IS NULL THEN RETURN jsonb_build_object('codigo','INDISPONIVEL'); END IF;
 IF EXISTS(SELECT 1 FROM str_servicos.solicitacoes_servico x WHERE x.prestador_conta_id=prestador AND x.status='ACEITA' AND x.data=p_data AND x.inicio<p_fim AND x.fim>p_inicio) THEN RETURN jsonb_build_object('codigo','CONFLITO'); END IF;
 INSERT INTO str_servicos.solicitacoes_servico(id,cliente_conta_id,prestador_conta_id,profissional_id,servico_id,data,inicio,fim,endereco,detalhes)
 VALUES(p_id,p_cliente,prestador,p_profissional,p_servico,p_data,p_inicio,p_fim,p_endereco,p_detalhes) RETURNING * INTO s;
 INSERT INTO str_servicos.solicitacoes_eventos(solicitacao_id,revisao,ator_conta_id,status,data,inicio,fim) VALUES(s.id,s.revisao,p_cliente,s.status,s.data,s.inicio,s.fim);
 RETURN jsonb_build_object('codigo','OK','id',s.id,'status',s.status,'revisao',s.revisao);
END $$;
CREATE FUNCTION str_servicos.wc42_responder(p_ator uuid,p_id uuid,p_revisao integer,p_acao text,p_data date,p_inicio time,p_fim time)
RETURNS jsonb LANGUAGE plpgsql SET search_path = pg_catalog, str_servicos AS $$
DECLARE s str_servicos.solicitacoes_servico%ROWTYPE; novo text; dt date; ini time; fin time; prestador uuid; eh_cliente boolean;
BEGIN
 SELECT * INTO s FROM str_servicos.solicitacoes_servico WHERE id=p_id AND p_ator IN (cliente_conta_id,prestador_conta_id) FOR UPDATE;
 IF NOT FOUND THEN RETURN jsonb_build_object('codigo','NAO_ENCONTRADO'); END IF;
 IF EXISTS(SELECT 1 FROM str_servicos.administradores_str ad WHERE ad.conta_id=p_ator AND ad.ativo) THEN RETURN jsonb_build_object('codigo','PROIBIDO'); END IF;
 IF s.revisao<>p_revisao THEN RETURN jsonb_build_object('codigo','CONFLITO'); END IF;
 eh_cliente:=s.cliente_conta_id=p_ator; dt:=s.data; ini:=s.inicio; fin:=s.fim;
 IF NOT eh_cliente AND s.status='PENDENTE' AND p_acao='aceitar' THEN novo:='ACEITA';
 ELSIF NOT eh_cliente AND s.status='PENDENTE' AND p_acao='recusar' THEN novo:='RECUSADA';
 ELSIF NOT eh_cliente AND s.status='PENDENTE' AND p_acao='contrapropor' THEN novo:='CONTRAPROPOSTA';dt:=p_data;ini:=p_inicio;fin:=p_fim;
 ELSIF eh_cliente AND s.status='CONTRAPROPOSTA' AND p_acao='confirmar' THEN novo:='ACEITA';
 ELSIF eh_cliente AND s.status='CONTRAPROPOSTA' AND p_acao='recusar' THEN novo:='RECUSADA';
 ELSIF p_acao='cancelar' AND s.status IN ('PENDENTE','CONTRAPROPOSTA','ACEITA') THEN novo:='CANCELADA';
 ELSE RETURN jsonb_build_object('codigo','PROIBIDO'); END IF;
 IF novo IN ('ACEITA','CONTRAPROPOSTA') THEN
  prestador:=str_servicos.wc42_disponivel(s.cliente_conta_id,s.profissional_id,s.servico_id,dt,ini,fin);
  IF prestador IS DISTINCT FROM s.prestador_conta_id THEN RETURN jsonb_build_object('codigo','INDISPONIVEL'); END IF;
  IF EXISTS(SELECT 1 FROM str_servicos.solicitacoes_servico x WHERE x.id<>s.id AND x.prestador_conta_id=prestador AND x.status='ACEITA' AND x.data=dt AND x.inicio<fin AND x.fim>ini) THEN RETURN jsonb_build_object('codigo','CONFLITO'); END IF;
 END IF;
 BEGIN
  UPDATE str_servicos.solicitacoes_servico SET status=novo,data=dt,inicio=ini,fim=fin,revisao=revisao+1,atualizado_em=now() WHERE id=s.id RETURNING * INTO s;
 EXCEPTION WHEN exclusion_violation THEN RETURN jsonb_build_object('codigo','CONFLITO'); END;
 INSERT INTO str_servicos.solicitacoes_eventos(solicitacao_id,revisao,ator_conta_id,status,data,inicio,fim) VALUES(s.id,s.revisao,p_ator,s.status,s.data,s.inicio,s.fim);
 RETURN jsonb_build_object('codigo','OK','id',s.id,'status',s.status,'revisao',s.revisao);
END $$;
