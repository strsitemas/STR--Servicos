"""Execução, evidências e fechamento local. Sem regras de domínio STR Serviços.
Checkpoints públicos nunca devem conter credenciais ou respostas privadas.
"""
from __future__ import annotations
import fcntl,hashlib,json,os,re,signal,subprocess,tempfile,time
from dataclasses import dataclass
from pathlib import Path

VERSION='1.1.2'
RETRY=object()
class Blocked(RuntimeError):pass
class CommandError(Blocked):pass

def digest(value):
    raw=value if isinstance(value,bytes) else json.dumps(value,sort_keys=True,ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()
def hash_file(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def atomic_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_symlink():raise Blocked('Checkpoint simbólico não permitido')
    fd,name=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as out:
            os.fchmod(out.fileno(),0o600);json.dump(value,out,ensure_ascii=False,indent=2);out.write('\n');out.flush();os.fsync(out.fileno())
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)

class Redactor:
    def __init__(self,values=()):
        self.values=set()
        for value in values:self.add(value)
        for name,value in os.environ.items():
            if re.search(r'KEY|TOKEN|SECRET|PASSWORD|DATABASE_URL',name,re.I) and len(value)>=8:self.add(value)
    def add(self,value):
        if isinstance(value,str) and value:
            from urllib.parse import quote,quote_plus
            self.values.update([value,quote(value,safe=''),quote_plus(value,safe=''),json.dumps(value)[1:-1]])
    def clean(self,value):
        text=re.sub(r'\x1b\[[0-9;]*m','',str(value))
        for item in sorted(self.values,key=len,reverse=True):text=text.replace(item,'[SEGREDO]')
        text=re.sub(r'(?:postgres(?:ql)?|redis(?:s)?)://[^\s\x22\x27]+','[CONEXAO]',text)
        text=re.sub(r're_[A-Za-z0-9_-]{16,}|\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b','[CREDENCIAL]',text)
        text=re.sub(r'(?i)(bearer\s+)\S+',r'\1[SEGREDO]',text)
        text=re.sub(r'''(?ix)((?:password|api[_-]?key|secret|access[_-]?token|refresh[_-]?token|database_url)\s*["']?\s*[:=]\s*)("[^"]*"|'[^']*'|[^\s,;]+)''',r'\1[SEGREDO]',text)
        return text
    def public(self,value):
        if isinstance(value,str):return self.clean(value)
        if isinstance(value,dict):return {str(k):('[SEGREDO]' if re.search(r'(?i)(?:^|[_-])(?:password|secret|api[_-]?key|access[_-]?token|refresh[_-]?token|token|database[_-]?url|credentials?)$',str(k)) else self.public(v)) for k,v in value.items()}
        if isinstance(value,(list,tuple)):return [self.public(x) for x in value]
        return value

class Lock:
    def __init__(self,path):self.path=Path(path);self.fd=None
    def __enter__(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        if self.path.is_symlink():raise Blocked('Lock simbólico não permitido')
        self.fd=self.path.open('a')
        try:fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:self.fd.close();self.fd=None;raise Blocked('Outra execução já está ativa') from None
        return self
    def __exit__(self,*args):
        if self.fd:self.fd.close();self.fd=None

@dataclass
class Result:
    returncode:int
    stdout:str
    stderr:str
    timed_out:bool=False

class Context:
    def __init__(self,root,store,module,allowed=('read','verify','local','git_local'),secrets=(),hml_authorizer=None):
        self.root=Path(root).resolve();self.store=Path(store);self.module=module
        self.allowed=set(allowed);self.redactor=Redactor(secrets);self.hml_authorizer=hml_authorizer
        self.run_dir=self.store/'runs'/f'{module}-{time.time_ns()}'
        self.run_dir.mkdir(parents=True,mode=0o700)
        self.path=self.store/'state'/f'{module}.json'
        self.state=json.loads(self.path.read_text()) if self.path.exists() else {'schema':1,'module':module,'steps':{}}
        if self.state.get('schema')!=1 or self.state.get('module')!=module:raise Blocked('Checkpoint de outro módulo/schema')
        self.logs=[]
    def log(self,message):
        message=self.redactor.clean(message);self.logs.append(message);print(message,flush=True)
        (self.run_dir/'relatorio.md').write_text('# '+self.module+'\n\n'+'\n\n'.join(self.logs)+'\n')
    def save(self):atomic_json(self.path,self.redactor.public(self.state))
    def command(self,args,*,effect='read',input=None,timeout=90,ok=(0,),extra_env=None):
        if not isinstance(args,(list,tuple)) or not args:raise Blocked('Comando deve ser lista não vazia')
        args=list(map(str,args))
        if effect not in self.allowed:raise Blocked('Efeito fora da autorização deste módulo: '+effect)
        tool=Path(args[0]).name
        # Barreiras adicionais; não constituem sandbox para adapters Python.
        if tool=='git' and any(x in args[1:] for x in ('push','pull','fetch')):raise Blocked('Operação remota Git fora do escopo local')
        production=any(a=='--prod' or a in ('--environment=production','--target=production') or
            (a in ('--environment','--target') and i+1<len(args) and args[i+1]=='production')
            for i,a in enumerate(args))
        if production:raise Blocked('Produção fora do escopo')
        remote_mutation=(tool=='vercel' and len(args)>1 and (args[1] in ('deploy','redeploy','promote','remove','rm') or (len(args)>2 and args[1] in ('alias','env') and args[2] in ('set','add','update','remove','rm')))) or (
            tool=='neon' and any(x in args[1:] for x in ('create','delete','deploy','reset','restore')))
        # Ajuda/versão sem opções adicionais são somente leitura. Não aceitar
        # uma mutação parametrizada como se fosse uma sondagem de capacidades.
        documentation_only=(effect in ('read','verify') and tool in ('neon','vercel')
            and len(args)>=2 and args[-1] in ('--help','-h','--version')
            and all(re.fullmatch(r'[a-z][a-z0-9-]*',a) for a in args[1:-1]))
        if documentation_only:remote_mutation=False
        if effect=='hml_write':
            if self.hml_authorizer is None or self.hml_authorizer(args) is not True:raise Blocked('Comando HML não corresponde ao destino autorizado')
        elif remote_mutation or (tool in ('vercel','neon') and effect not in ('read','verify')):
            raise Blocked('Mutação remota fora do escopo local')
        if any(value in arg for value in self.redactor.values for arg in args if len(value)>=8):raise Blocked('Segredo conhecido na linha de comando; usar stdin')
        env={**os.environ,'CI':'1','NO_COLOR':'1','GIT_TERMINAL_PROMPT':'0','PAGER':'cat','PYTHONDONTWRITEBYTECODE':'1',**(extra_env or {})}
        try:
            proc=subprocess.Popen(args,cwd=self.root,stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env,start_new_session=True)
            timed=False
            try:out,err=proc.communicate(input=input,timeout=timeout)
            except subprocess.TimeoutExpired:
                timed=True
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                out,err=proc.communicate()
            result=Result(proc.returncode,out,err,timed)
        except OSError as error:
            result=Result(127,'',type(error).__name__)
        if result.timed_out or result.returncode not in ok:
            diagnostic=self.run_dir/f'diagnostico-{len(list(self.run_dir.glob("diagnostico-*")))+1}.txt'
            safe=self.redactor.clean('Comando: '+repr(args)+'\nCódigo: '+str(result.returncode)+'\nTimeout: '+str(result.timed_out)+'\n'+result.stdout+'\n'+result.stderr)
            diagnostic.write_text(safe[:60000]);diagnostic.chmod(0o600)
            self.log('DIAGNOSTICO | '+str(diagnostic))
            useful=[line for line in safe.splitlines() if re.search(r'error|failed|not found|unknown|permission|exception|timeout|cannot',line,re.I)]
            for line in useful[-4:]:self.log('CAUSA | '+line[:500])
            raise CommandError('Comando '+tool+' falhou; código '+str(result.returncode)+(' (timeout)' if result.timed_out else ''))
        return result
    def step(self,name,fingerprint,action,*,effect='verify',reconcile=None):
        if effect not in self.allowed:raise Blocked('Etapa não autorizada: '+name)
        entry=self.state['steps'].get(name,{})
        if entry.get('status')=='passed' and entry.get('fingerprint')==fingerprint:
            self.log('SKIP | '+name+' já aprovado para estes insumos');return entry.get('result')
        if entry.get('status') in ('running','uncertain') and entry.get('fingerprint')!=fingerprint:
            if effect not in ('read','verify'):raise Blocked('Insumos mudaram durante resultado incerto: '+name)
            entry['status']='failed'
        if entry.get('status') in ('running','uncertain'):
            if reconcile is None:raise Blocked('Resultado incerto em '+name+'; consultar estado antes de repetir')
            decision=reconcile(entry)
            if decision is RETRY:
                entry['status']='failed'
            elif decision is not None:
                result=self.redactor.public(decision)
                self.state['steps'][name]={**entry,'status':'passed','result':result,'reconciled':True};self.save()
                self.log('RECUPERADO | '+name+' confirmado no estado real');return result
            if decision is not RETRY and effect not in ('read','verify'):raise Blocked('Reconciliação não confirmou '+name+'; não repetir mutação')
        if entry.get('status')=='passed' and entry.get('fingerprint')!=fingerprint and effect not in ('read','verify'):
            raise Blocked('Insumos mudaram após mutação aprovada: '+name)
        self.state['steps'][name]={'status':'running','fingerprint':fingerprint,'effect':effect,'started':time.time()};self.save()
        try:result=self.redactor.public(action())
        except Exception as error:
            self.state['steps'][name].update(status='failed' if effect in ('read','verify') else 'uncertain',error=self.redactor.clean(type(error).__name__+': '+str(error)))
            self.save();raise
        self.state['steps'][name].update(status='passed',result=result,finished=time.time());self.save();self.log('PASS | '+name)
        return result
    def adopt(self,name,fingerprint,evidence):
        if self.state['steps'].get(name,{}).get('status')=='passed':return
        self.state['steps'][name]={'status':'passed','effect':'verify','fingerprint':fingerprint,'result':{'imported':True},'evidence':self.redactor.public(evidence),'runtime_history':'not_recorded; baseline established on import'}
        self.save();self.log('IMPORTADO | '+name+' preservado do checkpoint legado validado')
    def probe(self,name,version_args,help_args,required=(),help_ok=(0,)):
        version=self.command(version_args).stdout.strip()
        if not version:raise Blocked('Ferramenta sem versão identificável: '+name)
        path=self.store/'capabilities'/f'{name}.json'
        key=digest({'version':version,'help':help_args,'required':list(required)})
        if path.exists():
            previous=json.loads(path.read_text())
            if previous.get('key')==key:return previous
        help_result=self.command(help_args,ok=help_ok)
        text=help_result.stdout+help_result.stderr
        if any(token not in text for token in required):raise Blocked('Capacidade necessária ausente em '+name)
        result={'key':key,'version':version,'required':list(required),'checked':time.time()}
        atomic_json(path,self.redactor.public(result));self.log('CAPACIDADE | '+name+' confirmado')
        return result

def install_files(ctx,files):
    """files={relative:{text,old}}. Primeiro valida tudo; depois altera com backup."""
    changes=[]
    for rel,item in files.items():
        relative=Path(rel)
        if relative.is_absolute() or '..' in relative.parts:raise Blocked('Caminho fora do projeto')
        path=ctx.root/relative
        if path.is_symlink() or any(p.is_symlink() for p in path.parents):raise Blocked('Caminho simbólico não permitido: '+rel)
        current=path.read_bytes() if path.exists() else None;desired=item['text'].encode()
        if current==desired:continue
        if (digest(current) if current is not None else None)!=item.get('old'):raise Blocked('Arquivo divergiu: '+rel)
        changes.append((rel,path,current,desired))
    backup=ctx.run_dir/'backup';applied=[]
    for rel,path,current,desired in changes:
        if current is not None:
            target=backup/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(current)
    try:
        for rel,path,current,desired in changes:
            applied.append((path,current));path.parent.mkdir(parents=True,exist_ok=True)
            fd,name=tempfile.mkstemp(prefix=path.name+'.',dir=path.parent)
            try:
                with os.fdopen(fd,'wb') as stream:
                    os.fchmod(stream.fileno(),(path.stat().st_mode & 0o777) if current is not None else 0o600)
                    stream.write(desired);stream.flush();os.fsync(stream.fileno())
                os.replace(name,path)
            finally:Path(name).unlink(missing_ok=True)
    except Exception:
        for path,current in reversed(applied):
            if current is None:path.unlink(missing_ok=True)
            else:path.write_bytes(current)
        raise
    return {'changed':len(changes),'backup':str(backup) if backup.exists() else None}

def matches(root,files):return all((Path(root)/rel).is_file() and not (Path(root)/rel).is_symlink() and (Path(root)/rel).read_bytes()==item['text'].encode() for rel,item in files.items())

def scan_source(path,data,redactor):
    if any(part.startswith('.env') or part in ('.vercel','node_modules','.next') for part in Path(path).parts):raise Blocked('Arquivo privado não pode entrar no fechamento: '+path)
    if any(value.encode() in data for value in redactor.values if len(value)>=12):raise Blocked('Segredo conhecido em '+path)
    patterns=[rb're_[A-Za-z0-9_-]{24,}',rb'postgres(?:ql)?://[^\s\x22\x27]+:[^\s\x22\x27]+@',rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----']
    if any(re.search(pattern,data) for pattern in patterns):raise Blocked('Possível credencial em '+path)


def close_local(ctx,paths,message,tag_prefix,backup_dir):
    """Commit selecionado em índice temporário; tag e bundle reconciliáveis."""
    backup_dir=Path(backup_dir).resolve()
    if backup_dir==ctx.root or ctx.root in backup_dir.parents:raise Blocked('Backup deve ficar fora do repositório')
    paths=sorted(set(paths))
    for name in paths:
        if Path(name).is_absolute() or '..' in Path(name).parts:raise Blocked('Escopo Git inválido')
    def git(args,**kw):return ctx.command(['git',*args],**kw)
    def rev(ref):return git(['rev-parse',ref]).stdout.strip()
    git(['var','GIT_AUTHOR_IDENT']);git(['var','GIT_COMMITTER_IDENT'])
    if git(['ls-files','-u']).stdout:raise Blocked('Conflito Git pendente')
    intent_path=ctx.store/'state'/f'{ctx.module}-git-intent.json'
    intent=json.loads(intent_path.read_text()) if intent_path.exists() else None
    def sync_index():git(['reset','-q','HEAD','--',*paths],effect='git_local')
    def reconcile_commit(entry):
        current=json.loads(intent_path.read_text()) if intent_path.exists() else None
        if not current:return None
        head=rev('HEAD')
        if rev('HEAD^{tree}')==current['tree'] and (head==current['parent'] or rev('HEAD^')==current['parent']):
            sync_index();return {'commit':head,'tree':current['tree']}
        return None
    entry=ctx.state['steps'].get('commit_local',{})
    if entry.get('status') in ('running','uncertain'):
        adopted=reconcile_commit(entry)
        if adopted is not None:
            entry.update(status='passed',result=adopted,reconciled=True);ctx.save()
        elif intent and rev('HEAD')==intent['parent']:
            entry.update(status='failed');ctx.save()  # processo anterior terminou; nenhum commit criado
        else:raise Blocked('HEAD mudou durante commit incerto; não repetir')
    # Uma vez registrado, não cria outro commit para a mesma execução do módulo.
    entry=ctx.state['steps'].get('commit_local',{})
    if entry.get('status')=='passed':
        commit=entry['result']['commit'];git(['merge-base','--is-ancestor',commit,'HEAD'])
        for rel in paths:
            path=ctx.root/rel
            if path.is_symlink() or not path.is_file():raise Blocked('Arquivo fechado ausente/simbólico: '+rel)
            if git(['hash-object','--no-filters','--',rel]).stdout.strip()!=rev(commit+':'+rel):raise Blocked('Arquivo mudou depois do fechamento: '+rel)
        result=entry['result']
    else:
        staged=[x for x in git(['diff','--cached','--name-only','-z']).stdout.split('\0') if x]
        if any(x in paths for x in staged):raise Blocked('Há alterações do módulo já preparadas manualmente; índice preservado')
        with tempfile.TemporaryDirectory(prefix='str-wizard-index-') as tmp:
            env={'GIT_INDEX_FILE':str(Path(tmp)/'index')}
            git(['read-tree','HEAD'],extra_env=env,effect='git_local')
            for rel in paths:
                path=ctx.root/rel
                if path.is_symlink() or not path.is_file():raise Blocked('Arquivo do fechamento ausente/simbólico: '+rel)
                scan_source(rel,path.read_bytes(),ctx.redactor)
            git(['add','--',*paths],extra_env=env,effect='git_local')
            actual=[x for x in git(['diff','--cached','--name-only','-z'],extra_env=env).stdout.split('\0') if x]
            if any(x not in paths for x in actual):raise Blocked('Índice temporário contém arquivo fora do escopo')
            git(['diff','--cached','--check'],extra_env=env)
            tree=git(['write-tree'],extra_env=env,effect='git_local').stdout.strip()
            parent=rev('HEAD');atomic_json(intent_path,{'parent':parent,'tree':tree,'paths':paths})
            def commit_action():
                if tree!=rev('HEAD^{tree}'):
                    git(['commit','-m',message],extra_env=env,effect='git_local',timeout=180)
                head=rev('HEAD')
                if rev('HEAD^{tree}')!=tree:raise Blocked('Árvore do commit divergiu do pacote selecionado')
                sync_index();return {'commit':head,'tree':tree}
            result=ctx.step('commit_local',digest({'tree':tree,'parent':parent}),commit_action,effect='git_local',reconcile=reconcile_commit)
    commit=result['commit'];tag=tag_prefix+'/'+commit[:12]
    def tag_action():
        ref='refs/tags/'+tag
        exists=git(['show-ref','--verify','--quiet',ref],ok=(0,1)).returncode==0
        if exists:
            if rev(ref+'^{commit}')!=commit:raise Blocked('Tag existente aponta para outro commit; não mover')
        else:git(['tag','-a',tag,commit,'-m',message],effect='git_local')
        return {'tag':tag,'commit':commit}
    def tag_reconcile(entry):
        r=git(['rev-parse','--verify','refs/tags/'+tag+'^{commit}'],ok=(0,128))
        if r.returncode==0 and r.stdout.strip()==commit:return {'tag':tag,'commit':commit}
        if r.returncode!=0:return RETRY
        raise Blocked('Tag existente divergente; não mover')
    ctx.step('tag_local',digest({'tag':tag,'commit':commit}),tag_action,effect='git_local',reconcile=tag_reconcile)
    backup_dir.mkdir(parents=True,exist_ok=True,mode=0o700)
    bundle=backup_dir/(ctx.module+'-'+commit[:12]+'.bundle')
    def bundle_verify():
        if not bundle.is_file():return None
        git(['bundle','verify',str(bundle)])
        heads=git(['bundle','list-heads',str(bundle),'refs/tags/'+tag]).stdout
        if not any(line.split()[0]==rev('refs/tags/'+tag) for line in heads.splitlines() if line.split()):raise Blocked('Bundle não contém a tag esperada')
        return {'path':str(bundle),'sha256':hash_file(bundle),'bytes':bundle.stat().st_size,'commit':commit}
    def bundle_action():
        present=bundle_verify()
        if present:return present
        partial=bundle.with_suffix('.partial.bundle');partial.unlink(missing_ok=True)
        git(['bundle','create',str(partial),'refs/tags/'+tag],effect='git_local',timeout=180)
        git(['bundle','verify',str(partial)]);os.replace(partial,bundle)
        return bundle_verify()
    backup=ctx.step('backup_git',digest({'tag':tag,'commit':commit}),bundle_action,effect='local',reconcile=lambda _:bundle_verify() or RETRY)
    # Mesmo após SKIP, confere existência/integridade; não recria silenciosamente.
    verified=bundle_verify()
    if verified is None or verified['sha256']!=backup['sha256']:raise Blocked('Backup aprovado ausente/alterado; não repetir commit ou deploy')
    return {**result,'tag':tag,'bundle':backup}
