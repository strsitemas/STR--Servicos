"""WC33: nova apresentação visual, sem alterações nas regras de negócio."""
from pathlib import Path
import json,sys
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,install_files,matches,close_local
from .wc33_hml import VisualHML
BRANCH='feat/str-025-modelagem-neon';BASE='dc659399057f53b16bdad446dc1ea1228d53f578'

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs);package=Path(__file__).parent;ctx=Context(root,logs/'core','wc33-visual')
    try:
        with Lock(logs/'core/locks/wc33-visual.lock'),Lock(logs/'core/locks/wc32-integracao.lock'),Lock(logs/'core/locks/wc31-local.lock'),Lock(logs/'core/locks/wc30-hml.lock'),Lock(logs/'core/locks/wc29-core-v1.lock'):
            def git(args):return ctx.command(['git',*args])
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da autorizada')
            previous=json.loads((logs/'core/state/wc32-integracao.json').read_text())
            if previous.get('complete') is not True or previous.get('closure',{}).get('commit')!=BASE:raise Blocked('WC32 integrado ainda não concluído no checkpoint esperado')
            git(['merge-base','--is-ancestor',BASE,'HEAD'])
            registry=json.loads((package/'package-manifest.json').read_text());files=json.loads((package/'wc33-files.json').read_text());asset=json.loads((package/'wc33-assets.json').read_text())
            for rel,sha in registry['files'].items():
                if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Ferramenta alterada: '+rel)
            baseline=git(['ls-tree','-r','--name-only',BASE,'--','src','db','public']).stdout.splitlines()
            for rel in baseline:
                if rel in files:continue
                p=root/rel
                if p.is_symlink() or not p.is_file() or git(['hash-object','--no-filters','--',rel]).stdout.strip()!=git(['rev-parse','--verify',BASE+':'+rel]).stdout.strip():raise Blocked('Fonte fora da integração alterada: '+rel)
            inventory={p.relative_to(root).as_posix() for name in ['src','db','public'] if (root/name).exists() for p in (root/name).rglob('*') if p.is_file()}
            if inventory-set(baseline)-set(files)-{asset['path']}:raise Blocked('Fonte nova fora da integração; preservada')
            core_fp=digest({'python':sys.version,'core':hash_file(package/'core.py'),'tests':hash_file(package/'tests/test_core.py')})
            old=previous.get('steps',{}).get('testes_nucleo',{})
            if old.get('status')=='passed' and old.get('fingerprint')==core_fp and ctx.state['steps'].get('testes_nucleo',{}).get('status')!='passed':
                ctx.state['steps']['testes_nucleo']={'status':'passed','effect':'verify','fingerprint':core_fp,'result':{'source':'wc32-integracao','same_inputs':True}};ctx.save()
            ctx.step('testes_nucleo',core_fp,lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_core.py','-v'],effect='verify') and {'passed':True},reconcile=lambda _:RETRY)
            if ctx.state['steps'].get('instalacao',{}).get('status')=='passed' and not matches(root,files):
                ctx.state['steps']['instalacao']['status']='uncertain';ctx.save()
            ctx.step('instalacao',digest(files),lambda:install_files(ctx,files),effect='local',reconcile=lambda _:({'reconciled':True} if matches(root,files) else RETRY))
            if not matches(root,files):raise Blocked('Integração divergiu do pacote')
            import base64,os,tempfile
            image=root/asset['path'];raw=base64.b64decode(asset['base64'],validate=True)
            if digest(raw)!=asset['sha256'] or asset['path']!='public/str-visual/lar-str-v1.png':raise Blocked('Imagem do pacote inválida')
            def image_state():
                if image.is_symlink() or any(p.is_symlink() for p in image.parents):raise Blocked('Imagem simbólica não permitida')
                if image.is_file():
                    if hash_file(image)!=asset['sha256']:raise Blocked('Imagem existente divergiu; preservada')
                    return {'sha256':asset['sha256']}
                return RETRY
            def image_install():
                if image_state() is not RETRY:return {'already':True}
                image.parent.mkdir(parents=True,exist_ok=True);fd,name=tempfile.mkstemp(prefix='lar-str-',dir=image.parent)
                try:
                    with os.fdopen(fd,'wb') as out:out.write(raw);out.flush();os.fsync(out.fileno())
                    os.replace(name,image)
                finally:Path(name).unlink(missing_ok=True)
                return {'sha256':asset['sha256']}
            ctx.step('imagem_visual',asset['sha256'],image_install,effect='local',reconcile=lambda _:image_state())
            if image_state() is RETRY:raise Blocked('Imagem ainda não instalada')
            nxt=['node','node_modules/next/dist/bin/next'];tsc=['node','node_modules/typescript/bin/tsc'];pw=['node','node_modules/@playwright/test/cli.js']
            runtime={
              'node':ctx.probe('node',['node','--version'],['node','--help'],['--version']),
              'next':ctx.probe('next',nxt+['--version'],nxt+['build','--help'],['build']),
              'tsc':ctx.probe('tsc',tsc+['--version'],tsc+['--help'],['--noEmit']),
              'playwright':ctx.probe('playwright',pw+['--version'],pw+['test','--help'],['--config','--reporter']),
              'git-bundle':ctx.probe('git-bundle',['git','--version'],['git','bundle','-h'],['verify','create'],help_ok=(0,129))}
            configs={p:hash_file(root/p) for p in ['package.json','package-lock.json','tsconfig.json','playwright.config.ts','playwright.wc33.config.ts']}
            for p in ['next.config.ts','next.config.js','next.config.mjs']:
                if (root/p).is_file():configs[p]=hash_file(root/p)
            source={p.relative_to(root).as_posix():hash_file(p) for name in ['src','public'] if (root/name).exists() for p in (root/name).rglob('*') if p.is_file()}
            tests={p:hash_file(root/p) for p in files if p.startswith('tests/')}
            common={'configs':configs,'runtime':{k:{a:b for a,b in v.items() if a in ['key','version']} for k,v in runtime.items() if k!='git-bundle'}}
            checks=[
              ('tipos_next',nxt+['typegen'],{'paths':sorted(source)}),
              ('typescript',tsc+['--noEmit'],{'src':source,'tests':tests}),
              ('visual_responsivo',pw+['test','--config=playwright.wc33.config.ts','--reporter=list'],{'src':source,'tests':tests}),
              ('build',nxt+['build'],{'src':source})]
            for name,args,inputs in checks:ctx.step(name,digest({'common':common,'inputs':inputs}),lambda args=args:ctx.command(args,effect='verify',timeout=300) and {'passed':True},reconcile=lambda _:RETRY)
            def unchanged():
                for rel,sha in {**source,**configs,**tests}.items():
                    if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Arquivo mudou durante a execução: '+rel)
                if not matches(root,files):raise Blocked('Payload foi alterado durante a execução')
            unchanged();fingerprint=digest({'source':source,'configs':configs})
            bridge=VisualHML(ctx,logs,fingerprint);bridge.preflight();bridge.deploy();bridge.verify();bridge.alias();unchanged()
            doc='docs/wizard-commander/STATUS-3.3-VISUAL.md';p=root/doc;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text('# WC33 — identidade visual da Agência STR\n\nPágina inicial e catálogo redesenhados com verde profundo, coral, fotografia ilustrativa criada por IA, hierarquia tipográfica, ícones, navegação responsiva e movimento reduzido. A modelo da imagem é fictícia, sem associação a um perfil real. Nenhuma avaliação, preço, número de clientes ou disponibilidade fabricada. Categorias da home são inspiração; o catálogo continua sendo a fonte de serviços ativos.\n\nRegras de negócio, APIs, autenticação, e-mails, migrações e vínculos preservados. Testes visuais específicos em desktop e telas de 390/320px; TypeScript/build; HTML e integridade da imagem no novo Preview. Sem testes de negócio repetidos, SQL, fixtures, e-mail, push ou alteração de produção.\n\nURL: '+bridge.info['base']+'\nDeployment: '+bridge.info['new_url']+'\n\nContratação, aceite, agenda e pagamentos continuam pendentes conforme WC32.\n')
            scope=sorted(set(registry['files'])|set(files)|{asset['path'],'tools/str_wizard/package-manifest.json',doc})
            result=close_local(ctx,scope,'feat(visual): renova apresentacao da Agencia STR preservando integracao','str/wc33-visual',logs/'backups')
            ctx.state.update(complete=True,closure=result);ctx.save()
            ctx.log('CONCLUIDO HML | visual renovado; imagem, navegação e responsividade verificados')
            ctx.log('ABRIR SITE | '+bridge.info['base']+'/');ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
            ctx.log('REAPROVEITADO | integração WC32 e regras de negócio intactas; nenhum teste funcional anterior repetido')
            ctx.log('LIMITE FUNCIONAL | seleção sem reserva, solicitação, aceite ou cobrança; produção intacta')
            return 0
    except Exception as error:
        ctx.log('BLOQUEADO | '+type(error).__name__+': '+str(error))
        for diagnostic in sorted(ctx.run_dir.glob('diagnostico-*.txt')):
            lines=diagnostic.read_text(errors='replace').splitlines()
            for index,line in enumerate(lines):
                if 'Error:' in line or 'TimeoutError:' in line:
                    for detail in lines[index:index+10]:ctx.log('DETALHE | '+detail[:500])
                    break
        return 2
    finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)
