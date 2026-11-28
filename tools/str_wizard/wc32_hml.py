"""Publicação integrada e verificação nova, sem reexecutar migrações/autenticação/e-mails."""
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import json,os,re,secrets,tempfile,uuid
from .core import Blocked,RETRY,digest,hash_file,atomic_json,scan_source
from .wc30 import parse_env,PROJECT,HML,HOST,SCOPE,GATES,CONFIGS

class HMLIntegracao:
    def __init__(self,ctx,logs,source_fingerprint):
        self.ctx=ctx;self.root=ctx.root;self.logs=Path(logs);self.package=Path(__file__).parent;self.fp=source_fingerprint
        old=json.loads((self.logs/'core/state/wc30-hml.json').read_text())
        if old.get('complete') is not True:raise Blocked('WC30 HML ainda não concluído')
        origin=old['hml']
        self.info=ctx.state.setdefault('hml',{'base':origin['base'],'old_id':origin['deployment_id'],'old_url':origin['new_url'],'projectId':origin['projectId']})
        if self.info['base']!=origin['base'] or self.info['projectId']!=origin['projectId']:raise Blocked('Checkpoint HML de outro contexto')
        if not re.fullmatch(r'https://str-servicos-hml-[a-f0-9]{16}-str-software\.vercel\.app',self.info['base']):raise Blocked('Alias HML inválido')
        self.connection=None;self.fixture=None
        self.private_path=Path.home()/'.config/str-servicos/wc32-fixtures.json'
        ctx.allowed.add('hml_write');ctx.hml_authorizer=self.authorizer;ctx.save()
    def authorizer(self,args):
        if args==['node',str(self.package/'hml_db.cjs')]:return True
        if not args or args[0]!='vercel' or '--scope' not in args or args[args.index('--scope')+1]!=SCOPE:return False
        if args[1]=='deploy':
            return '--environment' in args and args[args.index('--environment')+1]=='preview' and '--cwd' in args and args[args.index('--cwd')+1]==self.info.get('stage') and all(g+'=true' in args for g in GATES)
        if args[1:3]==['alias','set']:return args[3:5]==[self.info.get('new_url'),urlparse(self.info['base']).hostname]
        if args[1]=='curl':
            return args[2]=='/api/wizard/meus-servicos' and '--request' in args and args[args.index('--request')+1]=='POST' and '--deployment' in args and args[args.index('--deployment')+1]==self.info.get('new_url')
        return False
    def vc(self,args,**kw):return self.ctx.command(['vercel',*args,'--scope',SCOPE],**kw)
    def inspect(self,url):
        r=self.vc(['inspect',url]);text=re.sub(r'\x1b\[[0-9;]*m','',r.stdout+r.stderr);ids=set(re.findall(r'\bdpl_[A-Za-z0-9]+\b',text))
        if len(ids)!=1 or not re.search(r'status\s+[●○]?\s*ready\b',text,re.I) or not re.search(r'target\s+preview\b',text,re.I):raise Blocked('Deployment não confirmado como Ready/Preview')
        return ids.pop()
    def preflight(self):
        link=json.loads((self.root/'.vercel/project.json').read_text())
        if link.get('projectId')!=self.info['projectId']:raise Blocked('Projeto Vercel divergiu')
        r=self.vc(['project','inspect','str-servicos-domesticos'])
        if not re.search(r'(?<![A-Za-z0-9_])'+re.escape(link['projectId'])+r'(?![A-Za-z0-9_])',r.stdout+r.stderr):raise Blocked('Projeto remoto não confirmado')
        actual=self.inspect(self.info['base'])
        if actual not in {self.info['old_id'],self.info.get('deployment_id')}:raise Blocked('Alias mudou fora deste fluxo; não sobrescrever')
        self.ctx.probe('vercel-deploy',['vercel','--version'],['vercel','deploy','--help'],['--environment','--env'])
        self.ctx.probe('vercel-curl',['vercel','--version'],['vercel','curl','--help'],['--deployment'])
        branches=json.loads(self.ctx.command(['neon','branches','list','--project-id',PROJECT,'--output','json']).stdout)
        branch=next((x for x in branches if x.get('id')==HML),None)
        if not branch or branch.get('name')!='homologacao' or branch.get('primary') or branch.get('default'):raise Blocked('Neon HML não confirmado')
        computes=json.loads(self.ctx.command(['neon','postgres','computes','list','--project-id',PROJECT,'--branch',HML,'--output','json']).stdout)
        if not any(x.get('branch_id')==HML and x.get('host')==HOST and not x.get('disabled',False) for x in computes):raise Blocked('Endpoint Neon HML divergente')
        with tempfile.TemporaryDirectory(prefix='str-wc32-env-') as tmp:
            p=Path(tmp)/'preview.env';self.vc(['env','pull',str(p),'--environment','preview','--yes']);env=parse_env(p.read_text())
        for k,v in env.items():
            if re.search(r'KEY|TOKEN|SECRET|DATABASE_URL',k) and v:self.ctx.redactor.add(v)
        if env.get('STR_PUBLIC_BASE_URL')!=self.info['base'] or any(env.get(g)!='false' for g in GATES[:3]) or env.get(GATES[3]) not in (None,'','false'):raise Blocked('Gates globais Preview precisam permanecer fechados')
        def valid(value):
            try:
                u=urlparse(value)
                return u.scheme in ('postgres','postgresql') and u.hostname in (HOST,HOST.replace('.','-pooler.',1)) and u.username=='neondb_owner' and bool(u.password) and u.path=='/neondb' and u.port in (None,5432) and parse_qs(u.query).get('sslmode')==['require']
            except ValueError:return False
        values=[]
        for path in [self.root/'.env.homologacao',self.root/'.env.local',self.root/'.env',self.root/'.vercel/.env.preview.local']:
            if path.is_file() and not path.is_symlink():
                local=parse_env(path.read_text(errors='replace'));values.extend(local.get(k,'') for k in ('DATABASE_URL_UNPOOLED','DATABASE_URL'))
        values.append(os.environ.get('DATABASE_URL_UNPOOLED',''));values.extend(env.get(k,'') for k in ('DATABASE_URL_UNPOOLED','DATABASE_URL'))
        valid_values={v for v in values if valid(v)}
        if not valid_values:
            r=self.ctx.command(['neon','connection-string',HML,'--project-id',PROJECT]);valid_values={v for v in re.findall(r'postgres(?:ql)?://[^\s\x22\x27]+',r.stdout) if valid(v)}
        if not valid_values or len({(urlparse(v).username,urlparse(v).password) for v in valid_values})!=1:raise Blocked('Conexão HML não confirmada de forma unívoca')
        self.connection=sorted(valid_values,key=lambda x:('-pooler.' in urlparse(x).hostname,x))[0];self.ctx.redactor.add(self.connection);self.ctx.redactor.add(urlparse(self.connection).password)
        rows=self.db('SELECT current_database() AS db,(SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo=\'WC-005\') AS migration')
        plan=json.loads((self.package/'wc30-sql.json').read_text())
        if not rows or rows[0].get('db')!='neondb' or rows[0].get('migration')!=plan['sha256']:raise Blocked('Banco/histórico WC005 divergiu; nenhuma migração será executada')
        self.ctx.log('PASS | projeto, alias e Neon HML confirmados; gates globais fechados; migração existente preservada')
    def db(self,sql=None,params=(),statements=None,write=False):
        if not self.connection:raise Blocked('Conexão HML ainda não confirmada')
        payload={'connectionString':self.connection,'mode':'transaction' if statements is not None else 'query'}
        if statements is not None:payload['statements']=statements
        else:payload.update(sql=sql,params=list(params))
        # Preferência IPv4 escopada a este processo, sem mudar conexão ou TLS; nenhuma repetição de escrita.
        payload['dnsResultOrder']='ipv4first'
        r=self.ctx.command(['node',str(self.package/'hml_db.cjs')],effect='hml_write' if write else 'read',input=json.dumps(payload),timeout=80)
        try:data=json.loads(r.stdout)
        except ValueError:raise Blocked('Driver HML retornou resposta inválida') from None
        if data.get('ok') is not True:
            atomic_json(self.ctx.run_dir/'diagnostico-sql.json',self.ctx.redactor.public(data));raise Blocked('Consulta HML falhou; diagnóstico sanitizado salvo, sem repetição de escrita')
        return data.get('rows',[])
    def deploy(self):
        def publish():
            stage=self.ctx.run_dir/'pacote';stage.mkdir();selected={}
            for name in CONFIGS:
                p=self.root/name
                if p.is_symlink():raise Blocked('Configuração simbólica não permitida')
                if p.is_file():selected[name]=p.read_bytes()
            for area in ['src','public']:
                folder=self.root/area
                if folder.is_symlink():raise Blocked('Diretório de publicação simbólico')
                if not folder.exists():continue
                for p in folder.rglob('*'):
                    if p.is_symlink():raise Blocked('Arquivo de publicação simbólico')
                    if p.is_file():
                        if any(x.startswith('.') for x in p.relative_to(folder).parts):raise Blocked('Arquivo oculto em publicação')
                        selected[p.relative_to(self.root).as_posix()]=p.read_bytes()
            if 'vercel.json' in selected:
                cfg=json.loads(selected['vercel.json'])
                if cfg.get('alias') or cfg.get('env') or cfg.get('build',{}).get('env'):raise Blocked('Configuração Vercel com alias/env requer revisão')
            for rel,data in selected.items():
                scan_source(rel,data,self.ctx.redactor);p=stage/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            (stage/'.vercel').mkdir();link=json.loads((self.root/'.vercel/project.json').read_text());(stage/'.vercel/project.json').write_text(json.dumps({k:link[k] for k in ['projectId','orgId']}))
            (stage/'.vercelignore').write_text('.env*\n**/.env*\n.git\nnode_modules\n.next\n*.log\n')
            atomic_json(self.ctx.run_dir/'manifesto-publicacao.json',{p:digest(v) for p,v in selected.items()})
            self.info['stage']=str(stage);self.ctx.save()
            args=['deploy','--environment','preview','--yes','--cwd',str(stage)]
            for gate in GATES:args+=['--env',gate+'=true']
            self.info['deploy_submitted']=True;self.ctx.save()
            r=self.vc(args,effect='hml_write',timeout=300)
            urls=re.findall(r'https://str-servicos-domesticos-[a-z0-9-]+\.vercel\.app\b',r.stdout)
            if not urls:raise Blocked('Deploy submetido sem URL identificada; não repetir automaticamente')
            self.info['new_url']=urls[-1];self.ctx.save();self.info['deployment_id']=self.inspect(self.info['new_url']);self.ctx.save()
            return {'url':self.info['new_url'],'id':self.info['deployment_id']}
        def reconcile(_):
            if self.info.get('new_url'):return {'url':self.info['new_url'],'id':self.inspect(self.info['new_url'])}
            if not self.info.get('deploy_submitted'):return RETRY
            raise Blocked('Deploy incerto sem URL: checkpoint preservado; não haverá republicação cega')
        result=self.ctx.step('preview_integrado',self.fp,publish,effect='hml_write',reconcile=reconcile)
        self.info.update(new_url=result['url'],deployment_id=result['id']);self.ctx.save()
        if self.inspect(self.info['new_url'])!=self.info['deployment_id']:raise Blocked('Deployment mudou')
    def http(self,route,status,sid=None,json_body=True,payload=None):
        if not route.startswith('/') or route.startswith('//') or route.split('?')[0] not in ['/','/servicos','/contratar','/wizard/cadastro','/wizard/profissional','/wizard/entrar','/wizard/conta','/wizard/profissionais','/api/catalogo','/api/wizard/profissionais','/api/wizard/meus-servicos']:raise Blocked('Rota fora da integração')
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
    def new_fixture(self):
        nonce=secrets.token_hex(8);accounts=[]
        for role in ['CLIENTE','PROFISSIONAL','CLIENTE']:
            identifier=str(uuid.uuid4());accounts.append({'id':identifier,'email':'wc32-'+nonce+'-'+str(len(accounts))+'@example.invalid','name':'WC32 fixture '+nonce+' '+str(len(accounts)),'role':role,'profile':str(uuid.uuid4()),'session':secrets.token_hex(32)})
        return {'nonce':nonce,'accounts':accounts,'service':str(uuid.uuid4()),'service_name':'WC32 fixture '+nonce}
    def prepare_statements(self,f):
        s=[]
        for a in f['accounts']:
            s.append({'sql':'INSERT INTO str_servicos.contas(id,nome,email,senha_hash,papel,email_confirmado) VALUES($1,$2,$3,$4,$5,true)','params':[a['id'],a['name'],a['email'],'fixture-disabled-'+f['nonce'],a['role']]})
            s.append({'sql':"INSERT INTO str_servicos.sessoes(token_hash,conta_id,expira_em) VALUES($1,$2,now()+interval '1 hour')",'params':[digest(a['session'].encode()),a['id']]})
        c,p,_=f['accounts']
        s.extend([
          {'sql':"INSERT INTO str_servicos.candidaturas_profissionais(conta_id,cidade,uf,especialidade,status) VALUES($1,'Salto','SP','Limpeza','APROVADO')",'params':[p['id']]},
          {'sql':'INSERT INTO str_servicos.clientes(id,conta_id,nome,email) VALUES($1,$2,$3,$4)','params':[c['profile'],c['id'],c['name'],c['email']]},
          {'sql':"INSERT INTO str_servicos.profissionais(id,conta_id,nome_exibicao,cidade,uf,status_validacao,ativo) VALUES($1,$2,$3,'Salto','SP','APROVADO',true)",'params':[p['profile'],p['id'],p['name']]},
          {'sql':'INSERT INTO str_servicos.servicos(id,nome) VALUES($1,$2)','params':[f['service'],f['service_name']]},
          {'sql':'INSERT INTO str_servicos.profissional_servicos(profissional_id,servico_id) VALUES($1,$2)','params':[p['profile'],f['service']]},
          {'sql':'SELECT 1 AS prepared'}])
        return s
    def cleanup(self,f):
        # Identidades exatas geradas e persistidas antes de qualquer escrita.
        for a in f['accounts']:
            rows=self.db('SELECT id,nome,email,papel FROM str_servicos.contas WHERE id=$1 OR email=$2',[a['id'],a['email']])
            if rows and (len(rows)!=1 or rows[0]!={'id':a['id'],'nome':a['name'],'email':a['email'],'papel':a['role']}):raise Blocked('Fixture não corresponde à identidade; limpeza recusada')
        services=self.db('SELECT id,nome FROM str_servicos.servicos WHERE id=$1',[f['service']])
        if services and services!=[{'id':f['service'],'nome':f['service_name']}]:raise Blocked('Serviço fora da fixture; limpeza recusada')
        for a in f['accounts']:
            table='profissionais' if a['role']=='PROFISSIONAL' else 'clientes'
            profiles=self.db('SELECT id,conta_id FROM str_servicos.'+table+' WHERE conta_id=$1 OR id=$2',[a['id'],a['profile']])
            if profiles and profiles!=[{'id':a['profile'],'conta_id':a['id']}]:raise Blocked('Perfil fora da fixture; limpeza recusada')
        ids=[a['id'] for a in f['accounts']];p=f['accounts'][1]
        statements=[{'sql':'DELETE FROM str_servicos.profissional_servicos WHERE profissional_id=$1 AND servico_id=$2','params':[p['profile'],f['service']]},
          {'sql':'DELETE FROM str_servicos.auditoria_aprovacoes WHERE candidatura_id IN(SELECT id FROM str_servicos.candidaturas_profissionais WHERE conta_id=ANY($1::uuid[]))','params':[ids]},
          {'sql':'DELETE FROM str_servicos.profissionais WHERE conta_id=ANY($1::uuid[])','params':[ids]},
          {'sql':'DELETE FROM str_servicos.clientes WHERE conta_id=ANY($1::uuid[])','params':[ids]},
          {'sql':'DELETE FROM str_servicos.contas WHERE id=ANY($1::uuid[])','params':[ids]},
          {'sql':'DELETE FROM str_servicos.servicos WHERE id=$1 AND nome=$2','params':[f['service'],f['service_name']]},
          {'sql':'SELECT (SELECT count(*) FROM str_servicos.contas WHERE id=ANY($1::uuid[]))+(SELECT count(*) FROM str_servicos.servicos WHERE id=$2) AS remaining','params':[ids,f['service']]}]
        rows=self.db(statements=statements,write=True)
        if not rows or int(rows[0]['remaining'])!=0:raise Blocked('Limpeza não confirmada')
    def verify(self):
        def action():
            for path,marker in [('/','Mais praticidade'),('/servicos','Serviços da Agência STR'),('/contratar','Escolha seu serviço'),('/wizard/cadastro','Cadastro de cliente'),('/wizard/profissional','Cadastro de profissional'),('/wizard/entrar','Entrar'),('/wizard/conta','Minha conta'),('/wizard/profissionais','Escolher profissional')]:
                if marker not in self.http(path,200,json_body=False):raise Blocked('Conteúdo esperado ausente: '+path)
            self.http('/api/catalogo',200);self.http('/api/wizard/profissionais',401)
            self.ctx.log('PASS | páginas públicas e entradas de cadastro acessíveis; seleção sem sessão protegida')
            if self.private_path.exists():
                if self.private_path.is_symlink():raise Blocked('Arquivo privado simbólico')
                previous=json.loads(self.private_path.read_text());self.validate_fixture(previous);self.cleanup(previous);self.private_path.unlink()
            f=self.new_fixture();self.validate_fixture(f);atomic_json(self.private_path,f);self.fixture=f
            for a in f['accounts']:self.ctx.redactor.add(a['session'])
            try:
                self.db(statements=self.prepare_statements(f),write=True)
                c,p,outsider=f['accounts'];route='/api/wizard/profissionais?servico='+f['service']
                public=self.http('/api/catalogo',200)
                if not any(s['id']==f['service'] for s in public['servicos']) or public.get('profissionais')!=[]:raise Blocked('Catálogo público expõe profissionais ou omite serviço ativo da fixture')
                self.http(route,403,outsider['session']);self.http(route,403,p['session'])
                data=self.http(route,200,c['session'])
                if [x['id'] for x in data['profissionais']]!=[p['profile']]:raise Blocked('Vínculo serviço/perfil ou ID canônico não confirmado')
                selected=route+'&id='+p['profile'];self.http(selected,200,c['session'])
                own=self.http('/api/wizard/meus-servicos',200,p['session'])
                if not any(x['id']==f['service'] and x['selecionado'] for x in own['servicos']):raise Blocked('Serviço não aparece na configuração do profissional')
                self.http('/api/wizard/meus-servicos',200,p['session'],payload={'servico_id':f['service'],'selecionado':False});self.http(selected,404,c['session'])
                self.http('/api/wizard/meus-servicos',200,p['session'],payload={'servico_id':f['service'],'selecionado':True});self.http(selected,200,c['session'])
                self.http(route+'&id='+p['id'],404,c['session'])
                self.db("UPDATE str_servicos.candidaturas_profissionais SET status='SUSPENSO' WHERE conta_id=$1",[p['id']],write=True)
                self.http(selected,404,c['session'])
                if self.http(route,200,c['session'])['profissionais']:raise Blocked('Profissional suspenso continua na oferta')
                self.ctx.log('PASS | seleção HML por serviço e perfil real; cliente sem vínculo e papel profissional bloqueados; suspensão impede escolha')
                self.db("UPDATE str_servicos.candidaturas_profissionais SET status='APROVADO' WHERE conta_id=$1",[p['id']],write=True)
                self.db('UPDATE str_servicos.contas SET email_confirmado=false WHERE id=$1',[p['id']],write=True);self.http(selected,404,c['session'])
                self.db('UPDATE str_servicos.contas SET email_confirmado=true WHERE id=$1',[p['id']],write=True)
                self.http('/api/wizard/meus-servicos',200,p['session'],payload={'servico_id':f['service'],'selecionado':False});self.http(selected,404,c['session'])
                self.ctx.log('PASS | contato revogado e retirada do vínculo ao serviço impedem seleção; nenhuma solicitação ou cobrança criada')
            finally:
                self.cleanup(f);self.fixture=None;self.private_path.unlink(missing_ok=True);self.ctx.log('PASS | três fixtures, sessões, perfis e serviço temporário removidos')
            return {'public_pages':8,'real_selection':'approved','fixtures':'removed','no_email':True}
        def reconcile(_):
            # Somente fixture própria; ação inteira é uma verificação nova de integração.
            if self.private_path.exists():
                f=json.loads(self.private_path.read_text());self.validate_fixture(f);self.cleanup(f);self.private_path.unlink()
            return RETRY
        self.ctx.step('integracao_hml',digest({'deployment':self.info['deployment_id'],'sources':self.fp}),action,effect='hml_write',reconcile=reconcile)
    def validate_fixture(self,f):
        if not re.fullmatch(r'[a-f0-9]{16}',str(f.get('nonce',''))) or len(f.get('accounts',[]))!=3:raise Blocked('Arquivo de fixture inválido')
        if f.get('service_name')!='WC32 fixture '+f['nonce']:raise Blocked('Serviço de fixture inválido')
        uuid.UUID(f['service'])
        for i,a in enumerate(f['accounts']):
            uuid.UUID(a['id']);uuid.UUID(a['profile'])
            if a['name']!='WC32 fixture '+f['nonce']+' '+str(i) or a['email']!='wc32-'+f['nonce']+'-'+str(i)+'@example.invalid' or a['role']!=('PROFISSIONAL' if i==1 else 'CLIENTE') or not re.fullmatch(r'[a-f0-9]{64}',a['session']):raise Blocked('Identidade de fixture inválida')
    def alias(self):
        def move():
            actual=self.inspect(self.info['base'])
            if actual==self.info['deployment_id']:return {'already':True,'id':actual}
            if actual!=self.info['old_id']:raise Blocked('Alias mudou fora deste módulo; não sobrescrever')
            self.vc(['alias','set',self.info['new_url'],urlparse(self.info['base']).hostname],effect='hml_write')
            if self.inspect(self.info['base'])!=self.info['deployment_id']:raise Blocked('Alias não confirmado')
            return {'id':self.info['deployment_id']}
        self.ctx.step('alias_integrado',digest({'id':self.info['deployment_id'],'base':self.info['base']}),move,effect='hml_write',reconcile=lambda _:({'id':self.info['deployment_id']} if self.inspect(self.info['base'])==self.info['deployment_id'] else RETRY))
        if self.inspect(self.info['base'])!=self.info['deployment_id']:raise Blocked('Alias foi alterado após aprovação; não remapear silenciosamente')
