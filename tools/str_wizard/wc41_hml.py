from pathlib import Path
import json,re,tempfile,time
from .core import Blocked,RETRY,digest,atomic_json
from .wc32_hml import HMLIntegracao
from .wc30 import PROJECT,HML,SCOPE
BASE='5b98022762d230f6e8d6a2820ad83428df4c2c24'
class PainelHML(HMLIntegracao):
 def __init__(self,ctx,logs,fp):
  prev=json.loads((Path(logs)/'core/state/wc40-agenda.json').read_text())
  if prev.get('complete') is not True or prev.get('closure',{}).get('commit')!=BASE:raise Blocked('WC40 não concluído')
  o=prev['hml'];ctx.state.setdefault('hml',{'base':o['base'],'old_id':o['deployment_id'],'old_url':o['new_url'],'projectId':o['projectId']})
  super().__init__(ctx,logs,fp);self.private_path=Path.home()/'.config/str-servicos/wc41-fixtures.json';self.plan=json.loads((self.package/'wc41-sql.json').read_text());self.backup_name='backup-str-wc007-'+self.plan['sha256'][:12]
 def authorizer(self,args):
  if super().authorizer(args):return True
  if args==['neon','branches','create','--project-id',PROJECT,'--parent',HML,'--name',self.backup_name,'--no-compute','--no-secrets','--output','json']:return True
  return bool(self.fixture and args[:3]==['vercel','curl','/api/wizard/agenda'] and '--request' in args and args[args.index('--request')+1]=='PUT' and '--deployment' in args and args[args.index('--deployment')+1]==self.info.get('new_url') and args[-2:]==['--scope',SCOPE])
 def http(self,route,status,sid=None,json_body=True,payload=None):
     if not route.startswith('/') or route.startswith('//') or route.split('?')[0] not in ['/','/servicos','/contratar','/wizard/cadastro','/wizard/profissional','/wizard/entrar','/wizard/conta','/wizard/profissionais','/api/catalogo','/api/wizard/profissionais','/api/wizard/meus-servicos','/api/wizard/agenda','/api/wizard/disponibilidade']:raise Blocked('Rota fora da integração')
     if payload is not None:
         if not self.fixture or route!='/api/wizard/meus-servicos' or sid!=self.fixture['accounts'][1]['session'] or payload.get('servico_id')!=self.fixture['service'] or type(payload.get('selecionado')) is not bool:
             raise Blocked('POST fora da configuração da própria fixture')
     with tempfile.TemporaryDirectory(prefix='str-wc32-http-') as tmp:
         tmp=Path(tmp);body=tmp/'body';args=['curl',route,'--deployment',self.info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request','POST' if payload is not None else 'GET','--output',str(body),'--write-out','WC_HTTP:%{http_code}']
         if payload is not None:
             content=tmp/'payload';content.write_text(json.dumps(payload));args+=['--header','Content-Type: application/json','--data-binary','@'+str(content)]
         if sid:
             self.ctx.redactor.add(sid);cookie=tmp/'cookie';cookie.write_text('Cookie: str_wc_session='+sid+'\n');cookie.chmod(0o600);args+=['--header','@'+str(cookie)]
         r=self.vc(args,effect='hml_write' if payload is not None else 'read',timeout=60);codes=re.findall(r'WC_HTTP:(\d{3})',r.stdout)
         if not codes or int(codes[-1])!=status or not body.is_file():raise Blocked(route.split('?')[0]+': HTTP esperado '+str(status)+', recebido '+(codes[-1] if codes else 'desconhecido'))
         text=body.read_text(errors='replace')
         if not json_body:return text
         try:return json.loads(text)
         except ValueError:raise Blocked('Resposta não JSON na rota de integração') from None
 def migration_state(self):
  r=self.db("SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-007') AS sha, to_regclass('str_servicos.agendas_profissionais') IS NOT NULL AS existe")[0]
  if r['sha']==self.plan['sha256'] and r['existe']:return 'APLICADO'
  if r['sha'] is None and not r['existe']:return 'PRISTINO'
  raise Blocked('WC007 parcial ou divergente')
 def backup(self):
  self.ctx.probe('neon-backup',['neon','--version'],['neon','branches','create','--help'],['--parent','--name','--no-compute','--no-secrets'])
  def branches():return json.loads(self.ctx.command(['neon','branches','list','--project-id',PROJECT,'--output','json']).stdout)
  def confirm():
   found=[b for b in branches() if b.get('name')==self.backup_name]
   if not found:return RETRY
   if len(found)!=1 or found[0].get('parent_id')!=HML:raise Blocked('Backup WC007 com origem divergente')
   if found[0].get('current_state')=='ready':return {'id':found[0]['id'],'name':self.backup_name,'parent':HML}
   raise Blocked('Backup WC007 ainda preparando; retome o mesmo wizard')
  def create():
   if confirm() is not RETRY:return confirm()
   self.ctx.command(['neon','branches','create','--project-id',PROJECT,'--parent',HML,'--name',self.backup_name,'--no-compute','--no-secrets','--output','json'],effect='hml_write')
   for _ in range(20):
    found=[b for b in branches() if b.get('name')==self.backup_name]
    if found and found[0].get('current_state')=='ready':return confirm()
    time.sleep(1)
   raise Blocked('Backup ainda preparando; migração não iniciada')
  return self.ctx.step('backup_neon_wc007',self.plan['sha256'],create,effect='hml_write',reconcile=lambda _:confirm())
 def migrate(self):
  def confirm():return {'sha256':self.plan['sha256'],'reconciled':True} if self.migration_state()=='APLICADO' else RETRY
  def apply():
   if confirm() is not RETRY:return confirm()
   statements=[{'sql':"SET LOCAL lock_timeout='5s'"},{'sql':"SET LOCAL statement_timeout='30s'"},{'sql':"SELECT pg_advisory_xact_lock(hashtext('STR-WC-007'))"}]
   statements += [{'sql':s} for s in self.plan['statements']]
   statements += [{'sql':"INSERT INTO str_servicos.wizard_migrations(codigo,sha256) VALUES('WC-007',$1)",'params':[self.plan['sha256']]},{'sql':'SELECT 1 AS applied'}]
   self.db(statements=statements,write=True)
   if confirm() is RETRY:raise Blocked('WC007 não confirmada')
   return {'sha256':self.plan['sha256']}
  return self.ctx.step('migracao_wc007',self.plan['sha256'],apply,effect='hml_write',reconcile=lambda _:confirm())
 def put(self,sid,payload,status):
  if not self.fixture or sid not in [a['session'] for a in self.fixture['accounts']]:raise Blocked('Sessão fora da fixture')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);body=p/'body';cookie=p/'cookie';data=p/'data';cookie.write_text('Cookie: str_wc_session='+sid+'\n');data.write_text(json.dumps(payload));cookie.chmod(0o600);data.chmod(0o600)
   rr=self.vc(['curl','/api/wizard/agenda','--deployment',self.info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request','PUT','--header','Origin: '+self.info['new_url'],'--header','@'+str(cookie),'--header','Content-Type: application/json','--data-binary','@'+str(data),'--output',str(body),'--write-out','WC_HTTP:%{http_code}'],effect='hml_write',timeout=60)
   if 'WC_HTTP:'+str(status) not in rr.stdout:raise Blocked('PUT agenda: status divergente de '+str(status))
   return json.loads(body.read_text())
 def verify(self):
  def clean(_):
   if self.private_path.exists():
    if self.private_path.is_symlink():raise Blocked('Fixture simbólica')
    f=json.loads(self.private_path.read_text());self.validate_fixture(f);self.cleanup(f);self.private_path.unlink()
   return RETRY
  def action():
   clean(None);self.http('/api/wizard/agenda',401);self.http('/api/wizard/disponibilidade',401);f=self.new_fixture();self.validate_fixture(f);atomic_json(self.private_path,f);self.fixture=f
   for a in f['accounts']:self.ctx.redactor.add(a['session'])
   try:
    self.db(statements=self.prepare_statements(f),write=True);c,p,o=f['accounts'];own='/api/wizard/agenda';self.http(own,403,c['session']);self.http(own,403,o['session']);self.http(own,200,p['session']);a={'revisao':0,'janelas':[{'id':1,'dia':1,'inicio':'08:00','fim':'12:00'}],'bloqueios':[],'pausa':False};self.put(c['session'],a,403);self.put(p['session'],a,200);self.put(p['session'],a,409)
    from datetime import date,timedelta
    d=date.today()+timedelta(days=8);d+=timedelta(days=(0-d.weekday())%7);route='/api/wizard/disponibilidade?id='+p['profile']+'&servico='+f['service']+'&data='+d.isoformat()
    if self.http(route,200,c['session'])['horarios']!=[{'inicio':'08:00','fim':'12:00'}]:raise Blocked('Horário persistido não confirmado')
    self.http(route,403,o['session']);self.http(route,403,p['session']);a.update(revisao=1,pausa=True);self.put(p['session'],a,200)
    if self.http(route,200,c['session'])['horarios']:raise Blocked('Pausa não respeitada')
   finally:self.cleanup(f);self.fixture=None;self.private_path.unlink(missing_ok=True)
   self.ctx.log('PASS | agenda persistida, revisão concorrente, sessão e pausa verificadas com fixtures removidas');return {'fixtures':'removed','agenda':'verified'}
  self.ctx.step('agenda_persistente_hml',digest({'deployment':self.info['deployment_id'],'source':self.fp}),action,effect='hml_write',reconcile=clean)
