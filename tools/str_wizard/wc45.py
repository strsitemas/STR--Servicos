from pathlib import Path
from contextlib import ExitStack
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
import json,sys,re,uuid,tempfile,os,time
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,atomic_json,close_local
from .wc32_hml import HMLIntegracao
from .wc41_hml import PainelHML
from .wc30 import PROJECT,HML,SCOPE,CONFIGS
BASE='8c241f3f2bd27f89c51fef200e2708a63699b7c0'
SQL='db/migrations/20261129_wc_009_orcamentos.sql'
LOCKS=['wc45-orcamentos','wc44-integracao','wc43-vitrines-local','wc42-solicitacoes-local','wc41-persistencia','wc40-agenda','wc39-tomador','wc38-logout','wc37-confirmacao','wc36-painel','wc35-candidaturas','wc34-catalogo','wc33-visual','wc32-integracao','wc31-local','wc30-hml','wc29-core-v1']
from .wc44 import Bridge as Bridge44
from .core import install_files,matches
import subprocess
class Bridge(Bridge44):
 def __init__(self,ctx,logs,fp):
  prev=json.loads((Path(logs)/'core/state/wc44-integracao.json').read_text())
  if not prev.get('complete') or prev['closure']['commit']!=BASE:raise Blocked('WC44 não confirmado')
  o=prev['hml'];ctx.state.setdefault('hml',{'base':o['base'],'old_id':o['deployment_id'],'old_url':o['new_url'],'projectId':o['projectId']})
  HMLIntegracao.__init__(self,ctx,logs,fp)
  self.plan=json.loads((self.package/'wc45-sql.json').read_text());self.backup_name='backup-str-wc009-'+self.plan['sha256'][:12];self.private_path=Path.home()/'.config/str-servicos/wc45-fixtures.json'
  if hash_file(self.root/SQL)!=self.plan['sha256']:raise Blocked('SQL WC009 divergiu')
 def authorizer(self,args):
  if super().authorizer(args):return True
  return bool(self.fixture and args[:3]==['vercel','curl','/api/wizard/orcamentos'] and '--request' in args and args[args.index('--request')+1]=='POST' and '--deployment' in args and args[args.index('--deployment')+1]==self.info.get('new_url') and args[-2:]==['--scope',SCOPE])
 def migration_state(self):
  r=self.db("SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-009') AS sha, to_regclass('str_servicos.orcamentos_servico') IS NOT NULL AS tabela, (SELECT count(*)::int FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='str_servicos' AND p.proname='wc45_orcamento') AS funcoes")[0]
  if r['sha']==self.plan['sha256'] and r['tabela'] and r['funcoes']==1:return 'APLICADO'
  if r['sha'] is None and not r['tabela'] and r['funcoes']==0:return 'PRISTINO'
  raise Blocked('WC009 parcial ou divergente')
 def backup(self):
  self.ctx.probe('neon-backup',['neon','--version'],['neon','branches','create','--help'],['--parent','--name','--no-compute','--no-secrets'])
  def branches():return json.loads(self.ctx.command(['neon','branches','list','--project-id',PROJECT,'--output','json']).stdout)
  def confirm():
   found=[b for b in branches() if b.get('name')==self.backup_name]
   if not found:return RETRY
   if len(found)!=1 or found[0].get('parent_id')!=HML:raise Blocked('Backup WC009 com origem divergente')
   if found[0].get('current_state')=='ready':return {'id':found[0]['id'],'name':self.backup_name,'parent':HML}
   raise Blocked('Backup WC009 ainda preparando; retome o mesmo wizard')
  def create():
   if confirm() is not RETRY:return confirm()
   self.ctx.command(['neon','branches','create','--project-id',PROJECT,'--parent',HML,'--name',self.backup_name,'--no-compute','--no-secrets','--output','json'],effect='hml_write')
   for _ in range(20):
    found=[b for b in branches() if b.get('name')==self.backup_name]
    if found and found[0].get('current_state')=='ready':return confirm()
    time.sleep(1)
   raise Blocked('Backup ainda preparando; migração não iniciada')
  return self.ctx.step('backup_neon_wc009',self.plan['sha256'],create,effect='hml_write',reconcile=lambda _:confirm())
 def migrate(self):
  def confirm():return {'sha256':self.plan['sha256'],'reconciled':True} if self.migration_state()=='APLICADO' else RETRY
  def apply():
   if confirm() is not RETRY:return confirm()
   statements=[{'sql':"SET LOCAL lock_timeout='5s'"},{'sql':"SET LOCAL statement_timeout='30s'"},{'sql':"SELECT pg_advisory_xact_lock(hashtext('STR-WC-009'))"}]
   statements += [{'sql':s} for s in self.plan['statements']]
   statements += [{'sql':"INSERT INTO str_servicos.wizard_migrations(codigo,sha256) VALUES('WC-009',$1)",'params':[self.plan['sha256']]},{'sql':'SELECT 1 AS applied'}]
   self.db(statements=statements,write=True)
   if confirm() is RETRY:raise Blocked('WC009 não confirmada')
   return {'sha256':self.plan['sha256']}
  return self.ctx.step('migracao_wc009',self.plan['sha256'],apply,effect='hml_write',reconcile=lambda _:confirm())
 def request(self,route,status,sid=None,payload=None,html=False):
  if route.split('?')[0] not in ['/contratar','/wizard/profissional','/wizard/solicitacoes','/api/wizard/solicitacoes','/api/wizard/disponibilidade','/api/wizard/orcamentos','/wizard/orcamentos']:raise Blocked('Rota fora da integração')
  if sid and (not self.fixture or sid not in [a['session'] for a in self.fixture['accounts']]):raise Blocked('Sessão fora da fixture')
  if payload is not None and (route not in ['/api/wizard/solicitacoes','/api/wizard/orcamentos'] or not sid or payload.get('id') not in self.fixture['requests']):raise Blocked('Escrita fora da fixture')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);body=p/'body';args=['curl',route,'--deployment',self.info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request','POST' if payload is not None else 'GET','--output',str(body),'--write-out','WC_HTTP:%{http_code}']
   if sid:
    cookie=p/'cookie';cookie.write_text('Cookie: str_wc_session='+sid+'\n');cookie.chmod(0o600);args+=['--header','@'+str(cookie)]
   if payload is not None:
    data=p/'data';data.write_text(json.dumps(payload));data.chmod(0o600);args+=['--header','Origin: '+self.info['new_url'],'--header','Content-Type: application/json','--data-binary','@'+str(data)]
   r=self.vc(args,effect='hml_write' if payload is not None else 'read',timeout=60);codes=re.findall(r'WC_HTTP:(\d{3})',r.stdout)
   if not codes or int(codes[-1]) not in ([status] if isinstance(status,int) else status):raise Blocked(route.split('?')[0]+': HTTP esperado '+str(status)+', recebido '+(codes[-1] if codes else '?'))
   return (int(codes[-1]),body.read_text() if html else json.loads(body.read_text()))
 def cleanup(self,f):
  self.validate_fixture(f)
  c,p,_=f['accounts'];ids=f['requests']
  rows=self.db('SELECT id,cliente_conta_id,prestador_conta_id FROM str_servicos.solicitacoes_servico WHERE id=ANY($1::uuid[])',[ids])
  if any(r['cliente_conta_id']!=c['id'] or r['prestador_conta_id']!=p['id'] for r in rows):raise Blocked('Fixture de orçamento divergente')
  self.db('DELETE FROM str_servicos.orcamentos_servico WHERE solicitacao_id=ANY($1::uuid[])',[ids],write=True)
  super().cleanup(f)
 def verify(self):
  def clean(_):
   if self.private_path.exists():
    if self.private_path.is_symlink():raise Blocked('Fixture simbólica')
    f=json.loads(self.private_path.read_text());self.cleanup(f);self.private_path.unlink()
   return RETRY
  def action():
   clean(None)
   for route,marker in [('/contratar','Uma casa bem cuidada.'),('/wizard/profissional','Seu talento merece'),('/wizard/orcamentos','Meus orçamentos'),('/wizard/solicitacoes','Meus orçamentos')]:
    if marker not in self.request(route,200,html=True)[1]:raise Blocked('Conteúdo ausente: '+route)
   api='/api/wizard/orcamentos';self.request(api,401)
   f=self.new_fixture();f['requests']=[str(uuid.uuid4()) for _ in range(4)];self.validate_fixture(f);atomic_json(self.private_path,f);self.fixture=f
   for a in f['accounts']:self.ctx.redactor.add(a['session'])
   try:
    self.db(statements=self.prepare_statements(f),write=True);c,p,o=f['accounts'];d=date.today()+timedelta(days=10);day=(d.weekday()+1)%7
    self.db('INSERT INTO str_servicos.agendas_profissionais(conta_id,revisao,janelas,bloqueios,pausa) VALUES($1,1,$2::jsonb,\'[]\'::jsonb,false)',[p['id'],json.dumps([{'id':1,'dia':day,'inicio':'08:00','fim':'17:00'}])],write=True)
    for i,(ini,fim) in enumerate([('09:00','10:00'),('11:00','12:00'),('13:00','14:00')]):
     self.request('/api/wizard/solicitacoes',200,c['session'],{'acao':'criar','id':f['requests'][i],'profissional':p['profile'],'servico':f['service'],'data':d.isoformat(),'inicio':ini,'fim':fim,'endereco':'Endereço fictício WC45','detalhes':'Teste técnico sem contratação real'})
     self.request('/api/wizard/solicitacoes',200,p['session'],{'acao':'aceitar','id':f['requests'][i],'revisao':1})
    def payload(i,rev,acao,**extra):return {'id':f['requests'][i],'revisao':rev,'revisaoSolicitacao':2,'acao':acao,'observacao':'Teste fictício',**extra}
    def envio(i,rev=0,**extra):return payload(i,rev,'enviar',**{'mao_obra':20000,'materiais':3000,'deslocamento':2000,'adicionais':1000,'desconto':500,'validade':d.isoformat(),**extra})
    self.request(api,403,c['session'],envio(0));self.request(api,404,o['session'],payload(0,0,'aceitar'));self.request(api,400,p['session'],envio(0,mao_obra=-1));self.request(api,400,p['session'],envio(0,desconto=100000000));self.request(api,400,p['session'],envio(0,validade=(d-timedelta(days=20)).isoformat()))
    self.request(api,200,p['session'],envio(0));self.request(api,409,p['session'],envio(0));self.request(api,403,p['session'],payload(0,1,'aceitar'));self.request(api,200,c['session'],payload(0,1,'alterar'));self.request(api,200,p['session'],envio(0,2,mao_obra=21000));self.request(api,409,c['session'],payload(0,1,'aceitar'));self.request(api,200,c['session'],payload(0,3,'aceitar'));self.request(api,409,p['session'],envio(0,4))
    self.request(api,200,p['session'],envio(1));self.request(api,200,c['session'],payload(1,1,'recusar'))
    self.request(api,200,p['session'],envio(2))
    with ThreadPoolExecutor(max_workers=2) as pool:
     jobs=[pool.submit(self.request,api,[200,409],c['session'],payload(2,1,a)) for a in ['aceitar','recusar']];results=[j.result()[0] for j in jobs]
    if sorted(results)!=[200,409]:raise Blocked('Concorrência de orçamento divergente')
    if self.request(api,200,o['session'])[1]['historico']:raise Blocked('Vazamento de orçamentos')
    for a in (c,p):
     h=[r for r in self.request(api,200,a['session'])[1]['historico'] if r['solicitacao_id']==f['requests'][0]]
     if len(h)!=4 or h[0]['status']!='ACEITO' or int(h[0]['total'])!=26500 or h[-1]['status']!='ENVIADO' or int(h[-1]['total'])!=25500:raise Blocked('Histórico ou total divergente')
   finally:
    self.cleanup(f);self.fixture=None;self.private_path.unlink(missing_ok=True)
   return {'fixtures':'removed','monetary':'verified','ownership':'verified','concurrency':'verified','history':'verified'}
  self.ctx.step('orcamentos_hml',digest({'deployment':self.info['deployment_id'],'source':self.fp}),action,effect='hml_write',reconcile=clean)

def run(root,logs):
 root=Path(root).resolve();logs=Path(logs);ctx=Context(root,logs/'core','wc45-orcamentos');package=Path(__file__).parent
 os.environ['NODE_OPTIONS']='--dns-result-order=ipv4first --no-network-family-autoselection'
 try:
  with ExitStack() as stack:
   for name in LOCKS:stack.enter_context(Lock(logs/'core/locks'/(name+'.lock')))
   def git(*args):return ctx.command(['git',*args]).stdout.strip()
   if git('branch','--show-current')!='feat/str-025-modelagem-neon':raise Blocked('Branch não autorizada')
   git('merge-base','--is-ancestor',BASE,'HEAD')
   prev=json.loads((logs/'core/state/wc44-integracao.json').read_text())
   if not prev.get('complete') or prev['closure']['commit']!=BASE:raise Blocked('WC44 não confirmado')
   registry=json.loads((package/'package-manifest.json').read_text());files=json.loads((package/'wc45-files.json').read_text())
   for rel,sha in registry['files'].items():
    if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Ferramenta divergente: '+rel)
   # Derive the exact patch from the approved commit, not from current worktree.
   rel='src/app/wizard/solicitacoes/page.tsx';raw=subprocess.check_output(['git','show',BASE+':'+rel],cwd=root);original=raw.decode();marker='<Link className="underline" href="/wizard/conta">Minha conta</Link>'
   if original.count(marker)!=1:raise Blocked('Marcador aprovado de solicitações não encontrado')
   files[rel]={'old':__import__('hashlib').sha256(raw).hexdigest(),'text':original.replace(marker,marker+'<Link className="underline" href="/wizard/orcamentos">Meus orçamentos</Link>')}
   areas=['src','public','db','tests',*CONFIGS,'playwright.wc43.config.ts','playwright.config.ts']
   baseline=git('ls-tree','-r','--name-only',BASE,'--',*areas).splitlines()
   def unchanged():
    current=set()
    for area in areas:
     q=root/area
     if q.is_file():current.add(area)
     elif q.is_dir():current.update(p.relative_to(root).as_posix() for p in q.rglob('*') if p.is_file())
    if current-set(baseline)-set(files)-{'next-env.d.ts'}:raise Blocked('Arquivos novos fora do checkpoint')
    for rel in baseline:
     if rel in files:continue
     p=root/rel
     if not p.is_file() or p.is_symlink() or git('hash-object','--no-filters','--',rel)!=git('rev-parse',BASE+':'+rel):raise Blocked('Fonte/configuração divergente: '+rel)
   unchanged()
   ctx.step('instalacao',digest(files),lambda:install_files(ctx,files),effect='local',reconcile=lambda _:({'reconciled':True} if matches(root,files) else RETRY))
   if not matches(root,files):raise Blocked('Arquivos instalados divergentes')
   fp=digest({'base':BASE,'files':files,'sources':{rel:hash_file(root/rel) for rel in baseline},'node':ctx.command(['node','--version']).stdout.strip()})
   nxt=['node','node_modules/next/dist/bin/next'];tsc=['node','node_modules/typescript/bin/tsc']
   for name,args in [('tipos_next',nxt+['typegen']),('typescript',tsc+['--noEmit']),('regras_orcamentos',['node','--test','tests/wizard/wc45-orcamentos.test.mjs']),('build',nxt+['build'])]:
    ctx.step(name,fp,lambda args=args:ctx.command(args,effect='verify',timeout=300) and {'passed':True},reconcile=lambda _:RETRY)
   bridge=Bridge(ctx,logs,fp);bridge.preflight()
   old=json.loads((package/'wc44-sql.json').read_text());r=bridge.db("SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-008') AS sha, to_regclass('str_servicos.solicitacoes_servico') IS NOT NULL AS tabela")[0]
   if r['sha']!=old['sha256'] or not r['tabela']:raise Blocked('WC008 não confirmado')
   bridge.migration_state();bridge.backup();bridge.migrate();unchanged()
   if not matches(root,files):raise Blocked('Arquivos alterados durante execução')
   bridge.deploy();bridge.verify();unchanged()
   if not matches(root,files):raise Blocked('Arquivos alterados durante homologação')
   bridge.alias()
   scope=list(files)+['tools/str_wizard/run.py','tools/str_wizard/package-manifest.json','tools/str_wizard/wc45.py','tools/str_wizard/wc45-files.json','tools/str_wizard/wc45-sql.json']
   result=close_local(ctx,scope,'feat(orcamentos): integrar composição autônoma','str/wc45-orcamentos',logs/'backups');ctx.state.update(complete=True,closure=result);ctx.save()
   ctx.log('CONCLUIDO HML | orçamentos autônomos integrados');ctx.log('ORCAMENTOS | '+bridge.info['base']+'/wizard/orcamentos');ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path']);return 0
 except Exception as e:
  ctx.log('BLOQUEADO | '+type(e).__name__+': '+str(e));return 2
 finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)
