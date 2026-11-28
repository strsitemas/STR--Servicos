"""Adapter de execução WC-2.9. Código funcional permanece no payload original."""
from pathlib import Path
import hashlib,json,os,sys
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,install_files,matches,close_local
BASE='3e94f33d90c438e91414d770ec8ba2874eb4b90c'
BRANCH='feat/str-025-modelagem-neon'
LEGACY_CHECKS={'api':'api_perfil','typegen':'tipos_next','typescript':'typescript','interface':'interface_perfil','build':'build'}

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs)
    package=Path(__file__).parent
    files=json.loads((package/'wc29-files.json').read_text())
    ctx=Context(root,logs/'core','wc29-core-v1')
    try:
        # Mesmo lock usado pelo instalador legado: execução concorrente bloqueada.
        with Lock(logs/'v2.9.lock'),Lock(logs/'core/locks/wc29-core-v1.lock'):
            def git(args,**kw):return ctx.command(['git',*args],**kw)
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da homologada')
            git(['merge-base','--is-ancestor',BASE,'HEAD'])
            prior=json.loads((logs/'v2.8-git-checkpoint.json').read_text())
            if prior.get('commit')!=BASE:raise Blocked('Checkpoint WC-2.8 divergente')
            registry=json.loads((package/'package-manifest.json').read_text())
            for rel,expected in registry['files'].items():
                if not (root/rel).is_file() or hash_file(root/rel)!=expected:raise Blocked('Pacote do núcleo alterado: '+rel)
            scope=sorted(set(registry['files'])|{'tools/str_wizard/package-manifest.json'}|set(files))
            core_hash=digest({'python':sys.version,'core':hash_file(package/'core.py'),'tests':hash_file(package/'tests/test_core.py')})
            ctx.step('testes_nucleo',core_hash,lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_core.py','-v'],effect='verify') and {'passed':True})
            baseline=json.loads((logs/'v2.4-preview-checkpoint.json').read_text())
            manifest=json.loads((Path(baseline['pacote']).parent/'manifesto.json').read_text())
            for rel,expected in manifest.items():
                if rel.startswith('src/') and rel not in files:
                    if not (root/rel).is_file() or hash_file(root/rel)!=expected:raise Blocked('Código fora do módulo divergiu: '+rel)
            source={p.relative_to(root).as_posix() for p in (root/'src').rglob('*') if p.is_file()}
            if source-set(manifest)-set(files):raise Blocked('Arquivo src fora do manifesto e do módulo')
            for name in ['.env.homologacao','.env.local','.vercel/project.json']:
                if (root/name).exists():git(['check-ignore','--no-index','-q',name])
            if not (root/'node_modules/typescript').is_dir() or not (root/'node_modules/@playwright/test').is_dir():raise Blocked('Dependências locais necessárias ausentes')
            node=ctx.probe('node',['node','--version'],['node','--help'],['--version'])
            nxt=['node','node_modules/next/dist/bin/next']
            tsc=['node','node_modules/typescript/bin/tsc']
            pw=['node','node_modules/@playwright/test/cli.js']
            capabilities={
                'node':node,
                'next-typegen':ctx.probe('next-typegen',nxt+['--version'],nxt+['typegen','--help'],['typegen']),
                'next-build':ctx.probe('next-build',nxt+['--version'],nxt+['build','--help'],['build']),
                'tsc':ctx.probe('tsc',tsc+['--version'],tsc+['--help'],['--noEmit']),
                'playwright':ctx.probe('playwright',pw+['--version'],pw+['test','--help'],['--config','--reporter']),
                'git-bundle':ctx.probe('git-bundle',['git','--version'],['git','bundle','-h'],['verify','create'],help_ok=(0,129))}
            # Estado de capacidades só contém versão/flags/hashes; nada de env privado.
            runtime={name:{k:v for k,v in item.items() if k in ('key','version')} for name,item in capabilities.items()}
            inputs={p:hash_file(root/p) for p in ['package.json','package-lock.json','tsconfig.json','playwright.config.ts']}
            for p in ('next.config.ts','next.config.js','next.config.mjs'):
                if (root/p).is_file():inputs[p]=hash_file(root/p)
            def fh(rel):return digest(files[rel]['text'].encode()) if rel in files else hash_file(root/rel)
            app_runtime={name:item for name,item in runtime.items() if name!='git-bundle'}
            source_hashes={rel:fh(rel) for rel in sorted(set(manifest)|set(files)) if rel.startswith('src/')}
            common={'inputs':inputs,'runtime':app_runtime}
            fingerprints={
                'api_perfil':digest({'files':{p:fh(p) for p in ['src/app/api/wizard/perfil/route.ts','src/lib/wizard/perfil.ts','tests/wizard/wc29-perfil.test.mjs']},'common':common}),
                'tipos_next':digest({'paths':sorted(source_hashes),'next':app_runtime['next-typegen'],'node':app_runtime['node']}),
                'typescript':digest({'src':source_hashes,'tests':{p:fh(p) for p in files if p.startswith('tests/') or p.startswith('playwright.')},'common':common}),
                'interface_perfil':digest({'files':{p:fh(p) for p in ['src/app/wizard/conta/page.tsx','src/components/wizard/perfil-conta.tsx','tests/e2e/wc29-perfil.spec.ts','playwright.wc29.config.ts','playwright.config.ts','src/app/globals.css']},'common':common}),
                'build':digest({'src':source_hashes,'common':common})}

            def reconcile_install(entry):
                if matches(root,files):return {'changed':0,'reconciled':True}
                # install_files pré-valida cada arquivo antigo/novo e completa só o que falta.
                for rel,item in files.items():
                    p=root/rel
                    data=p.read_bytes() if p.exists() else None
                    if data!=item['text'].encode() and (digest(data) if data is not None else None)!=item.get('old'):
                        raise Blocked('Arquivo fora dos estados previstos na retomada: '+rel)
                return RETRY
            if ctx.state['steps'].get('instalacao',{}).get('status')=='passed' and not matches(root,files):
                # Recuperar os mesmos bytes é permitido; qualquer divergência é bloqueada pelo FileSet.
                ctx.state['steps']['instalacao']['status']='uncertain';ctx.save()
            ctx.step('instalacao',digest(files),lambda:install_files(ctx,files),effect='local',reconcile=reconcile_install)
            if not matches(root,files):raise Blocked('Conteúdo funcional não corresponde ao payload WC-2.9')
            legacy_path=logs/'v2.9-local-checkpoint.json'
            legacy_fp=hashlib.sha256(json.dumps(files,sort_keys=True).encode()+(root/'package-lock.json').read_bytes()+(root/'tsconfig.json').read_bytes()+(root/'playwright.config.ts').read_bytes()).hexdigest()
            config_unchanged=all(hash_file(root/p)==manifest[p] for p in inputs if p in manifest and (p=='package.json' or p.startswith('next.config')))
            if legacy_path.exists() and config_unchanged:
                legacy=json.loads(legacy_path.read_text())
                if legacy.get('fingerprint')==legacy_fp:
                    for old,new in LEGACY_CHECKS.items():
                        if legacy.get('checks',{}).get(old)=='aprovado':ctx.adopt(new,fingerprints[new],{'source':str(legacy_path),'sha256':hash_file(legacy_path),'content_and_dependencies':'matched','historical_runtime':'not_recorded'})
            commands=[('api_perfil',['node','--test','tests/wizard/wc29-perfil.test.mjs']),
                ('tipos_next',nxt+['typegen']),('typescript',tsc+['--noEmit']),
                ('interface_perfil',pw+['test','--config=playwright.wc29.config.ts','--reporter=list']),('build',nxt+['build'])]
            reused_all=all(ctx.state['steps'].get(name,{}).get('status')=='passed' and ctx.state['steps'][name].get('fingerprint')==fingerprints[name] for name,_ in commands)
            for name,args in commands:ctx.step(name,fingerprints[name],lambda args=args:ctx.command(args,effect='verify',timeout=300) and {'passed':True})
            previous=ctx.state.setdefault('module_state',{})
            if previous.get('closed_local') and reused_all:
                git(['merge-base','--is-ancestor',previous['commit'],'HEAD'])
                bundle=previous['bundle']
                if not Path(bundle['path']).is_file() or hash_file(bundle['path'])!=bundle['sha256']:raise Blocked('Bundle WC-2.9 anterior ausente/alterado')
                ctx.log('SKIP | WC-2.9 local já fechado; núcleo atualizado é tratado pelo módulo seguinte')
                return 0
            previous.update(local='aprovado',migration='WC-005_preparada_nao_aplicada',runtime=runtime,legacy_fp=legacy_fp);ctx.save()
            result=close_local(ctx,scope,'feat(wizard): adiciona nucleo compartilhado e vinculo local validado',
                'str/wc29-local',logs/'backups')
            ctx.state['module_state'].update(closed_local=True,commit=result['commit'],tag=result['tag'],bundle=result['bundle']);ctx.save()
            ctx.log('CONCLUIDO LOCAL | núcleo e WC-2.9 validados; commit '+result['commit'])
            ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
            ctx.log('PENDENTE | aplicar WC-005 e homologar vínculo no Neon/Preview HML')
            ctx.log('ESCOPO | execução local; sem push, deploy, e-mail ou acesso à produção')
            return 0
    except Exception as error:
        ctx.log('BLOQUEADO | '+type(error).__name__+': '+str(error));return 2
    finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)
