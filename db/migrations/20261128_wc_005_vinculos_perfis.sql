-- WC-005: vínculos de perfis. Preparada; aplicar somente em HML validada.
-- Sem backfill por nome/e-mail e sem alterar registros legados.
BEGIN;
ALTER TABLE str_servicos.clientes ADD COLUMN conta_id UUID
  REFERENCES str_servicos.contas(id) ON DELETE RESTRICT;
CREATE UNIQUE INDEX clientes_conta_id_unico ON str_servicos.clientes(conta_id);
ALTER TABLE str_servicos.profissionais ADD COLUMN conta_id UUID
  REFERENCES str_servicos.contas(id) ON DELETE RESTRICT;
CREATE UNIQUE INDEX profissionais_conta_id_unico ON str_servicos.profissionais(conta_id);

CREATE FUNCTION str_servicos.validar_vinculo_perfil() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE papel_conta text;
BEGIN
  IF TG_OP = 'UPDATE' AND OLD.conta_id IS NOT NULL
     AND OLD.conta_id IS DISTINCT FROM NEW.conta_id THEN
    RAISE EXCEPTION 'Vinculo de conta imutavel' USING ERRCODE = '23514';
  END IF;
  IF NEW.conta_id IS NULL THEN RETURN NEW; END IF;
  SELECT papel INTO papel_conta FROM str_servicos.contas
    WHERE id = NEW.conta_id FOR SHARE;
  IF papel_conta IS NULL OR
     (TG_TABLE_NAME = 'clientes' AND papel_conta <> 'CLIENTE') OR
     (TG_TABLE_NAME = 'profissionais' AND papel_conta <> 'PROFISSIONAL') THEN
    RAISE EXCEPTION 'Papel incompativel com perfil' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER clientes_validar_conta BEFORE INSERT OR UPDATE OF conta_id
 ON str_servicos.clientes FOR EACH ROW EXECUTE FUNCTION str_servicos.validar_vinculo_perfil();
CREATE TRIGGER profissionais_validar_conta BEFORE INSERT OR UPDATE OF conta_id
 ON str_servicos.profissionais FOR EACH ROW EXECUTE FUNCTION str_servicos.validar_vinculo_perfil();

CREATE FUNCTION str_servicos.proteger_papel_vinculado() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.papel IS DISTINCT FROM OLD.papel AND (
   EXISTS(SELECT 1 FROM str_servicos.clientes WHERE conta_id = OLD.id) OR
   EXISTS(SELECT 1 FROM str_servicos.profissionais WHERE conta_id = OLD.id)) THEN
   RAISE EXCEPTION 'Conta vinculada nao pode trocar papel' USING ERRCODE = '23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER contas_proteger_papel BEFORE UPDATE OF papel ON str_servicos.contas
 FOR EACH ROW EXECUTE FUNCTION str_servicos.proteger_papel_vinculado();

CREATE FUNCTION str_servicos.sincronizar_status_profissional() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
 IF TG_TABLE_NAME = 'candidaturas_profissionais' THEN
   UPDATE str_servicos.profissionais SET
     status_validacao = CASE NEW.status WHEN 'APROVADO' THEN 'APROVADO'
       WHEN 'REJEITADO' THEN 'REPROVADO' WHEN 'SUSPENSO' THEN 'SUSPENSO' ELSE 'PENDENTE' END,
     ativo = NEW.status = 'APROVADO' AND EXISTS (
       SELECT 1 FROM str_servicos.contas WHERE id = NEW.conta_id AND email_confirmado),
     atualizado_em = now()
   WHERE conta_id = NEW.conta_id;
 ELSE
   UPDATE str_servicos.profissionais p SET
     ativo = NEW.email_confirmado AND p.status_validacao = 'APROVADO' AND EXISTS (
       SELECT 1 FROM str_servicos.candidaturas_profissionais ca
       WHERE ca.conta_id = NEW.id AND ca.status = 'APROVADO'),
     atualizado_em = now()
   WHERE p.conta_id = NEW.id;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER candidaturas_sincronizar_perfil AFTER UPDATE OF status
 ON str_servicos.candidaturas_profissionais FOR EACH ROW
 EXECUTE FUNCTION str_servicos.sincronizar_status_profissional();
CREATE TRIGGER contas_sincronizar_email AFTER UPDATE OF email_confirmado
 ON str_servicos.contas FOR EACH ROW
 EXECUTE FUNCTION str_servicos.sincronizar_status_profissional();
COMMIT;
