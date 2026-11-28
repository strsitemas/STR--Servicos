"""Catálogo com evidências: apenas inserts ausentes no HML existente; sem deploy."""
from pathlib import Path
import json,re,sys,unicodedata,uuid
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,atomic_json,close_local
from .wc32_hml import HMLIntegracao
BRANCH='feat/str-025-modelagem-neon'
BASE='57850782adf62dc12967cd127131fe80a9bf4bf2'
CATALOG_SQL='SELECT id::text,nome,descricao,ativo FROM str_servicos.servicos ORDER BY id'

def chave(value):
    folded=''.join(c for c in unicodedata.normalize('NFKD',value.casefold()) if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+',' ',folded).strip()

def preparar_plano(rows,services):
    before=sorted(rows,key=lambda r:r['id']);new=[];mapping=[];used=set();seen={}
    for item in services:
        if not item.get('codigo') or not item.get('descricao') or not 1<=len(item['nome'])<=120:raise Blocked('Dados do catálogo inválidos')
        aliases={chave(s) for s in [item['nome'],*item['aliases']]}
        if '' in aliases:raise Blocked('Alias vazio')
        for alias in aliases:
            if alias in seen and seen[alias]!=item['codigo']:raise Blocked('Alias pertence a duas categorias: '+alias)
            seen[alias]=item['codigo']
        found=[r for r in before if chave(r['nome']) in aliases]
        exact=[r for r in found if chave(r['nome'])==chave(item['nome'])]
        if len(exact)>1 or (not exact and len(found)>1):raise Blocked('Categorias equivalentes ambíguas; nenhuma escrita: '+item['nome'])
        if found:
            selected=exact[0] if exact else found[0]
            identifier=selected['id']
            mapping.append({'codigo':item['codigo'],'id':identifier,'nome':selected['nome'],'ativo':selected['ativo'],'origem':'existente','equivalentes_preservados':[r['id'] for r in found if r['id']!=identifier]})
        else:
            identifier=str(uuid.uuid5(uuid.NAMESPACE_URL,'https://strsoftware.com.br/str-servicos/catalogo/'+item['codigo']))
            if any(r['id']==identifier for r in before):raise Blocked('ID reservado já utilizado fora da categoria')
            row={'id':identifier,'nome':item['nome'],'descricao':item['descricao'],'ativo':True}
            new.append(row);mapping.append({'codigo':item['codigo'],'id':identifier,'nome':item['nome'],'ativo':True,'origem':'novo','equivalentes_preservados':[]})
        if identifier in used:raise Blocked('Duas categorias apontam para o mesmo registro')
        used.add(identifier)
    return {'before':before,'new':sorted(new,key=lambda r:r['id']),'mapping':mapping}

def estado_do_plano(plan,rows):
    actual={r['id']:r for r in rows}
    if all(actual.get(r['id'])==r for r in [*plan['before'],*plan['new']]):return 'APLICADO'
    if sorted(rows,key=lambda r:r['id'])==plan['before']:return 'PRISTINO'
    return 'DIVERGENTE'

def statements_do_plano(plan):
    guard="""SELECT 1 / CASE WHEN (
      SELECT COALESCE(jsonb_agg(to_jsonb(x) ORDER BY x.id),'[]'::jsonb)
      FROM (SELECT id::text,nome,descricao,ativo FROM str_servicos.servicos) x
    )=$1::jsonb THEN 1 ELSE 0 END AS snapshot_ok"""
    steps=[{'sql':"SET LOCAL lock_timeout='5s'"},{'sql':"SET LOCAL statement_timeout='30s'"},
           {'sql':'LOCK TABLE str_servicos.servicos IN SHARE ROW EXCLUSIVE MODE'},
           {'sql':guard,'params':[json.dumps(plan['before'],ensure_ascii=False)]}]
    for row in plan['new']:
        steps.append({'sql':'INSERT INTO str_servicos.servicos(id,nome,descricao,ativo) VALUES($1::uuid,$2,$3,true)','params':[row['id'],row['nome'],row['descricao']]})
    steps.append({'sql':CATALOG_SQL})
    return steps

class CatalogoHML(HMLIntegracao):
    def __init__(self,ctx,logs,source_fingerprint):
        previous=json.loads((Path(logs)/'core/state/wc33-visual.json').read_text())
        if previous.get('complete') is not True or previous.get('closure',{}).get('commit')!=BASE:raise Blocked('WC33 visual ainda não concluído')
        origin=previous['hml']
        ctx.state.setdefault('hml',{'base':origin['base'],'old_id':origin['deployment_id'],'old_url':origin['new_url'],'projectId':origin['projectId']})
        super().__init__(ctx,logs,source_fingerprint)
        self.info.update(new_url=origin['new_url'],deployment_id=origin['deployment_id']);ctx.save()
    def authorizer(self,args):
        return args==['node',str(self.package/'hml_db.cjs')]
    def read_catalog(self):return self.db(CATALOG_SQL)
    def apply_plan(self,plan):
        if not plan['new']:return {'created':0,'preserved':len(plan['mapping'])}
        current=estado_do_plano(plan,self.read_catalog())
        if current=='APLICADO':return {'created':len(plan['new']),'already_applied':True}
        if current!='PRISTINO':raise Blocked('Catálogo mudou antes da transação; nenhuma escrita')
        rows=self.db(statements=statements_do_plano(plan),write=True)
        if estado_do_plano(plan,rows)!='APLICADO':raise Blocked('Resultado do cadastro não confirmado')
        return {'created':len(plan['new']),'preserved':len(plan['mapping'])-len(plan['new'])}
    def reconcile_plan(self,plan):
        state=estado_do_plano(plan,self.read_catalog())
        if state=='APLICADO':return {'created':len(plan['new']),'reconciled':True}
        if state=='PRISTINO':return RETRY
        raise Blocked('Catálogo mudou ou resultado parcial; não repetir escrita')
    def verify_public(self,plan):
        if self.inspect(self.info['base'])!=self.info['deployment_id']:raise Blocked('Alias HML mudou durante o cadastro; não remapear')
        current=self.read_catalog()
        if estado_do_plano(plan,current)!='APLICADO':raise Blocked('Catálogo atual divergiu; não alterar registros para forçar aprovação')
        data=self.http('/api/catalogo',200)
        public={str(r['id']):r for r in data.get('servicos',[])}
        live={r['id']:r for r in current}
        for mapped in plan['mapping']:
            row=live[mapped['id']]
            if row['ativo'] and (row['id'] not in public or public[row['id']].get('nome')!=row['nome'] or public[row['id']].get('descricao')!=row['descricao']):
                raise Blocked('Categoria ativa não confirmada na API pública: '+row['nome'])
            if not row['ativo'] and row['id'] in public:raise Blocked('Categoria inativa foi exposta: '+row['nome'])
        return {'categories':len(plan['mapping']),'active':sum(bool(r['ativo']) for r in plan['mapping']),'created':len(plan['new'])}

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs);package=Path(__file__).parent;ctx=Context(root,logs/'core','wc34-catalogo')
    try:
        with Lock(logs/'core/locks/wc34-catalogo.lock'),Lock(logs/'core/locks/wc33-visual.lock'),Lock(logs/'core/locks/wc32-integracao.lock'),Lock(logs/'core/locks/wc30-hml.lock'):
            def git(args):return ctx.command(['git',*args])
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da autorizada')
            previous=json.loads((logs/'core/state/wc33-visual.json').read_text())
            if previous.get('complete') is not True or previous.get('closure',{}).get('commit')!=BASE:raise Blocked('Checkpoint visual WC33 divergente')
            git(['merge-base','--is-ancestor',BASE,'HEAD'])
            if git(['diff','--name-only',BASE,'--','src','db','public','package.json','package-lock.json']).stdout.strip():raise Blocked('Código local mudou desde o Preview aprovado; preservado')
            registry=json.loads((package/'package-manifest.json').read_text())
            for rel,sha in registry['files'].items():
                if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Ferramenta alterada: '+rel)
            data=json.loads((package/'wc34-catalogo.json').read_text())
            fp=digest({'python':sys.version,'module':hash_file(package/'wc34.py'),'data':hash_file(package/'wc34-catalogo.json'),'tests':hash_file(package/'tests/test_wc34.py'),'core':hash_file(package/'core.py')})
            ctx.step('testes_catalogo',fp,lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_wc34.py','-v'],effect='verify') and {'passed':True},reconcile=lambda _:RETRY)
            bridge=CatalogoHML(ctx,logs,hash_file(package/'wc34-catalogo.json'));bridge.preflight()
            plan=ctx.state.get('catalogo')
            if plan is None:
                plan=preparar_plano(bridge.read_catalog(),data['services'])
                atomic_json(ctx.run_dir/'catalogo-antes.json',plan['before'])
                ctx.state['catalogo']=plan;ctx.state['snapshot_path']=str(ctx.run_dir/'catalogo-antes.json');ctx.save()
                ctx.log('RETRATO ANTERIOR | '+ctx.state['snapshot_path'])
            if preparar_plano(plan['before'],data['services'])!=plan:raise Blocked('Plano não corresponde aos dados versionados')
            state=estado_do_plano(plan,bridge.read_catalog())
            if state=='DIVERGENTE':raise Blocked('Catálogo divergiu do plano salvo; nenhuma escrita repetida')
            for row in plan['mapping']:
                ctx.log(('PRESERVAR' if row['origem']=='existente' else 'CADASTRAR')+' | '+row['nome']+(' | inativo mantido' if not row['ativo'] else ''))
            mutation_fp=digest({'plan':plan,'project':bridge.info['projectId'],'data':data['version']})
            ctx.step('cadastro_catalogo',mutation_fp,lambda:bridge.apply_plan(plan),effect='hml_write',reconcile=lambda _:bridge.reconcile_plan(plan))
            verification=ctx.step('catalogo_publico',mutation_fp,lambda:bridge.verify_public(plan),effect='verify',reconcile=lambda _:RETRY)
            if ctx.state.get('complete'):bridge.verify_public(plan)
            doc='docs/wizard-commander/STATUS-3.4-CATALOGO.md';p=root/doc;p.parent.mkdir(parents=True,exist_ok=True)
            lines=['# WC34 — catálogo pesquisado cadastrado em HML','', 'Pesquisa: 28/11/2026. Prioridades comerciais; não é ranking estatístico dos oito serviços.',
                   '', 'Criados: '+str(len(plan['new']))+'. Categorias conciliadas: '+str(len(plan['mapping']))+'. Ativas: '+str(verification['active'])+'.','']
            lines.extend('- '+r['nome']+' — '+r['origem']+('; inativa preservada' if not r['ativo'] else '') for r in plan['mapping'])
            lines+=['','IDs, descrições, ativações anteriores e vínculos preservados; somente categorias ausentes inseridas. Retrato anterior: '+ctx.state['snapshot_path'],
                    '', 'Catálogo: '+bridge.info['base']+'/servicos',
                    '', 'Sem deploy, alteração de alias, migração, e-mail, preço presumido, profissional fictício, push ou acesso à produção. Integração e visual WC32/WC33 reaproveitados sem repetir E2E.',
                    '', 'Cobertura regional, disponibilidade, solicitação, aceite e pagamentos não são implementados por este cadastro.']
            p.write_text('\n'.join(lines)+'\n')
            scope=sorted(set(registry['files'])|{'tools/str_wizard/package-manifest.json',doc})
            result=close_local(ctx,scope,'feat(catalogo): cadastra categorias domesticas pesquisadas no HML','str/wc34-catalogo',logs/'backups')
            ctx.state.update(complete=True,closure=result);ctx.save()
            ctx.log('CONCLUIDO HML | '+str(len(plan['mapping']))+' categorias conciliadas; '+str(len(plan['new']))+' novas; catálogo público confirmado')
            ctx.log('ABRIR CATALOGO | '+bridge.info['base']+'/servicos');ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
            ctx.log('REAPROVEITADO | visual, integração e homologações anteriores; sem deploy, migração, e-mail ou produção')
            return 0
    except Exception as error:
        ctx.log('BLOQUEADO | '+type(error).__name__+': '+str(error));return 2
    finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)
