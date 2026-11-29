from pathlib import Path
from contextlib import ExitStack
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
import json,sys,re,uuid,tempfile,os,time
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,atomic_json,close_local
from .wc32_hml import HMLIntegracao
from .wc41_hml import PainelHML
from .wc30 import PROJECT,HML,SCOPE,CONFIGS
BASE='454c04c0ece0fee72523d7fbd8bec96aee5ec9b6'
SQL='db/migrations/20261128_wc_008_solicitacoes.sql'
LOCKS=['wc44-integracao','wc43-vitrines-local','wc42-solicitacoes-local','wc41-persistencia','wc40-agenda','wc39-tomador','wc38-logout','wc37-confirmacao','wc36-painel','wc35-candidaturas','wc34-catalogo','wc33-visual','wc32-integracao','wc31-local','wc30-hml','wc29-core-v1']
class Bridge(HMLIntegracao):
 def __init__(self,ctx,logs,fp):
  prev=json.loads((Path(logs)/'core/state/wc41-persistencia.json').read_text())
  if not prev.get('complete') or prev['closure']['commit']!='80445049ce0e6fa34cb14f432683696a9e982820':raise Blocked('WC41 não confirmado')
  o=prev['hml'];ctx.state.setdefault('hml',{'base':o['base'],'old_id':o['deployment_id'],'old_url':o['new_url'],'projectId':o['projectId']})
  super().__init__(ctx,logs,fp)
  self.plan=json.loads((self.package/'wc44-sql.json').read_text());self.backup_name='backup-str-wc008-'+self.plan['sha256'][:12];self.private_path=Path.home()/'.config/str-servicos/wc44-fixtures.json'
  if hash_file(self.root/SQL)!=self.plan['sha256']:raise Blocked('SQL WC008 divergiu')
 def authorizer(self,args):
  if super().authorizer(args):return True
  if args==['neon','branches','create','--project-id',PROJECT,'--parent',HML,'--name',self.backup_name,'--no-compute','--no-secrets','--output','json']:return True
  return bool(self.fixture and args[:3]==['vercel','curl','/api/wizard/solicitacoes'] and '--request' in args and args[args.index('--request')+1]=='POST' and '--deployment' in args and args[args.index('--deployment')+1]==self.info.get('new_url') and args[-2:]==['--scope',SCOPE])
 def migration_state(self):
  r=self.db("SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-008') AS sha, to_regclass('str_servicos.solicitacoes_servico') IS NOT NULL AS tabela, to_regclass('str_servicos.solicitacoes_eventos') IS NOT NULL AS eventos, (SELECT count(*)::int FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='str_servicos' AND p.proname IN ('wc42_criar','wc42_responder','wc42_disponivel')) AS funcoes, EXISTS(SELECT 1 FROM pg_constraint WHERE conrelid=to_regclass('str_servicos.solicitacoes_servico') AND conname='wc42_sem_conflito' AND contype='x') AS conflito")[0]
  if r['sha']==self.plan['sha256'] and r['tabela'] and r['eventos'] and r['funcoes']==3 and r['conflito']:return 'APLICADO'
  if r['sha'] is None and not r['tabela'] and not r['eventos'] and r['funcoes']==0:return 'PRISTINO'
  raise Blocked('WC008 parcial ou divergente')
 def backup(self):
  self.ctx.probe('neon-backup',['neon','--version'],['neon','branches','create','--help'],['--parent','--name','--no-compute','--no-secrets'])
  def branches():return json.loads(self.ctx.command(['neon','branches','list','--project-id',PROJECT,'--output','json']).stdout)
  def confirm():
   found=[b for b in branches() if b.get('name')==self.backup_name]
   if not found:return RETRY
   if len(found)!=1 or found[0].get('parent_id')!=HML:raise Blocked('Backup WC008 com origem divergente')
   if found[0].get('current_state')=='ready':return {'id':found[0]['id'],'name':self.backup_name,'parent':HML}
   raise Blocked('Backup WC008 ainda preparando; retome o mesmo wizard')
  def create():
   if confirm() is not RETRY:return confirm()
   self.ctx.command(['neon','branches','create','--project-id',PROJECT,'--parent',HML,'--name',self.backup_name,'--no-compute','--no-secrets','--output','json'],effect='hml_write')
   for _ in range(20):
    found=[b for b in branches() if b.get('name')==self.backup_name]
    if found and found[0].get('current_state')=='ready':return confirm()
    time.sleep(1)
   raise Blocked('Backup ainda preparando; migração não iniciada')
  return self.ctx.step('backup_neon_wc008',self.plan['sha256'],create,effect='hml_write',reconcile=lambda _:confirm())
 def migrate(self):
  def confirm():return {'sha256':self.plan['sha256'],'reconciled':True} if self.migration_state()=='APLICADO' else RETRY
  def apply():
   if confirm() is not RETRY:return confirm()
   statements=[{'sql':"SET LOCAL lock_timeout='5s'"},{'sql':"SET LOCAL statement_timeout='30s'"},{'sql':"SELECT pg_advisory_xact_lock(hashtext('STR-WC-008'))"}]
   statements += [{'sql':s} for s in self.plan['statements']]
   statements += [{'sql':"INSERT INTO str_servicos.wizard_migrations(codigo,sha256) VALUES('WC-008',$1)",'params':[self.plan['sha256']]},{'sql':'SELECT 1 AS applied'}]
   self.db(statements=statements,write=True)
   if confirm() is RETRY:raise Blocked('WC008 não confirmada')
   return {'sha256':self.plan['sha256']}
  return self.ctx.step('migracao_wc008',self.plan['sha256'],apply,effect='hml_write',reconcile=lambda _:confirm())
 def request(self,route,status,sid=None,payload=None,html=False):
  if route.split('?')[0] not in ['/contratar','/wizard/profissional','/wizard/solicitacoes','/api/wizard/solicitacoes','/api/wizard/disponibilidade']:raise Blocked('Rota fora da integração')
  if sid and (not self.fixture or sid not in [a['session'] for a in self.fixture['accounts']]):raise Blocked('Sessão fora da fixture')
  if payload is not None and (route!='/api/wizard/solicitacoes' or not sid or payload.get('id') not in self.fixture['requests']):raise Blocked('Escrita fora da fixture')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);body=p/'body';args=['curl',route,'--deployment',self.info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request','POST' if payload is not None else 'GET','--output',str(body),'--write-out','WC_HTTP:%{http_code}']
   if sid:
    cookie=p/'cookie';cookie.write_text('Cookie: str_wc_session='+sid+'\n');cookie.chmod(0o600);args+=['--header','@'+str(cookie)]
   if payload is not None:
    data=p/'data';data.write_text(json.dumps(payload));data.chmod(0o600);args+=['--header','Origin: '+self.info['new_url'],'--header','Content-Type: application/json','--data-binary','@'+str(data)]
   r=self.vc(args,effect='hml_write' if payload is not None else 'read',timeout=60);codes=re.findall(r'WC_HTTP:(\d{3})',r.stdout)
   if not codes or int(codes[-1]) not in ([status] if isinstance(status,int) else status):raise Blocked(route.split('?')[0]+': HTTP esperado '+str(status)+', recebido '+(codes[-1] if codes else '?'))
   return (int(codes[-1]),body.read_text() if html else json.loads(body.read_text()))
 def validate_fixture(self,f):
  super().validate_fixture(f)
  if len(f.get('requests',[]))!=4 or len(set(f['requests']))!=4:raise Blocked('IDs de solicitações inválidos')
  for i in f['requests']:uuid.UUID(i)
 def cleanup(self,f):
  self.validate_fixture(f);c,p,_=f['accounts'];ids=f['requests']
  rows=self.db('SELECT id,cliente_conta_id,prestador_conta_id,profissional_id,servico_id FROM str_servicos.solicitacoes_servico WHERE id=ANY($1::uuid[])',[ids])
  for r in rows:
   if r['cliente_conta_id']!=c['id'] or r['prestador_conta_id']!=p['id'] or r['profissional_id']!=p['profile'] or r['servico_id']!=f['service']:raise Blocked('Solicitação fora da fixture')
  self.db(statements=[{'sql':'DELETE FROM str_servicos.solicitacoes_eventos WHERE solicitacao_id=ANY($1::uuid[])','params':[ids]},{'sql':'DELETE FROM str_servicos.solicitacoes_servico WHERE id=ANY($1::uuid[])','params':[ids]},{'sql':'SELECT 1'}],write=True)
  super().cleanup(f)
 def verify(self):
  def clean(_):
   if self.private_path.exists():
    if self.private_path.is_symlink():raise Blocked('Fixture simbólica')
    f=json.loads(self.private_path.read_text());self.cleanup(f);self.private_path.unlink()
   return RETRY
  def action():
   clean(None)
   for route,marker in [('/contratar','Uma casa bem cuidada.'),('/wizard/profissional','Seu talento merece'),('/wizard/solicitacoes','solicita')]:
    if marker not in self.request(route,200,html=True)[1]:raise Blocked('Conteúdo ausente: '+route)
   self.request('/api/wizard/solicitacoes',401);self.request('/api/wizard/disponibilidade',401)
   f=self.new_fixture();f['requests']=[str(uuid.uuid4()) for _ in range(4)];self.validate_fixture(f);atomic_json(self.private_path,f);self.fixture=f
   for a in f['accounts']:self.ctx.redactor.add(a['session'])
   try:
    self.db(statements=self.prepare_statements(f),write=True);c,p,o=f['accounts'];d=date.today()+timedelta(days=10);day=(d.weekday()+1)%7
    self.db('INSERT INTO str_servicos.agendas_profissionais(conta_id,revisao,janelas,bloqueios,pausa) VALUES($1,1,$2::jsonb,\'[]\'::jsonb,false)',[p['id'],json.dumps([{'id':1,'dia':day,'inicio':'08:00','fim':'17:00'}])],write=True)
    route='/api/wizard/disponibilidade?id='+p['profile']+'&servico='+f['service']+'&data='+d.isoformat();api='/api/wizard/solicitacoes'
    if self.request(route,200,c['session'])[1]['horarios']!=[{'inicio':'08:00','fim':'17:00'}]:raise Blocked('Disponibilidade inicial divergente')
    def create(i,ini,fim):return {'acao':'criar','id':f['requests'][i],'profissional':p['profile'],'servico':f['service'],'data':d.isoformat(),'inicio':ini,'fim':fim,'endereco':'Endereço fictício WC44','detalhes':'Teste técnico sem contratação real'}
    def respond(i,acao,rev=1,**extra):return {'id':f['requests'][i],'acao':acao,'revisao':rev,**extra}
    for i in (0,1):self.request(api,200,c['session'],create(i,'09:00','10:00'))
    self.request(api,200,c['session'],create(0,'09:00','10:00'))
    self.request(api,403,p['session'],create(2,'11:00','12:00'));self.request(api,403,c['session'],respond(0,'aceitar'));self.request(api,404,o['session'],respond(0,'cancelar'))
    if self.request(api,200,o['session'])[1]['solicitacoes']:raise Blocked('Vazamento entre contas')
    for a in (c,p):
     if len(self.request(api,200,a['session'])[1]['solicitacoes'])!=2:raise Blocked('Listagem ou idempotência divergente')
    with ThreadPoolExecutor(max_workers=2) as pool:
     jobs=[pool.submit(self.request,api,[200,409],p['session'],respond(i,'aceitar')) for i in (0,1)];results=[j.result()[0] for j in jobs]
    if sorted(results)!=[200,409]:raise Blocked('Concorrência não produziu exatamente um aceite')
    winner=results.index(200);loser=1-winner
    if self.request(route,200,c['session'])[1]['horarios']!=[{'inicio':'08:00','fim':'09:00'},{'inicio':'10:00','fim':'17:00'}]:raise Blocked('Horário ocupado continua disponível')
    self.request(api,409,p['session'],respond(winner,'aceitar'));self.request(api,200,p['session'],respond(loser,'contrapropor',data=d.isoformat(),inicio='11:00',fim='12:00'));self.request(api,200,c['session'],respond(loser,'confirmar',2));self.request(api,200,c['session'],respond(winner,'cancelar',2))
    self.request(api,200,c['session'],create(2,'13:00','14:00'));self.request(api,200,p['session'],respond(2,'recusar'));self.request(api,409,c['session'],create(3,'17:00','18:00'))
    expected={f['requests'][winner]:'CANCELADA',f['requests'][loser]:'ACEITA',f['requests'][2]:'RECUSADA'}
    if {r['id']:r['status'] for r in self.request(api,200,c['session'])[1]['solicitacoes']}!=expected:raise Blocked('Estados finais divergentes')
   finally:
    self.cleanup(f);self.fixture=None;self.private_path.unlink(missing_ok=True)
   return {'fixtures':'removed','concurrency':'verified','vitrines':'markers verified','states':'verified'}
  self.ctx.step('solicitacoes_vitrines_hml',digest({'deployment':self.info['deployment_id'],'source':self.fp}),action,effect='hml_write',reconcile=clean)

def run(root,logs):
 root=Path(root).resolve();logs=Path(logs);ctx=Context(root,logs/'core','wc44-integracao');package=Path(__file__).parent
 os.environ['NODE_OPTIONS']='--dns-result-order=ipv4first --no-network-family-autoselection'
 try:
  with ExitStack() as stack:
   for name in LOCKS:stack.enter_context(Lock(logs/'core/locks'/ (name+'.lock')))
   def git(*args):return ctx.command(['git',*args]).stdout.strip()
   if git('branch','--show-current')!='feat/str-025-modelagem-neon':raise Blocked('Branch não autorizada')
   git('merge-base','--is-ancestor',BASE,'HEAD')
   for name,commit in [('wc42-solicitacoes-local','72013fcac403d25b99ce6bf28151f0ee25563f2e'),('wc43-vitrines-local',BASE)]:
    prior=json.loads((logs/'core/state'/(name+'.json')).read_text())
    if prior.get('complete') is not True or prior['closure']['commit']!=commit:raise Blocked('Checkpoint divergente: '+name)
   registry=json.loads((package/'package-manifest.json').read_text())
   for rel,sha in registry['files'].items():
    if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Ferramenta divergente: '+rel)
   # Somente código já fechado no WC43; não publicar mudanças do operador.
   areas=['src','public','db','tests',*CONFIGS,'playwright.wc43.config.ts','playwright.config.ts']
   baseline=git('ls-tree','-r','--name-only',BASE,'--',*areas).splitlines()
   current=set()
   for area in areas:
    q=root/area
    if q.is_file():current.add(area)
    elif q.is_dir():current.update(p.relative_to(root).as_posix() for p in q.rglob('*') if p.is_file())
   if current-set(baseline)-{'next-env.d.ts'}:raise Blocked('Arquivos novos fora do checkpoint')
   def unchanged():
    for rel in baseline:
     p=root/rel
     if not p.is_file() or p.is_symlink() or git('hash-object','--no-filters','--',rel)!=git('rev-parse',BASE+':'+rel):raise Blocked('Fonte/configuração divergente: '+rel)
   unchanged();fp=digest({'base':BASE,'sources':{rel:hash_file(root/rel) for rel in baseline}})
   for name in ('wc42-solicitacoes-local','wc43-vitrines-local'):
    prev=json.loads((logs/'core/state'/(name+'.json')).read_text())
    if prev['steps'].get('build',{}).get('status')!='passed':raise Blocked('Build anterior não aprovado')
   ctx.log('PASS | código WC42/WC43 conferido contra commit; builds locais preservados')
   # Teste comercial unitário sobre a árvore combinada; sem reinstalação.
   ctx.step('regras_integradas',digest({'source':fp,'node':git_version(ctx)}),lambda:ctx.command(['node','--test','tests/wizard/wc42-solicitacoes.test.mjs'],effect='verify',timeout=120) and {'passed':True},reconcile=lambda _:RETRY)
   bridge=Bridge(ctx,logs,fp);bridge.preflight()
   old=json.loads((package/'wc41-sql.json').read_text());r=bridge.db("SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-007') AS sha, to_regclass('str_servicos.agendas_profissionais') IS NOT NULL AS agenda")[0]
   if r['sha']!=old['sha256'] or not r['agenda']:raise Blocked('WC007 não confirmado')
   bridge.migration_state();bridge.backup();bridge.migrate();unchanged();bridge.deploy();bridge.verify();unchanged();bridge.alias()
   doc='docs/wizard-commander/STATUS-4.4-INTEGRACAO.md';p=root/doc;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('# WC44 — integração WC41/WC42/WC43\n\nWC008 HML, solicitações e vitrines integradas. Testes com fixtures removidas, sem cobrança, produção ou push.\n')
   scope=['tools/str_wizard/run.py','tools/str_wizard/package-manifest.json','tools/str_wizard/wc44.py','tools/str_wizard/wc44-sql.json',doc]
   result=close_local(ctx,scope,'chore(hml): integrar agenda, solicitacoes e vitrines','str/wc44-integracao',logs/'backups');ctx.state.update(complete=True,closure=result);ctx.save()
   ctx.log('CONCLUIDO HML | agenda, solicitações e vitrines integradas');ctx.log('QUERO CONTRATAR | '+bridge.info['base']+'/contratar');ctx.log('QUERO TRABALHAR | '+bridge.info['base']+'/wizard/profissional');ctx.log('SOLICITACOES | '+bridge.info['base']+'/wizard/solicitacoes');ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path']);return 0
 except Exception as e:
  ctx.log('BLOQUEADO | '+type(e).__name__+': '+str(e));return 2
 finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)

def git_version(ctx):return ctx.command(['node','--version']).stdout.strip()
