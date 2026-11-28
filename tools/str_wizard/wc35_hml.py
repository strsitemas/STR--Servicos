"""Ficha e anexos privados: WC006 e verificação integrada somente no HML conhecido."""
from pathlib import Path
import json,re,secrets,tempfile,uuid,time,hashlib
from .core import Blocked,RETRY,digest,atomic_json
from .wc32_hml import HMLIntegracao
from .wc30 import PROJECT,HML,SCOPE
BASE='c3b85109a13d3b2ce77ba6f69b146ad4edc54f73'
ADMIN_EMAIL='strsitemas@gmail.com'
TABLES=['dossies_profissionais','anexos_profissionais','eventos_dossie','administradores_str']

class CadastroHML(HMLIntegracao):
 def __init__(self,ctx,logs,fp):
  old=json.loads((Path(logs)/'core/state/wc34-catalogo.json').read_text())
  if old.get('complete') is not True or old.get('closure',{}).get('commit')!=BASE:raise Blocked('WC34 não concluído no checkpoint esperado')
  origin=old['hml'];ctx.state.setdefault('hml',{'base':origin['base'],'old_id':origin['deployment_id'],'old_url':origin['new_url'],'projectId':origin['projectId']})
  super().__init__(ctx,logs,fp)
  self.private_path=Path.home()/'.config/str-servicos/wc35-fixtures.json'
  self.key_path=Path.home()/'.config/str-servicos/wc35-seguranca.json'
  self.plan=json.loads((self.package/'wc35-sql.json').read_text());self.backup_name='backup-str-wc006-'+self.plan['sha256'][:12]
 def authorizer(self,args):
  if super().authorizer(args):return True
  if args[:3]==['neon','branches','create']:
   expected=['neon','branches','create','--project-id',PROJECT,'--parent',HML,'--name',self.backup_name,'--no-compute','--no-secrets','--output','json']
   return args==expected
  if args[:3]==['vercel','env','add']:
   return args==['vercel','env','add','STR_DOCUMENTS_ENCRYPTION_KEY','--environment','preview','--type','secret','--sensitive','--yes','--scope',SCOPE]
  if args[:2]==['vercel','curl']:
   return bool(self.fixture) and '--scope' in args and args[args.index('--scope')+1]==SCOPE and '--deployment' in args and args[args.index('--deployment')+1]==self.info.get('new_url') and args[2].split('?')[0] in ['/api/wizard/dossie','/api/wizard/str','/api/wizard/apresentacao-profissional'] and '--request' in args and args[args.index('--request')+1] in ['POST','PUT','PATCH','DELETE']
  return False
 def migration_state(self):
  rows=self.db("SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-006') AS sha,(SELECT count(*)::int FROM information_schema.tables WHERE table_schema='str_servicos' AND table_name=ANY($1::text[])) AS tables",[TABLES])[0]
  if rows['sha']==self.plan['sha256'] and rows['tables']==4:return 'APLICADO'
  if rows['sha'] is None and rows['tables']==0:return 'PRISTINO'
  raise Blocked('WC006 parcial ou divergente; nenhuma DDL adicional')
 def backup(self):
  self.ctx.probe('neon-backup',['neon','--version'],['neon','branches','create','--help'],['--parent','--name','--no-compute','--no-secrets'])
  def branches():return json.loads(self.ctx.command(['neon','branches','list','--project-id',PROJECT,'--output','json']).stdout)
  def confirm():
   found=[b for b in branches() if b.get('name')==self.backup_name]
   if not found:return RETRY
   if len(found)!=1 or found[0].get('parent_id')!=HML:raise Blocked('Backup WC006 com origem divergente')
   if found[0].get('current_state')=='ready':return {'id':found[0]['id'],'name':self.backup_name,'parent':HML}
   raise Blocked('Backup WC006 ainda preparando; retome o mesmo wizard')
  def create():
   if confirm() is not RETRY:return confirm()
   self.ctx.command(['neon','branches','create','--project-id',PROJECT,'--parent',HML,'--name',self.backup_name,'--no-compute','--no-secrets','--output','json'],effect='hml_write')
   for _ in range(20):
    found=[b for b in branches() if b.get('name')==self.backup_name]
    if found and found[0].get('current_state')=='ready':return confirm()
    time.sleep(1)
   raise Blocked('Backup ainda preparando; migração não iniciada')
  return self.ctx.step('backup_neon_wc006',self.plan['sha256'],create,effect='hml_write',reconcile=lambda _:confirm())
 def migrate(self):
  def confirm():return {'sha256':self.plan['sha256'],'reconciled':True} if self.migration_state()=='APLICADO' else RETRY
  def apply():
   if confirm() is not RETRY:return confirm()
   statements=[{'sql':"SET LOCAL lock_timeout='5s'"},{'sql':"SET LOCAL statement_timeout='30s'"},{'sql':"SELECT pg_advisory_xact_lock(hashtext('STR-WC-006'))"}]
   statements += [{'sql':s} for s in self.plan['statements']]
   statements += [{'sql':"INSERT INTO str_servicos.wizard_migrations(codigo,sha256) VALUES('WC-006',$1)",'params':[self.plan['sha256']]},{'sql':'SELECT 1 AS applied'}]
   self.db(statements=statements,write=True)
   if confirm() is RETRY:raise Blocked('WC006 não confirmada')
   return {'sha256':self.plan['sha256']}
  return self.ctx.step('migracao_wc006',self.plan['sha256'],apply,effect='hml_write',reconcile=lambda _:confirm())
 def configure_key(self):
  self.ctx.probe('vercel-env-add',['vercel','--version'],['vercel','env','add','--help'],['--environment','--type','--sensitive'])
  listing_result=self.vc(['env','list','--environment','preview']);listing=listing_result.stdout+listing_result.stderr
  exists=bool(re.search(r'(?<![A-Z0-9_])STR_DOCUMENTS_ENCRYPTION_KEY(?![A-Z0-9_])',listing))
  if self.key_path.is_symlink() or any(p.is_symlink() for p in self.key_path.parents):raise Blocked('Arquivo privado simbólico')
  if self.key_path.exists():
   key=json.loads(self.key_path.read_text()).get('key','')
   if not re.fullmatch(r'[a-f0-9]{64}',key):raise Blocked('Chave privada local inválida; não substituir')
  else:
   if exists:raise Blocked('Chave remota já existe sem cópia local conhecida; não rotacionar')
   key=secrets.token_hex(32);atomic_json(self.key_path,{'key':key,'projectId':self.info['projectId'],'branch':HML})
  private=json.loads(self.key_path.read_text())
  if private['projectId']!=self.info['projectId'] or private['branch']!=HML:raise Blocked('Chave pertence a outro contexto')
  self.key_path.chmod(0o600);self.ctx.redactor.add(key)
  backup=self.key_path.parent/'backups'/('wc35-seguranca-'+digest(key.encode())[:16]+'.json')
  if backup.exists():
   if backup.is_symlink() or json.loads(backup.read_text())!=private:raise Blocked('Cópia privada da chave divergiu; não substituir')
  else:atomic_json(backup,private)
  fingerprint=digest(key.encode())
  def configure():
   if not exists:self.vc(['env','add','STR_DOCUMENTS_ENCRYPTION_KEY','--environment','preview','--type','secret','--sensitive','--yes'],input=key+'\n',effect='hml_write')
   return {'registered':True,'key_fingerprint':fingerprint}
  def reconcile(_):
   result=self.vc(['env','list','--environment','preview']);found=result.stdout+result.stderr
   return {'registered':True,'key_fingerprint':fingerprint} if re.search(r'\bSTR_DOCUMENTS_ENCRYPTION_KEY\b',found) else RETRY
  entry=self.ctx.state['steps'].get('chave_anexos_preview',{})
  if entry.get('status')=='passed' and not exists:raise Blocked('Chave Preview foi removida após aprovação; não recriar silenciosamente')
  self.ctx.step('chave_anexos_preview',fingerprint,configure,effect='hml_write',reconcile=reconcile)
 def grant_admin(self):
  def read():return self.db('SELECT id,email,email_confirmado,senha_hash FROM str_servicos.contas WHERE lower(email)=$1',[ADMIN_EMAIL])
  def check():
   rows=read()
   if len(rows)>1:raise Blocked('Identidade administrativa ambígua')
   if not rows:return RETRY
   member=self.db('SELECT ativo FROM str_servicos.administradores_str WHERE conta_id=$1',[rows[0]['id']])
   if member and member[0]['ativo'] is True:return {'email':ADMIN_EMAIL,'account_id':rows[0]['id'],'granted':True}
   if member:raise Blocked('Administração desativada anteriormente; não reativar automaticamente')
   return RETRY
  def create():
   rows=read()
   if not rows:
    identifier=str(uuid.uuid4());self.db('INSERT INTO str_servicos.contas(id,nome,email,senha_hash,papel,email_confirmado) VALUES($1,$2,$3,$4,\'CLIENTE\',false) ON CONFLICT DO NOTHING',[identifier,'Administração STR',ADMIN_EMAIL,'bootstrap-disabled-'+secrets.token_hex(32)],write=True)
    rows=read()
   if len(rows)!=1:raise Blocked('Conta administrativa não identificada')
   self.db('INSERT INTO str_servicos.administradores_str(conta_id,senha_inicial_hash) VALUES($1,$2) ON CONFLICT DO NOTHING',[rows[0]['id'],None if rows[0]['email_confirmado'] else digest(rows[0]['senha_hash'].encode())],write=True)
   result=check()
   if result is RETRY:raise Blocked('Permissão administrativa não confirmada')
   return result
  return self.ctx.step('administrador_str',digest({'email':ADMIN_EMAIL,'project':self.info['projectId']}),create,effect='hml_write',reconcile=lambda _:check())
 def new_fixture(self):
  f=super().new_fixture();f['service_name']='WC35 fixture '+f['nonce']
  for i,a in enumerate(f['accounts']):a.update(name='WC35 fixture '+f['nonce']+' '+str(i),email='wc35-'+f['nonce']+'-'+str(i)+'@example.invalid',role='CLIENTE' if i==0 else 'PROFISSIONAL')
  return f
 def validate_fixture(self,f):
  if not re.fullmatch(r'[a-f0-9]{16}',str(f.get('nonce',''))) or len(f.get('accounts',[]))!=3 or f.get('service_name')!='WC35 fixture '+f['nonce']:raise Blocked('Fixture WC35 inválida')
  uuid.UUID(f['service'])
  ids=[]
  for i,a in enumerate(f['accounts']):
   uuid.UUID(a['id']);uuid.UUID(a['profile']);ids.extend([a['id'],a['profile']])
   if a['name']!='WC35 fixture '+f['nonce']+' '+str(i) or a['email']!='wc35-'+f['nonce']+'-'+str(i)+'@example.invalid' or a['role']!=('CLIENTE' if i==0 else 'PROFISSIONAL') or not re.fullmatch(r'[a-f0-9]{64}',a['session']):raise Blocked('Identidade fixture WC35 inválida')
  if len(set(ids+[f['service']]))!=7:raise Blocked('IDs repetidos na fixture')
 def prepare_statements(self,f):
  s=super().prepare_statements(f);p=f['accounts'][1];admin=f['accounts'][2]
  s.extend([{'sql':"UPDATE str_servicos.candidaturas_profissionais SET status='PENDENTE' WHERE conta_id=$1",'params':[p['id']]},{'sql':"INSERT INTO str_servicos.candidaturas_profissionais(conta_id,cidade,uf,especialidade) VALUES($1,'Salto','SP','WC35')",'params':[admin['id']]},{'sql':"INSERT INTO str_servicos.profissionais(id,conta_id,nome_exibicao,cidade,uf) VALUES($1,$2,$3,'Salto','SP')",'params':[admin['profile'],admin['id'],admin['name']]},{'sql':'INSERT INTO str_servicos.administradores_str(conta_id) VALUES($1)','params':[admin['id']]},{'sql':'SELECT 1 AS prepared'}]);return s
 def cleanup(self,f):
  self.validate_fixture(f)
  # Remova primeiro somente os dossiês das identidades fictícias exatas;
  # a auditoria referencia também o ator, e não pode sobreviver à fixture.
  for a in f['accounts']:
   rows=self.db('SELECT id,nome,email,papel FROM str_servicos.contas WHERE id=$1 OR email=$2',[a['id'],a['email']])
   if rows and rows!=[{'id':a['id'],'nome':a['name'],'email':a['email'],'papel':a['role']}]:raise Blocked('Identidade divergente; dossiê preservado')
  statements=[]
  for a in f['accounts']:
   statements.append({'sql':'DELETE FROM str_servicos.dossies_profissionais d USING str_servicos.contas c WHERE d.conta_id=c.id AND c.id=$1 AND c.nome=$2 AND c.email=$3 AND c.papel=$4','params':[a['id'],a['name'],a['email'],a['role']]})
  statements.append({'sql':'SELECT 1 AS cleaned'})
  self.db(statements=statements,write=True)
  super().cleanup(f)
 def request(self,route,status,sid=None,method='GET',payload=None,raw=None,revisao=None):
  path=route.split('?')[0]
  if path not in ['/api/wizard/dossie','/api/wizard/str','/api/wizard/apresentacao-profissional','/api/wizard/profissionais','/api/catalogo']:raise Blocked('Rota WC35 não permitida')
  if sid is not None and (not self.fixture or sid not in [a['session'] for a in self.fixture['accounts']]):raise Blocked('Sessão fora das fixtures')
  if method!='GET':
   if not self.fixture or sid is None:raise Blocked('Mutação HTTP fora das fixtures')
   if path=='/api/wizard/str' and ('conta='+self.fixture['accounts'][1]['id']) not in route:raise Blocked('Decisão fora da própria fixture')
  with tempfile.TemporaryDirectory(prefix='str-wc35-http-') as tmp:
   tmp=Path(tmp);body=tmp/'body';args=['curl',route,'--deployment',self.info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request',method,'--output',str(body),'--write-out','WC_HTTP:%{http_code}']
   if method!='GET':args+=['--header','Origin: '+self.info['new_url']]
   if raw is not None or payload is not None:
    content=tmp/'payload';content.write_bytes(raw if raw is not None else json.dumps(payload).encode());content.chmod(0o600)
    args+=['--header','Content-Type: '+('application/octet-stream' if raw is not None else 'application/json'),'--data-binary','@'+str(content)]
   if revisao is not None:args+=['--header','X-STR-Revisao: '+str(revisao)]
   if sid:
    self.ctx.redactor.add(sid);cookie=tmp/'cookie';cookie.write_text('Cookie: str_wc_session='+sid+'\n');cookie.chmod(0o600);args+=['--header','@'+str(cookie)]
   r=self.vc(args,effect='hml_write' if method!='GET' else 'read',timeout=60);codes=re.findall(r'WC_HTTP:(\d{3})',r.stdout)
   if not codes or int(codes[-1])!=status or not body.is_file():raise Blocked(path+': HTTP esperado '+str(status)+', recebido '+(codes[-1] if codes else 'desconhecido'))
   b=body.read_bytes()
   if b.startswith(b'{') or b.startswith(b'['):
    try:return json.loads(b)
    except ValueError:raise Blocked('JSON inválido') from None
   return b
 def verify(self):
  def reconcile(_):
   if self.private_path.exists():
    if self.private_path.is_symlink():raise Blocked('Fixture privada simbólica')
    f=json.loads(self.private_path.read_text());self.validate_fixture(f);self.cleanup(f);self.private_path.unlink()
   return RETRY
  def action():
   reconcile(None);f=self.new_fixture();self.validate_fixture(f);atomic_json(self.private_path,f);self.fixture=f
   for a in f['accounts']:self.ctx.redactor.add(a['session'])
   try:
    self.db(statements=self.prepare_statements(f),write=True)
    c,p,a=f['accounts'];own='/api/wizard/dossie';panel='/api/wizard/str?conta='+p['id']
    self.request(own,401);self.request(own,403,c['session']);self.request('/api/wizard/str',403,p['session']);self.request('/api/wizard/str',200,a['session'])
    d=self.request(own+'?conta='+a['id'],200,p['session'])['dossie']
    if d['dados'] is not None:raise Blocked('Fixture nova já contém ficha')
    fields={'nomeCompleto':p['name'],'nascimento':'1980-01-02','telefone':'11999990000','cep':'13320000','endereco':'Rua WC35 fixture, 1','bairro':'Fixture','cidade':'Salto','uf':'SP','regioes':'Salto fixture','experiencia':'Experiência fictícia WC35 '+f['nonce'],'qualificacoes':'Somente teste técnico','privacidade':True,'referenciasDisponiveis':False}
    self.request(own,404,p['session'],method='POST',payload={'acao':'ENVIAR','revisao':0})
    d=self.request(own,200,p['session'],method='PUT',payload={'revisao':0,'dados':fields,'conta_id':a['id'],'status':'APROVADO'})['dossie']
    encrypted=self.db('SELECT dados_cifrados FROM str_servicos.dossies_profissionais WHERE conta_id=$1',[p['id']])[0]['dados_cifrados']
    if fields['endereco'] in encrypted or fields['experiencia'] in encrypted:raise Blocked('Ficha persistida em claro')
    key=json.loads(self.key_path.read_text())['key']
    script="const c=require('node:crypto');let x='';process.stdin.on('data',b=>x+=b);process.stdin.on('end',()=>{try{const v=JSON.parse(x),b=Buffer.from(v.cipher,'base64'),d=c.createDecipheriv('aes-256-gcm',Buffer.from(v.key,'hex'),b.subarray(0,12));d.setAAD(Buffer.from(v.aad));d.setAuthTag(b.subarray(-16));const j=JSON.parse(Buffer.concat([d.update(b.subarray(12,-16)),d.final()]).toString());process.stdout.write(JSON.stringify({ok:j.experiencia===v.expected}));}catch{process.stdout.write(JSON.stringify({ok:false}));}})"
    check=self.ctx.command(['node','-e',script],input=json.dumps({'key':key,'cipher':encrypted,'aad':'ficha:'+p['id'],'expected':fields['experiencia']}))
    if json.loads(check.stdout).get('ok') is not True:raise Blocked('Chave local não corresponde ao Preview; alias não será alterado')

    if self.request(own,200,a['session'])['dossie']['dados'] is not None:raise Blocked('Ficha vazou para outra conta')
    self.ctx.log('PASS | ficha privada, identidade pela sessão e administração restrita; dados cifrados no banco')
    self.request(own,400,p['session'],method='POST',payload={'acao':'ENVIAR','revisao':d['revisao']})
    self.request(own,409,p['session'],method='PUT',payload={'revisao':0,'dados':fields})
    self.request(own+'?anexo=FOTO',400,p['session'],method='POST',raw=b'<script>fixture</script>',revisao=d['revisao'])
    # PNG 1x1 real. Todos os documentos desta execução são fixtures, nunca documentos pessoais.
    import base64
    png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aG2kAAAAASUVORK5CYII=')
    for tipo in ['FOTO','IDENTIDADE_FRENTE','IDENTIDADE_VERSO','ANTECEDENTES']:
     d=self.request(own+'?anexo='+tipo,200,p['session'],method='POST',raw=png,revisao=d['revisao'])['dossie']
    private_file=self.request(own+'?anexo=FOTO',200,p['session'])
    if private_file!=png:raise Blocked('Integridade do anexo não confirmada')
    self.request(own+'?anexo=FOTO&conta='+p['id'],404,a['session'])
    d=self.request(own,200,p['session'],method='POST',payload={'acao':'ENVIAR','revisao':d['revisao']})['dossie']
    self.request(own+'?anexo=FOTO',409,p['session'],method='DELETE',payload={'revisao':d['revisao']})
    self.request(panel,409,a['session'],method='PATCH',payload={'acao':'APROVADO','revisao':d['revisao'],'nota':'Fixture sem conferência'})
    d=self.request(panel,200,a['session'],method='PATCH',payload={'acao':'CORRECAO','revisao':d['revisao'],'nota':'WC35: confira a legibilidade da foto fixture'})['dossie']
    if self.request(own,200,p['session'])['dossie']['etapa']!='CORRECAO':raise Blocked('Pendência não disponível ao candidato')
    d=self.request(own+'?anexo=FOTO',200,p['session'],method='POST',raw=png,revisao=d['revisao'])['dossie']
    d=self.request(own,200,p['session'],method='POST',payload={'acao':'ENVIAR','revisao':d['revisao']})['dossie']
    for tipo in ['FOTO','IDENTIDADE_FRENTE','IDENTIDADE_VERSO','ANTECEDENTES']:
     if self.request(panel+'&anexo='+tipo,200,a['session'])!=png:raise Blocked('Download administrativo divergente')
     d=self.request(panel,200,a['session'],method='PATCH',payload={'acao':'ACEITAR_ANEXO','tipo':tipo,'revisao':d['revisao'],'nota':'WC35 fixture conferida'})['dossie']
    self.ctx.log('PASS | anexos privados, integridade, bloqueio de edição durante análise e correções integradas')
    d=self.request(panel,200,a['session'],method='PATCH',payload={'acao':'APROVADO','revisao':d['revisao'],'nota':'WC35 fixture aprovada após conferência'})['dossie']
    selected='/api/wizard/profissionais?servico='+f['service']+'&id='+p['profile']
    self.request(selected,200,c['session'])
    d=self.request(panel,200,a['session'],method='PATCH',payload={'acao':'SUSPENSO','revisao':d['revisao'],'nota':'WC35 suspensão técnica fixture'})['dossie']
    self.request(selected,404,c['session'])
    audit=self.db('SELECT count(*)::int AS n FROM str_servicos.eventos_dossie WHERE conta_id=$1 AND ator_id=$2',[p['id'],a['id']])[0]['n']
    if audit<6:raise Blocked('Auditoria da avaliação não confirmada')
    self.ctx.log('PASS | aprovação exige conferência; decisão auditada ativa perfil existente; suspensão retira oferta')
   finally:
    self.cleanup(f);self.fixture=None;self.private_path.unlink(missing_ok=True);self.ctx.log('PASS | contas, fichas, anexos e sessões fictícias removidos; candidatos reais preservados')
   return {'private_documents':True,'admin_review':True,'correction':True,'fixtures':'removed','no_email':True}
  return self.ctx.step('cadastro_documental_hml',digest({'deployment':self.info['deployment_id'],'source':self.fp,'module':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}),action,effect='hml_write',reconcile=reconcile)
