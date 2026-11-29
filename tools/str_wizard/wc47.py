from pathlib import Path
from contextlib import ExitStack
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
import json,sys,re,uuid,tempfile,os,time
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,atomic_json,close_local
from .wc32_hml import HMLIntegracao
from .wc41_hml import PainelHML
from .wc30 import PROJECT,HML,SCOPE,CONFIGS
BASE='a75e4e03ccce8c2a25390efa7923d71c628bd43c'
SQL='db/migrations/20261129_wc_011_planos.sql'
LOCKS=['wc47-planos','wc46-acordos','wc45-orcamentos','wc44-integracao','wc43-vitrines-local','wc42-solicitacoes-local','wc41-persistencia','wc40-agenda','wc39-tomador','wc38-logout','wc37-confirmacao','wc36-painel','wc35-candidaturas','wc34-catalogo','wc33-visual','wc32-integracao','wc31-local','wc30-hml','wc29-core-v1']
from .wc46 import Bridge as Bridge46
from .core import install_files,matches
import subprocess
class Bridge(Bridge46):
 def __init__(self,ctx,logs,fp):
  prev=json.loads((Path(logs)/'core/state/wc46-acordos.json').read_text())
  if not prev.get('complete') or prev['closure']['commit']!=BASE:raise Blocked('WC46 não confirmado')
  o=prev['hml'];ctx.state.setdefault('hml',{'base':o['base'],'old_id':o['deployment_id'],'old_url':o['new_url'],'projectId':o['projectId']})
  HMLIntegracao.__init__(self,ctx,logs,fp)
  self.plan=json.loads((self.package/'wc47-sql.json').read_text());self.backup_name='backup-str-wc011-'+self.plan['sha256'][:12];self.private_path=Path.home()/'.config/str-servicos/wc47-fixtures.json'
  if hash_file(self.root/SQL)!=self.plan['sha256']:raise Blocked('SQL WC011 divergiu')
 def migration_state(self):
  r=self.db("SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-011') AS sha, to_regclass('str_servicos.planos_portal') IS NOT NULL AS tabela, to_regclass('str_servicos.planos_portal_historico') IS NOT NULL AS historico")[0]
  if r['sha']==self.plan['sha256'] and r['tabela'] and r['historico']:return 'APLICADO'
  if r['sha'] is None and not r['tabela'] and not r['historico']:return 'PRISTINO'
  raise Blocked('WC011 parcial ou divergente')
 def backup(self):
  self.ctx.probe('neon-backup',['neon','--version'],['neon','branches','create','--help'],['--parent','--name','--no-compute','--no-secrets'])
  def branches():return json.loads(self.ctx.command(['neon','branches','list','--project-id',PROJECT,'--output','json']).stdout)
  def confirm():
   found=[b for b in branches() if b.get('name')==self.backup_name]
   if not found:return RETRY
   if len(found)!=1 or found[0].get('parent_id')!=HML:raise Blocked('Backup WC011 com origem divergente')
   if found[0].get('current_state')=='ready':return {'id':found[0]['id'],'name':self.backup_name,'parent':HML}
   raise Blocked('Backup WC011 ainda preparando; retome o mesmo wizard')
  def create():
   if confirm() is not RETRY:return confirm()
   self.ctx.command(['neon','branches','create','--project-id',PROJECT,'--parent',HML,'--name',self.backup_name,'--no-compute','--no-secrets','--output','json'],effect='hml_write')
   for _ in range(20):
    found=[b for b in branches() if b.get('name')==self.backup_name]
    if found and found[0].get('current_state')=='ready':return confirm()
    time.sleep(1)
   raise Blocked('Backup ainda preparando; migração não iniciada')
  return self.ctx.step('backup_neon_wc011',self.plan['sha256'],create,effect='hml_write',reconcile=lambda _:confirm())
 def migrate(self):
  def confirm():return {'sha256':self.plan['sha256'],'reconciled':True} if self.migration_state()=='APLICADO' else RETRY
  def apply():
   if confirm() is not RETRY:return confirm()
   statements=[{'sql':"SET LOCAL lock_timeout='5s'"},{'sql':"SET LOCAL statement_timeout='30s'"},{'sql':"SELECT pg_advisory_xact_lock(hashtext('STR-WC-011'))"}]
   statements += [{'sql':s} for s in self.plan['statements']]
   statements += [{'sql':"INSERT INTO str_servicos.wizard_migrations(codigo,sha256) VALUES('WC-011',$1)",'params':[self.plan['sha256']]},{'sql':'SELECT 1 AS applied'}]
   self.db(statements=statements,write=True)
   if confirm() is RETRY:raise Blocked('WC011 não confirmada')
   return {'sha256':self.plan['sha256']}
  return self.ctx.step('migracao_wc011',self.plan['sha256'],apply,effect='hml_write',reconcile=lambda _:confirm())
 def request(self,route,status,sid=None,payload=None,html=False):
  if route not in ['/planos','/str/planos','/api/wizard/planos','/api/wizard/str/planos','/str','/contratar','/wizard/profissional','/wizard/acordos']:raise Blocked('Rota fora da integração')
  if sid or payload is not None:raise Blocked('Nenhuma alteração real de plano no teste')
  with tempfile.TemporaryDirectory() as tmp:
   body=Path(tmp)/'body';args=['curl',route,'--deployment',self.info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request','GET','--output',str(body),'--write-out','WC_HTTP:%{http_code}']
   r=self.vc(args,timeout=60);codes=re.findall(r'WC_HTTP:(\d{3})',r.stdout)
   if not codes or int(codes[-1])!=status:raise Blocked(route+': HTTP esperado '+str(status)+', recebido '+(codes[-1] if codes else '?'))
   return body.read_text() if html else json.loads(body.read_text())
 def verify(self):
  def action():
   for route,marker in [('/planos','Planos STR'),('/str/planos','Planos comerciais'),('/str','Planos comerciais'),('/contratar','Uma casa bem cuidada.'),('/wizard/profissional','Seu talento merece'),('/wizard/acordos','Meus acordos')]:
    if marker not in self.request(route,200,html=True):raise Blocked('Conteúdo ausente: '+route)
   self.request('/api/wizard/str/planos',403)
   data=self.request('/api/wizard/planos',200);rows=self.db('SELECT codigo,preco_centavos,dias,ativo,beneficios FROM str_servicos.planos_portal')
   if data.get('cobrancaDisponivel') is not False or {r['codigo']:r for r in data['planos']}!={r['codigo']:r for r in rows} or len(rows)!=3:raise Blocked('Catálogo divergente')
   if not all(isinstance(r['preco_centavos'],int) for r in rows):raise Blocked('Valores inválidos')
   return {'catalogo':'verified','admin_anonimo':'blocked','cobranca':False,'alteracoes_reais':False}
  self.ctx.step('planos_hml',digest({'deployment':self.info['deployment_id'],'source':self.fp}),action,effect='verify',reconcile=lambda _:RETRY)

def run(root,logs):
 root=Path(root).resolve();logs=Path(logs);ctx=Context(root,logs/'core','wc47-planos');package=Path(__file__).parent
 os.environ['NODE_OPTIONS']='--dns-result-order=ipv4first --no-network-family-autoselection'
 try:
  with ExitStack() as stack:
   for name in LOCKS:stack.enter_context(Lock(logs/'core/locks'/(name+'.lock')))
   def git(*args):return ctx.command(['git',*args]).stdout.strip()
   if git('branch','--show-current')!='feat/str-025-modelagem-neon':raise Blocked('Branch não autorizada')
   git('merge-base','--is-ancestor',BASE,'HEAD')
   prev=json.loads((logs/'core/state/wc46-acordos.json').read_text())
   if not prev.get('complete') or prev['closure']['commit']!=BASE:raise Blocked('WC46 não confirmado')
   registry=json.loads((package/'package-manifest.json').read_text());files=json.loads((package/'wc47-files.json').read_text())
   for rel,sha in registry['files'].items():
    if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Ferramenta divergente: '+rel)
   # Links em páginas existentes, baseados exclusivamente no commit aprovado.
   for rel,marker,extra in [('src/app/str/page.tsx','<Link href="/" className="text-sm underline">← Site público</Link>','<Link href="/str/planos" className="ml-4 text-sm underline">Planos comerciais</Link>'),('src/components/wizard/site-nav.tsx','<Link href="/servicos">Serviços</Link>','<Link href="/planos">Planos</Link>')]:
    if not extra:continue
    raw=subprocess.check_output(['git','show',BASE+':'+rel],cwd=root);original=raw.decode()
    if original.count(marker)!=1:raise Blocked('Marcador aprovado não encontrado: '+rel)
    updated=original.replace(marker,marker+extra)
    if rel.endswith('site-nav.tsx'):
     mobile='<Link onClick={fechar} href="/servicos">Serviços</Link>'
     if updated.count(mobile)!=1:raise Blocked('Menu móvel divergiu')
     updated=updated.replace(mobile,mobile+'<Link onClick={fechar} href="/planos">Planos</Link>')
    files[rel]={'old':__import__('hashlib').sha256(raw).hexdigest(),'text':updated}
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
   for name,args in [('tipos_next',nxt+['typegen']),('typescript',tsc+['--noEmit']),('regras_planos',['node','--test','tests/wizard/wc47-planos.test.mjs']),('build',nxt+['build'])]:
    ctx.step(name,fp,lambda args=args:ctx.command(args,effect='verify',timeout=300) and {'passed':True},reconcile=lambda _:RETRY)
   bridge=Bridge(ctx,logs,fp);bridge.preflight()
   old=json.loads((package/'wc46-sql.json').read_text());r=bridge.db("SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-010') AS sha, to_regclass('str_servicos.acordos_servico') IS NOT NULL AS tabela")[0]
   if r['sha']!=old['sha256'] or not r['tabela']:raise Blocked('WC010 não confirmado')
   bridge.migration_state();bridge.backup();bridge.migrate();unchanged()
   if not matches(root,files):raise Blocked('Arquivos alterados durante execução')
   bridge.deploy();bridge.verify();unchanged()
   if not matches(root,files):raise Blocked('Arquivos alterados durante homologação')
   bridge.alias()
   scope=list(files)+['tools/str_wizard/run.py','tools/str_wizard/package-manifest.json','tools/str_wizard/wc47.py','tools/str_wizard/wc47-files.json','tools/str_wizard/wc47-sql.json']
   result=close_local(ctx,scope,'feat(planos): configurar catálogo híbrido','str/wc47-planos',logs/'backups');ctx.state.update(complete=True,closure=result);ctx.save()
   ctx.log('CONCLUIDO HML | planos híbridos configuráveis; sem cobranças');ctx.log('PLANOS | '+bridge.info['base']+'/planos');ctx.log('ADMIN | '+bridge.info['base']+'/str/planos');ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path']);return 0
 except Exception as e:
  ctx.log('BLOQUEADO | '+type(e).__name__+': '+str(e));return 2
 finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)
