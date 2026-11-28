"""WC-3.0: WC-005 e vínculos reais, restritos à homologação conhecida."""
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import concurrent.futures,json,os,re,secrets,sys,tempfile,time
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,atomic_json,close_local,matches
PROJECT='jolly-bread-07744005';HML='br-late-glitter-b60qopbx'
HOST='ep-shiny-glade-b6bdf08p.c-2.sa-east-1.aws.neon.tech';SCOPE='str-software'
BRANCH='feat/str-025-modelagem-neon'
GATES=['STR_EMAIL_WORKFLOWS_ENABLED','STR_EMAIL_ANTIABUSE_READY','STR_RATE_LIMIT_ENABLED','STR_PROFILE_LINKS_ENABLED']
CONFIGS=['package.json','package-lock.json','tsconfig.json','next-env.d.ts','next.config.ts','next.config.js','next.config.mjs','postcss.config.js','postcss.config.mjs','postcss.config.cjs','tailwind.config.ts','tailwind.config.js','tailwind.config.mjs','eslint.config.js','eslint.config.mjs','eslint.config.cjs','vercel.json']
TRIGGERS=['clientes_validar_conta','profissionais_validar_conta','contas_proteger_papel','candidaturas_sincronizar_perfil','contas_sincronizar_email']

def parse_env(text):
    result={}
    for line in text.splitlines():
        m=re.match(r'^\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=\s*(.*)$',line)
        if not m:continue
        value=m[2].strip()
        if value.startswith('"'):
            try:value=json.loads(value)
            except ValueError:continue
        elif len(value)>=2 and value[0]==value[-1]=="'":value=value[1:-1]
        result[m[1]]=value
    return result

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs);package=Path(__file__).parent
    sqlplan=json.loads((package/'wc30-sql.json').read_text());backup_name='backup-str-wc005-'+sqlplan['sha256'][:12]
    info={};private={};connection=[None]
    private_path=Path.home()/'.config/str-servicos/wc30-fixtures.json'
    def authorizer(args):
        if args==['node',str(package/'hml_db.cjs')]:return True
        if not args or '--scope' not in args and args[0]!='neon':return False
        if args[0]=='neon':
            return args[1:3]==['branches','create'] and '--project-id' in args and args[args.index('--project-id')+1]==PROJECT and '--parent' in args and args[args.index('--parent')+1]==HML and '--name' in args and args[args.index('--name')+1]==backup_name and '--no-compute' in args and '--no-secrets' in args
        if args[0]!='vercel' or args[args.index('--scope')+1]!=SCOPE:return False
        if args[1]=='deploy':
            return '--environment' in args and args[args.index('--environment')+1]=='preview' and '--cwd' in args and args[args.index('--cwd')+1]==info.get('stage') and all(g+'=true' in args for g in GATES)
        if args[1:3]==['alias','set']:return len(args)>=5 and args[3]==info.get('new_url') and args[4]==urlparse(info.get('base','')).hostname
        if args[1]=='curl':
            return args[2].split('?')[0] in ['/api/wizard/cadastrar','/api/wizard/entrar','/api/wizard/perfil'] and '--deployment' in args and args[args.index('--deployment')+1]==info.get('new_url')
        return False
    ctx=Context(root,logs/'core','wc30-hml',allowed=('read','verify','local','git_local','hml_write'),hml_authorizer=authorizer)
    def vc(args,effect='read',**kw):return ctx.command(['vercel',*args,'--scope',SCOPE],effect=effect,**kw)
    def neon(args,effect='read'):return ctx.command(['neon',*args],effect=effect)
    def git(args):return ctx.command(['git',*args])
    def save_info():ctx.state['hml']=info;ctx.save()
    def save_private():atomic_json(private_path,private)
    def inspect(url):
        r=vc(['inspect',url]);text=re.sub(r'\x1b\[[0-9;]*m','',r.stdout+r.stderr);ids=set(re.findall(r'\bdpl_[A-Za-z0-9]+\b',text))
        if len(ids)!=1 or not re.search(r'status\s+[●○]?\s*ready\b',text,re.I) or not re.search(r'target\s+preview\b',text,re.I):raise Blocked('Destino não confirmado como Ready/Preview')
        return ids.pop()
    def resolve_connection():
        if connection[0]:return connection[0]
        candidates=[]
        for p in [root/'.env.homologacao',root/'.env.local',root/'.env',root/'.vercel/.env.preview.local']:
            if p.is_file() and not p.is_symlink():
                values=parse_env(p.read_text(errors='replace'));candidates.extend(values[k] for k in ('DATABASE_URL_UNPOOLED','DATABASE_URL') if values.get(k))
        if os.environ.get('DATABASE_URL_UNPOOLED'):candidates.append(os.environ['DATABASE_URL_UNPOOLED'])
        def valid(value):
            try:
                u=urlparse(value)
                return u.scheme in ('postgres','postgresql') and u.hostname in (HOST,HOST.replace('.','-pooler.',1)) and u.username=='neondb_owner' and bool(u.password) and u.path=='/neondb' and u.port in (None,5432) and parse_qs(u.query).get('sslmode')==['require']
            except ValueError:return False
        accepted={x for x in candidates if valid(x)}
        if not accepted:
            result=neon(['connection-string',HML,'--project-id',PROJECT])
            accepted={x for x in re.findall(r'postgres(?:ql)?://[^\s\x22\x27]+',result.stdout) if valid(x)}
        if not accepted:raise Blocked('Conexão HML conhecida não localizada')
        if len({(urlparse(x).username,urlparse(x).password) for x in accepted})!=1:raise Blocked('Credenciais HML divergentes')
        connection[0]=sorted(accepted,key=lambda x:('-pooler.' in urlparse(x).hostname,x))[0];ctx.redactor.add(connection[0]);ctx.redactor.add(urlparse(connection[0]).password)
        return connection[0]
    def db(sql=None,params=(),*,statements=None,expected=None,write=False):
        payload={'connectionString':resolve_connection(),'mode':'transaction' if statements is not None else 'expect_error' if expected else 'query'}
        if statements is not None:payload['statements']=statements
        else:payload.update(sql=sql,params=list(params))
        if expected:payload['expected']=expected
        initial_read=(not write and statements is None and expected is None and not params and isinstance(sql,str) and sql.strip().rstrip(';').upper()=='SELECT CURRENT_DATABASE()')
        if initial_read:payload['timeoutMs']=15000
        if info.get('dns_order')=='ipv4first':payload['dnsResultOrder']='ipv4first'
        def invoke():
            result=ctx.command(['node',str(package/'hml_db.cjs')],effect='hml_write' if write else 'read',input=json.dumps(payload),timeout=80)
            try:return json.loads(result.stdout)
            except ValueError:raise Blocked('Driver HML retornou resposta inválida') from None
        def diagnostic(data):
            code=data.get('code','NEON_HTTP_FAILURE')
            if not isinstance(code,str) or not re.fullmatch(r'[A-Z0-9_]{3,40}',code):code='NEON_HTTP_FAILURE'
            path=ctx.run_dir/('diagnostico-sql-'+str(time.time_ns())+'.json')
            atomic_json(path,ctx.redactor.public({'code':code,'dns_order':payload.get('dnsResultOrder','default'),'error':data.get('error',{})}))
            ctx.log('DIAGNOSTICO SQL | '+str(path))
            error=data.get('error',{})
            if error.get('message'):ctx.log('CAUSA SQL | '+ctx.redactor.clean(error['message'])[:400])
            seen=set()
            for cause in error.get('causes',[]):
                marker=(cause.get('code'),cause.get('syscall'),cause.get('hostname'),cause.get('address'))
                if marker in seen or not any(marker):continue
                seen.add(marker)
                ctx.log('CAUSA REDE | '+ctx.redactor.clean(' | '.join(str(x) for x in marker if x))[:400])
            return code
        data=invoke()
        if data.get('ok') is not True:
            code=diagnostic(data)
            # Recuperação limitada à consulta inicial, literal e sem parâmetros.
            # DDL, DML e transações NUNCA são reenviadas por esta lógica.
            readonly_probe=initial_read
            if code=='NEON_HTTP_FAILURE' and readonly_probe and payload.get('dnsResultOrder')!='ipv4first':
                ctx.log('RECUPERACAO REDE | uma consulta de leitura com preferência IPv4; nenhuma mutação')
                payload['dnsResultOrder']='ipv4first';data=invoke()
                if data.get('ok') is True:
                    info['dns_order']='ipv4first';save_info()
                    ctx.log('PASS | consulta inicial respondeu com preferência IPv4; causa anterior registrada, sem presumir sua origem')
                else:code=diagnostic(data)
            if data.get('ok') is not True:raise Blocked('Operação HML recusada: '+code)
        return data.get('rows',[])
    def scalar(sql,params=()):
        rows=db(sql,params);return next(iter(rows[0].values())) if rows else None
    def schema_state():
        rows=db("""SELECT (SELECT trim(sha256) FROM str_servicos.wizard_migrations WHERE codigo='WC-005') AS history,
         (SELECT count(*)::int FROM information_schema.columns WHERE table_schema='str_servicos' AND table_name IN ('clientes','profissionais') AND column_name='conta_id') AS columns,
         (SELECT count(*)::int FROM pg_trigger WHERE tgname=ANY($1::text[]) AND NOT tgisinternal AND tgenabled='O' AND tgrelid IN ('str_servicos.clientes'::regclass,'str_servicos.profissionais'::regclass,'str_servicos.contas'::regclass,'str_servicos.candidaturas_profissionais'::regclass)) AS triggers,
         (SELECT count(*)::int FROM pg_indexes WHERE schemaname='str_servicos' AND indexname IN ('clientes_conta_id_unico','profissionais_conta_id_unico') AND indexdef LIKE 'CREATE UNIQUE INDEX%') AS indexes""",[TRIGGERS])
        return rows[0]
    def applied(state):return state.get('history')==sqlplan['sha256'] and state.get('columns')==2 and state.get('triggers')==5 and state.get('indexes')==2
    def pristine(state):return state.get('history') is None and all(state.get(k)==0 for k in ('columns','triggers','indexes'))
    def branches():return json.loads(neon(['branches','list','--project-id',PROJECT,'--output','json']).stdout)
    def backup_existing():
        found=[b for b in branches() if b.get('name')==backup_name]
        if not found:return None
        if len(found)!=1 or found[0].get('parent_id')!=HML or found[0].get('current_state')!='ready':raise Blocked('Backup existente não corresponde à HML pronta')
        return {'id':found[0]['id'],'name':backup_name,'parent':HML}
    def create_backup():
        found=[b for b in branches() if b.get('name')==backup_name]
        if not found:
            neon(['branches','create','--project-id',PROJECT,'--parent',HML,'--name',backup_name,'--no-compute','--no-secrets','--output','json'],effect='hml_write')
        for attempt in range(15):
            found=[b for b in branches() if b.get('name')==backup_name]
            if len(found)==1 and found[0].get('parent_id')==HML and found[0].get('current_state')=='ready':return {'id':found[0]['id'],'name':backup_name,'parent':HML}
            if found and (len(found)!=1 or found[0].get('parent_id')!=HML):raise Blocked('Backup criado com origem inesperada')
            time.sleep(2)
        raise Blocked('Backup ainda não ficou pronto; migração não iniciada')
    def migration_reconcile(entry):
        s=schema_state()
        if applied(s):return {'sha256':sqlplan['sha256'],'already_applied':True}
        if pristine(s):return RETRY
        raise Blocked('WC-005 parcial ou divergente; nenhuma DDL adicional')
    def migrate():
        s=schema_state()
        if applied(s):return {'sha256':sqlplan['sha256'],'already_applied':True}
        if not pristine(s):raise Blocked('Estado WC-005 parcial/divergente')
        before=db('SELECT (SELECT count(*) FROM str_servicos.contas)::text AS contas,(SELECT count(*) FROM str_servicos.clientes)::text AS clientes,(SELECT count(*) FROM str_servicos.profissionais)::text AS profissionais')[0]
        statements=[{'sql':"SET LOCAL lock_timeout='5s'"},{'sql':"SET LOCAL statement_timeout='30s'"},
            {'sql':"SELECT pg_advisory_xact_lock(hashtext('STR-WC-005'))"},
            {'sql':"DO $$ BEGIN IF EXISTS(SELECT 1 FROM str_servicos.wizard_migrations WHERE codigo='WC-005') THEN RAISE EXCEPTION 'WC005 ja aplicada'; END IF; END $$"}]
        statements += [{'sql':s} for s in sqlplan['statements']]
        statements += [{'sql':"INSERT INTO str_servicos.wizard_migrations(codigo,sha256) VALUES('WC-005',$1)",'params':[sqlplan['sha256']]},{'sql':'SELECT 1 AS applied'}]
        db(statements=statements,write=True)
        if not applied(schema_state()):raise Blocked('WC-005 executada mas estrutura/histórico não confirmados')
        after=db('SELECT (SELECT count(*) FROM str_servicos.contas)::text AS contas,(SELECT count(*) FROM str_servicos.clientes)::text AS clientes,(SELECT count(*) FROM str_servicos.profissionais)::text AS profissionais')[0]
        if after!=before:raise Blocked('Contagens mudaram durante a migração; investigar antes da publicação')
        return {'sha256':sqlplan['sha256'],'counts_preserved':True}
    def http(method,route,payload=None,sid=None):
        with tempfile.TemporaryDirectory(prefix='str-wc30-http-') as tmp:
            tmp=Path(tmp);body=tmp/'body';headers=tmp/'headers'
            args=['curl',route,'--deployment',info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request',method,'--output',str(body),'--dump-header',str(headers),'--write-out','WC_HTTP:%{http_code}']
            if payload is not None:
                p=tmp/'payload';p.write_text(json.dumps(payload));args+=['--header','Content-Type: application/json','--data-binary','@'+str(p)]
            if sid:
                ctx.redactor.add(sid);p=tmp/'cookie';p.write_text('Cookie: str_wc_session='+sid+'\n');args+=['--header','@'+str(p)]
            result=vc(args,effect='hml_write' if method=='POST' else 'read',timeout=60)
            codes=re.findall(r'WC_HTTP:(\d{3})',result.stdout)
            if not codes or not body.is_file():raise Blocked('Resposta HTTP não identificável')
            try:data=json.loads(body.read_text())
            except ValueError:raise Blocked('Resposta HTTP não JSON; verificar proteção/aplicação') from None
            cookie=None
            if headers.is_file():
                found=re.search(r'(?im)^set-cookie:\s*str_wc_session=([a-f0-9]{64})(?:;|\s|$)',headers.read_text())
                if found:cookie=found[1];ctx.redactor.add(cookie)
            return int(codes[-1]),data,cookie
    def expect(method,route,status,payload=None,sid=None):
        code,data,cookie=http(method,route,payload,sid)
        if code!=status:raise Blocked(route.split('?')[0]+': esperado HTTP '+str(status)+', recebido '+str(code))
        return data,cookie
    def fixture_rows():
        return db('SELECT id,email,nome,papel,email_confirmado FROM str_servicos.contas WHERE email=ANY($1::text[])',[ [v['email'] for v in private['accounts'].values()] ])
    def ensure_fixtures():
        for role,account in private['accounts'].items():
            ctx.redactor.add(account['password'])
            existing=db('SELECT id,nome,papel FROM str_servicos.contas WHERE lower(email)=$1',[account['email']])
            papel='PROFISSIONAL' if role=='p' else 'CLIENTE'
            if existing:
                if len(existing)!=1 or existing[0]['nome']!=account['name'] or existing[0]['papel']!=papel:raise Blocked('Colisão com conta fora da fixture; não alterar')
                account['id']=existing[0]['id']
            else:
                payload={'nome':account['name'],'email':account['email'],'senha':account['password'],'papel':papel}
                if role=='p':payload.update(cidade='Salto',uf='SP',especialidade='Limpeza')
                expect('POST','/api/wizard/cadastrar',201,payload)
                existing=db('SELECT id,nome,papel FROM str_servicos.contas WHERE lower(email)=$1',[account['email']])
                if len(existing)!=1:raise Blocked('Fixture cadastrada sem ID confirmado')
                account['id']=existing[0]['id']
            if not account.get('session'):
                _,sid=expect('POST','/api/wizard/entrar',200,{'email':account['email'],'senha':account['password']})
                if not sid:raise Blocked('Sessão da fixture não identificada')
                account['session']=sid
            save_private()
        return {'accounts':3,'scope':'fixture_only'}
    def guarded_update(sql,params):
        # Todos os chamadores usam IDs e endereços exclusivos já verificados.
        return db(sql,params,write=True)
    def case(name,fn):
        return ctx.step(name,digest({'deployment':info['deployment_id'],'case':name,'run':private['run']}),fn,effect='hml_write',reconcile=lambda _:RETRY)
    def get_profile(role):
        data,_=expect('GET','/api/wizard/perfil',200,sid=private['accounts'][role]['session']);return data['perfil']
    try:
        with Lock(logs/'core/locks/wc30-hml.lock'):
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da homologada')
            predecessor=json.loads((logs/'core/state/wc29-core-v1.json').read_text())
            module=predecessor.get('module_state',{})
            if module.get('local')!='aprovado' or not module.get('closed_local'):raise Blocked('WC-2.9 local ainda não concluído no núcleo')
            git(['merge-base','--is-ancestor',module['commit'],'HEAD'])
            registry=json.loads((package/'package-manifest.json').read_text())
            for rel,sha in registry['files'].items():
                if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Pacote do núcleo alterado: '+rel)
            files=json.loads((package/'wc29-files.json').read_text())
            if not matches(root,files):raise Blocked('Código WC-2.9 divergiu do aprovado')
            if hash_file(root/sqlplan['path'])!=sqlplan['sha256']:raise Blocked('Migração WC-005 alterada')
            active=json.loads((logs/'v2.6-preview-checkpoint.json').read_text())
            pid=json.loads((root/'.vercel/project.json').read_text()).get('projectId')
            if active.get('projectId')!=pid or not re.fullmatch(r'https://str-servicos-hml-[a-f0-9]{16}-str-software\.vercel\.app',active.get('base','')):raise Blocked('Identidade Vercel HML divergente')
            info=ctx.state.get('hml') or {'base':active['base'],'old_url':active['url'],'old_id':active['deploymentId'],'projectId':pid,'migration_sha':sqlplan['sha256']}
            if info['projectId']!=pid or info['base']!=active['base'] or info['migration_sha']!=sqlplan['sha256']:raise Blocked('Checkpoint HML de outro contexto')
            save_info()
            core_fp=digest({'python':sys.version,'core':hash_file(package/'core.py'),'tests':hash_file(package/'tests/test_core.py')})
            ctx.step('testes_nucleo_hml',core_fp,lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_core.py','-v'],effect='verify') and {'passed':True})
            ctx.probe('neon-backup',['neon','--version'],['neon','branches','create','--help'],['--parent','--no-compute','--no-secrets'])
            ctx.probe('vercel-deploy',['vercel','--version'],['vercel','deploy','--help'],['--environment','--env'])
            ctx.probe('vercel-curl',['vercel','--version'],['vercel','curl','--help'],['--deployment'])
            project=vc(['project','inspect','str-servicos-domesticos'])
            if not pid or not re.search(r'(?<![A-Za-z0-9_])'+re.escape(pid)+r'(?![A-Za-z0-9_])',project.stdout+project.stderr):raise Blocked('Projeto Vercel não corresponde ao vínculo')
            known=branches();branch=next((x for x in known if x.get('id')==HML),None)
            if not branch or branch.get('name')!='homologacao' or branch.get('primary') or branch.get('default'):raise Blocked('Branch Neon HML não confirmada')
            computes=json.loads(neon(['postgres','computes','list','--project-id',PROJECT,'--branch',HML,'--output','json']).stdout)
            if not any(x.get('branch_id')==HML and x.get('host')==HOST and not x.get('disabled',False) for x in computes):raise Blocked('Endpoint HML divergente')
            if scalar('SELECT current_database()')!='neondb':raise Blocked('Banco HML divergente')
            alias_id=inspect(info['base'])
            if alias_id not in {info['old_id'],info.get('deployment_id')}:raise Blocked('Alias aponta para publicação não registrada')
            with tempfile.TemporaryDirectory(prefix='str-wc30-env-') as tmp:
                p=Path(tmp)/'preview.env';vc(['env','pull',str(p),'--environment','preview','--yes']);env=parse_env(p.read_text())
            if env.get('STR_PUBLIC_BASE_URL')!=info['base'] or any(env.get(g)!='false' for g in GATES[:3]) or env.get(GATES[3]) not in (None,'','false'):
                raise Blocked('Configuração global Preview deve continuar desativada com base correta')
            before_state=schema_state()
            if not pristine(before_state) and not applied(before_state):raise Blocked('WC-005 parcial/divergente antes do backup; nenhuma mutação')
            if applied(before_state) and ctx.state['steps'].get('backup_neon_wc005',{}).get('status')!='passed':raise Blocked('WC-005 já existe sem backup confirmado neste núcleo; não criar backup posterior como se fosse anterior')
            fp=digest({'project':PROJECT,'branch':HML,'migration':sqlplan['sha256']})
            backup=ctx.step('backup_neon_wc005',fp,create_backup,effect='hml_write',reconcile=lambda _:backup_existing() or RETRY)
            actual_backup=backup_existing()
            if not actual_backup or actual_backup['id']!=backup['id']:raise Blocked('Branch de recuperação aprovada ausente/divergente')
            ctx.step('migracao_wc005',fp,migrate,effect='hml_write',reconcile=migration_reconcile)
            if not applied(schema_state()):raise Blocked('WC-005 aprovada antes, mas estrutura atual divergiu')
            # Publicação sempre de pacote novo isolado, sem arquivos privados.
            stage=ctx.run_dir/'pacote'
            def deployment_reconcile(entry):
                if info.get('new_url'):
                    info['deployment_id']=inspect(info['new_url']);save_info();return {'url':info['new_url'],'id':info['deployment_id']}
                if not info.get('deploy_submitted'):return RETRY
                raise Blocked('Deploy anterior incerto sem URL; consultar Vercel antes de repetir')
            def deploy():
                stage.mkdir();selected={}
                for name in CONFIGS:
                    p=root/name
                    if p.is_symlink():raise Blocked('Arquivo simbólico de publicação')
                    if p.is_file():selected[name]=p.read_bytes()
                for area in ('src','public'):
                    folder=root/area
                    if folder.is_symlink():raise Blocked('Diretório simbólico de publicação')
                    if not folder.exists():continue
                    for p in folder.rglob('*'):
                        if p.is_symlink():raise Blocked('Arquivo simbólico de publicação')
                        if p.is_file():
                            rel=p.relative_to(root).as_posix()
                            if any(x.startswith('.') for x in p.relative_to(folder).parts):raise Blocked('Arquivo oculto em publicação')
                            selected[rel]=p.read_bytes()
                previous=json.loads((logs/'v2.4-preview-checkpoint.json').read_text());manifest=json.loads((Path(previous['pacote']).parent/'manifesto.json').read_text())
                expected_src={p for p in manifest if p.startswith('src/')}|{p for p in files if p.startswith('src/')}
                if {p for p in selected if p.startswith('src/')}!=expected_src:raise Blocked('Inventário src divergiu do módulo aprovado')
                for rel,sha in manifest.items():
                    if rel.startswith('src/') and rel not in files and digest(selected[rel])!=sha:raise Blocked('Código fora do módulo mudou')
                for rel,data in selected.items():
                    from .core import scan_source
                    scan_source(rel,data,ctx.redactor);dst=stage/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
                if 'vercel.json' in selected:
                    cfg=json.loads(selected['vercel.json'])
                    if cfg.get('alias') or cfg.get('env') or cfg.get('build',{}).get('env'):raise Blocked('Configuração Vercel com alias/env precisa de revisão')
                (stage/'.vercel').mkdir();link=json.loads((root/'.vercel/project.json').read_text());(stage/'.vercel/project.json').write_text(json.dumps({k:link[k] for k in ('projectId','orgId') if k in link}))
                (stage/'.vercelignore').write_text('.env*\n**/.env*\n.git\nnode_modules\n.next\n*.log\n')
                atomic_json(ctx.run_dir/'manifesto-publicacao.json',{p:digest(v) for p,v in selected.items()})
                info['stage']=str(stage);save_info()
                args=['deploy','--environment','preview','--yes','--cwd',str(stage)]
                for gate in GATES:args+=['--env',gate+'=true']
                # Captura URL antes de tratar falha; sem timeout cego/republicação.
                info['deploy_submitted']=True;save_info()
                result=vc(args,effect='hml_write',timeout=300)
                urls=re.findall(r'https://[a-z0-9-]+\.vercel\.app\b',result.stdout)
                if not urls:raise Blocked('Publicação sem URL identificável; não repetir automaticamente')
                info['new_url']=urls[-1];save_info();info['deployment_id']=inspect(info['new_url']);save_info()
                return {'url':info['new_url'],'id':info['deployment_id']}
            deployment=ctx.step('preview_perfis',digest({'migration':fp,'local_commit':module['commit']}),deploy,effect='hml_write',reconcile=deployment_reconcile)
            info['new_url']=deployment['url'];info['deployment_id']=deployment['id'];save_info();inspect(info['new_url'])
            if ctx.state.get('complete'):
                if inspect(info['base'])!=info['deployment_id']:raise Blocked('Alias mudou após homologação; não mover novamente de forma automática')
                private_path.unlink(missing_ok=True)
                ctx.log('SKIP | WC-3.0 HML já concluído; nenhuma migração, fixture ou publicação repetida')
            else:
                if private_path.exists():private=json.loads(private_path.read_text())
                else:
                    nonce=secrets.token_hex(6);private={'run':nonce,'accounts':{r:{'name':'STR WC30 '+nonce+' '+r,'email':'strwc30-'+nonce+'-'+r+'@example.invalid','password':'StrWc30!'+secrets.token_hex(16)} for r in ('a','b','p')}};save_private()
                if not re.fullmatch(r'[a-f0-9]{12}',private.get('run','')) or set(private.get('accounts',{}))!={'a','b','p'}:raise Blocked('Estado privado da fixture inválido')
                for r,a in private['accounts'].items():
                    if a['email']!='strwc30-'+private['run']+'-'+r+'@example.invalid' or a['name']!='STR WC30 '+private['run']+' '+r:raise Blocked('Fixture fora do padrão exclusivo')
                    ctx.redactor.add(a['password'])
                    if a.get('session'):ctx.redactor.add(a['session'])
                def permission_tests():
                    expect('GET','/api/wizard/perfil',401);expect('POST','/api/wizard/perfil',401,{})
                    return {'unauthenticated':401}
                case('perfis_sem_sessao',permission_tests)
                ctx.step('fixtures_perfis',digest({'run':private['run'],'deployment':info['deployment_id']}),ensure_fixtures,effect='hml_write',reconcile=lambda _:RETRY)
                if ctx.state['steps'].get('limpeza_fixtures',{}).get('status')!='passed':
                    live={row['email']:row for row in fixture_rows()}
                    for role,account in private['accounts'].items():
                        row=live.get(account['email'])
                        if not row or row['id']!=account['id'] or row['nome']!=account['name'] or row['papel']!=('PROFISSIONAL' if role=='p' else 'CLIENTE'):
                            raise Blocked('Fixture privada não corresponde aos registros reais; nenhuma alteração adicional')
                        me,_=expect('GET','/api/wizard/eu',200,sid=account['session'])
                        if me.get('conta',{}).get('id')!=account['id'] or me['conta'].get('email')!=account['email']:
                            raise Blocked('Sessão não pertence à própria fixture; nenhuma alteração adicional')
                A=private['accounts']['a'];B=private['accounts']['b'];P=private['accounts']['p']
                def unconfirmed():expect('POST','/api/wizard/perfil',403,{},A['session']);return {'unconfirmed_client':403}
                case('cliente_nao_confirmado',unconfirmed)
                def confirm_fixture():
                    guarded_update('UPDATE str_servicos.contas SET email_confirmado=true WHERE id=ANY($1::uuid[]) AND email=ANY($2::text[])',[ [A['id'],B['id']],[A['email'],B['email']] ])
                    return {'fixture_emails_confirmed':2}
                case('preparar_contato_fixtures',confirm_fixture)
                def client_links():
                    a,_=expect('POST','/api/wizard/perfil',200,{'conta_id':B['id'],'papel':'PROFISSIONAL'},A['session']);aid=a['perfil']['id']
                    again,_=expect('POST','/api/wizard/perfil',200,{},A['session'])
                    if again['perfil']['id']!=aid:raise Blocked('Vínculo cliente não foi idempotente')
                    expect('GET','/api/wizard/perfil',404,sid=B['session'])
                    b,_=expect('POST','/api/wizard/perfil',200,{},B['session'])
                    own,_=expect('GET','/api/wizard/perfil?conta_id='+B['id'],200,sid=A['session'])
                    if own['perfil']['id']!=aid or b['perfil']['id']==aid:raise Blocked('Isolamento de perfis não comprovado')
                    return {'client_a':aid,'client_b':b['perfil']['id'],'isolated':True}
                case('vinculo_cliente_isolado',client_links)
                def concurrent_links():
                    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                        results=list(pool.map(lambda _:expect('POST','/api/wizard/perfil',200,{},A['session'])[0]['perfil']['id'],range(2)))
                    if len(set(results))!=1 or scalar('SELECT count(*)::int FROM str_servicos.clientes WHERE conta_id=$1',[A['id']])!=1:raise Blocked('Concorrência criou vínculo inconsistente')
                    return {'concurrent_requests':2,'profiles':1}
                case('concorrencia_vinculo',concurrent_links)
                def professional_link():
                    response,_=expect('POST','/api/wizard/perfil',200,{'status':'APROVADO'},P['session']);perfil=response['perfil']
                    if perfil['status_validacao']!='PENDENTE' or perfil['ativo'] is not False:raise Blocked('Vínculo profissional bypassou triagem')
                    return {'status':'PENDENTE','active':False}
                case('profissional_pendente',professional_link)
                def status_sync():
                    def candidate(status):guarded_update('UPDATE str_servicos.candidaturas_profissionais SET status=$1 WHERE conta_id=$2 AND EXISTS(SELECT 1 FROM str_servicos.contas WHERE id=$2 AND email=$3)',[status,P['id'],P['email']])
                    def email(value):guarded_update('UPDATE str_servicos.contas SET email_confirmado=$1 WHERE id=$2 AND email=$3',[value,P['id'],P['email']])
                    def check(status,active):
                        p=get_profile('p')
                        if p['status_validacao']!=status or p['ativo'] is not active:raise Blocked('Sincronização triagem/contato divergente')
                    candidate('APROVADO');check('APROVADO',False);email(True);check('APROVADO',True)
                    candidate('SUSPENSO');check('SUSPENSO',False);candidate('REJEITADO');check('REPROVADO',False)
                    candidate('APROVADO');check('APROVADO',True);email(False);check('APROVADO',False)
                    return {'approval_suspension_contact':'synchronized'}
                case('sincronizacao_triagem_contato',status_sync)
                def constraints():
                    db('INSERT INTO str_servicos.clientes(conta_id,nome,email) VALUES($1,$2,$3)',[P['id'],P['name'], 'role-'+P['email']],expected='23514',write=True)
                    db('UPDATE str_servicos.clientes SET conta_id=$1 WHERE conta_id=$2',[B['id'],A['id']],expected='23514',write=True)
                    db("UPDATE str_servicos.contas SET papel='PROFISSIONAL' WHERE id=$1",[A['id']],expected='23514',write=True)
                    return {'role_and_ownership_guards':'23514'}
                case('integridade_vinculos',constraints)
                def cleanup():
                    ids=[a['id'] for a in private['accounts'].values()];emails=[a['email'] for a in private['accounts'].values()];names=[a['name'] for a in private['accounts'].values()]
                    sub='SELECT id FROM str_servicos.contas WHERE id=ANY($1::uuid[]) AND email=ANY($2::text[]) AND nome=ANY($3::text[])'
                    params=[ids,emails,names]
                    statements=[{'sql':'DELETE FROM str_servicos.auditoria_aprovacoes WHERE candidatura_id IN (SELECT id FROM str_servicos.candidaturas_profissionais WHERE conta_id IN ('+sub+'))','params':params},
                        {'sql':'DELETE FROM str_servicos.profissionais WHERE conta_id IN ('+sub+')','params':params},
                        {'sql':'DELETE FROM str_servicos.clientes WHERE conta_id IN ('+sub+')','params':params},
                        {'sql':'DELETE FROM str_servicos.contas WHERE id IN ('+sub+')','params':params},
                        {'sql':'SELECT count(*)::int AS remaining FROM str_servicos.contas WHERE id=ANY($1::uuid[])','params':[ids]}]
                    remaining=db(statements=statements,write=True)
                    if not remaining or remaining[0]['remaining']!=0:raise Blocked('Limpeza da fixture não confirmada')
                    return {'accounts_removed':3,'scope':'own_fixtures_only'}
                case('limpeza_fixtures',cleanup)
                def move_alias():
                    current=inspect(info['base'])
                    if current==info['deployment_id']:return {'id':current,'already':True}
                    if current!=info['old_id']:raise Blocked('Alias foi movido para outra publicação; não substituir')
                    vc(['alias','set',info['new_url'],urlparse(info['base']).hostname],effect='hml_write')
                    if inspect(info['base'])!=info['deployment_id']:raise Blocked('Alias não confirmado após mudança')
                    return {'id':info['deployment_id']}
                ctx.step('alias_perfis',digest({'id':info['deployment_id'],'base':info['base']}),move_alias,effect='hml_write',reconcile=lambda _:({'id':info['deployment_id']} if inspect(info['base'])==info['deployment_id'] else RETRY))
                ctx.state['complete']=True;save_info();private_path.unlink(missing_ok=True);private.clear()
            doc=root/'docs/wizard-commander/STATUS-3.0.md'
            doc.write_text('# WC-3.0 — vínculo de perfis homologado em HML\n\nURL: '+info['base']+'\n\nDeployment: '+info['new_url']+'\n\nWC-005 aplicada em transação única, com backup Neon e histórico SHA-256. Perfis reais testados: sessão/contato, isolamento, idempotência, concorrência, profissional pendente, sincronização de triagem/contato e constraints de papel/titularidade. Três fixtures e seus dados associados removidos.\n\nGates ativos somente neste Preview isolado; configuração global Preview preservada. Sem envio de e-mail, push ou acesso à produção.\n\nPróximo módulo: integrar triagem/seleção ao ID de profissional vinculado, preservando autorização, antes de contratação.\n')
            scope=sorted(set(registry['files'])|{'tools/str_wizard/package-manifest.json','docs/wizard-commander/STATUS-3.0.md'})
            result=close_local(ctx,scope,'feat(perfis): homologa vinculos WC-005 no Preview HML','str/wc30-hml',logs/'backups')
            ctx.state['closure']=result;ctx.save()
            ctx.log('CONCLUIDO HML | WC-005, perfis reais e alias aprovados; fixtures removidas')
            ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
            ctx.log('URL HML | '+info['base']);ctx.log('ESCOPO | sem push, e-mail ou alteração de produção')
            return 0
    except Exception as error:
        ctx.log('BLOQUEADO | '+type(error).__name__+': '+str(error));return 2
    finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)
