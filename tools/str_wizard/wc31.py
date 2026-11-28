"""WC-3.1 local: lista e escolha por perfil, sem efeitos remotos."""
from pathlib import Path
import json,sys
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,install_files,matches,close_local
BRANCH='feat/str-025-modelagem-neon'
BASE='d7ef273b940b9f3fabb5172f452d8561d3723cd7'

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs);package=Path(__file__).parent
    ctx=Context(root,logs/'core','wc31-local')
    try:
        with Lock(logs/'core/locks/wc31-local.lock'),Lock(logs/'core/locks/wc30-hml.lock'),Lock(logs/'core/locks/wc29-core-v1.lock'):
            def git(args,**kw):return ctx.command(['git',*args],**kw)
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da autorizada')
            predecessor=json.loads((logs/'core/state/wc30-hml.json').read_text())
            closure=predecessor.get('closure',{})
            if predecessor.get('complete') is not True or closure.get('commit')!=BASE:raise Blocked('WC-3.0 HML ainda não concluído no checkpoint esperado')
            git(['merge-base','--is-ancestor',BASE,'HEAD'])
            registry=json.loads((package/'package-manifest.json').read_text())
            for rel,sha in registry['files'].items():
                if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Ferramenta divergiu do pacote: '+rel)
            files=json.loads((package/'wc31-files.json').read_text())
            # Fonte fora deste módulo precisa continuar exatamente como homologada.
            baseline=git(['ls-tree','-r','--name-only',BASE,'--','src','db']).stdout.splitlines()
            for rel in baseline:
                if rel in files:continue
                p=root/rel
                if p.is_symlink() or not p.is_file():raise Blocked('Fonte aprovada ausente/simbólica: '+rel)
                # Git devolve somente IDs ASCII; imagens/fontes não passam pelo decodificador UTF-8.
                expected=git(['rev-parse','--verify',BASE+':'+rel]).stdout.strip()
                actual=git(['hash-object','--no-filters','--',rel]).stdout.strip()
                if actual!=expected:raise Blocked('Fonte fora deste módulo alterada: '+rel)
            current={p.relative_to(root).as_posix() for directory in ['src','db'] for p in (root/directory).rglob('*') if p.is_file()}
            if current-set(baseline)-set(files):raise Blocked('Fonte nova fora deste módulo; conteúdo preservado')
            core_fp=digest({'python':sys.version,'core':hash_file(package/'core.py'),'tests':hash_file(package/'tests/test_core.py')})
            previous=predecessor.get('steps',{}).get('testes_nucleo_hml',{})
            if previous.get('status')=='passed' and previous.get('fingerprint')==core_fp:
                if ctx.state['steps'].get('testes_nucleo',{}).get('status')!='passed':
                    ctx.state['steps']['testes_nucleo']={'status':'passed','effect':'verify','fingerprint':core_fp,'result':{'source':'wc30-hml','same_inputs':True}};ctx.save()
            ctx.step('testes_nucleo',core_fp,lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_core.py','-v'],effect='verify') and {'passed':True},reconcile=lambda _:RETRY)
            anterior=json.loads((package/'wc31-previous-files.json').read_text())
            teste_ui='tests/e2e/wc31-profissionais.spec.ts'
            if set(anterior)!=set(files) or any(anterior[p]!=files[p] for p in files if p!=teste_ui):
                raise Blocked('Reparo deve alterar somente a simulação UI conhecida')
            install_set=json.loads(json.dumps(files))
            for rel,item in files.items():
                if anterior[rel]['text']!=item['text'] and (root/rel).is_file() and hash_file(root/rel)==digest(anterior[rel]['text'].encode()):
                    install_set[rel]['old']=digest(anterior[rel]['text'].encode())
            entry=ctx.state['steps'].get('instalacao',{})
            if entry.get('status')=='passed' and entry.get('fingerprint')==digest(anterior) and digest(files)!=digest(anterior):
                if not all((root/rel).is_file() and hash_file(root/rel) in {digest(anterior[rel]['text'].encode()),digest(files[rel]['text'].encode())} for rel in files):
                    raise Blocked('Instalação anterior divergiu; reparo não aplicado')
                ctx.state.setdefault('repairs',{})['ui_mock_installation']=dict(entry)
                entry['status']='failed';entry['reason']='upgrade_known_ui_mock';ctx.save()
                ctx.log('REPARO | simulação de acesso negado independente da quantidade de consultas iniciais')
            def reconcile_install(_):
                if matches(root,files):return {'reconciled':True}
                return RETRY # install_files ainda exige cada hash anterior/novo conhecido.
            if ctx.state['steps'].get('instalacao',{}).get('status')=='passed' and not matches(root,files):
                ctx.state['steps']['instalacao']['status']='uncertain';ctx.save()
            ctx.step('instalacao',digest(files),lambda:install_files(ctx,install_set),effect='local',reconcile=reconcile_install)
            if not matches(root,files):raise Blocked('Instalação não corresponde ao módulo')
            nxt=['node','node_modules/next/dist/bin/next'];tsc=['node','node_modules/typescript/bin/tsc'];pw=['node','node_modules/@playwright/test/cli.js']
            runtime={
                'node':ctx.probe('node',['node','--version'],['node','--help'],['--version']),
                'next-typegen':ctx.probe('next-typegen',nxt+['--version'],nxt+['typegen','--help'],['typegen']),
                'next-build':ctx.probe('next-build',nxt+['--version'],nxt+['build','--help'],['build']),
                'tsc':ctx.probe('tsc',tsc+['--version'],tsc+['--help'],['--noEmit']),
                'playwright':ctx.probe('playwright',pw+['--version'],pw+['test','--help'],['--config','--reporter']),
                'git-bundle':ctx.probe('git-bundle',['git','--version'],['git','bundle','-h'],['verify','create'],help_ok=(0,129))}
            configs={p:hash_file(root/p) for p in ['package.json','package-lock.json','tsconfig.json','playwright.config.ts','playwright.wc31.config.ts']}
            for name in ['next.config.ts','next.config.js','next.config.mjs']:
                if (root/name).is_file():configs[name]=hash_file(root/name)
            source={p.relative_to(root).as_posix():hash_file(p) for p in (root/'src').rglob('*') if p.is_file()}
            testfiles={p:hash_file(root/p) for p in files if p.startswith('tests/')}
            common={'configs':configs,'runtime':{k:{a:b for a,b in v.items() if a in ('key','version')} for k,v in runtime.items() if k!='git-bundle'}}
            checks=[
                ('api_selecao',['node','--test','tests/wizard/wc31-profissionais.test.mjs'],{'src':{p:v for p,v in source.items() if p.startswith('src/lib/wizard/') or p=='src/app/api/wizard/profissionais/route.ts'},'tests':testfiles}),
                ('contrato_catalogo',['node','--test','--test-name-pattern=credencial','tests/wizard/wizard-002.test.mjs'],{'src':source,'tests':testfiles}),
                ('tipos_next',nxt+['typegen'],{'paths':sorted(source)}),
                ('typescript',tsc+['--noEmit'],{'src':source,'tests':testfiles}),
                ('interface_selecao',pw+['test','--config=playwright.wc31.config.ts','--reporter=list'],{'src':source,'tests':testfiles}),
                ('build',nxt+['build'],{'src':source})]
            for name,args,inputs in checks:
                fp=digest({'common':common,'inputs':inputs})
                # Só API/contrato: o único insumo alterado é um teste UI que esses comandos não executam.
                if name in ('api_selecao','contrato_catalogo'):
                    oldtests={**testfiles,teste_ui:digest(anterior[teste_ui]['text'].encode())}
                    oldfp=digest({'common':common,'inputs':{**inputs,'tests':oldtests}})
                    approved=ctx.state['steps'].get(name,{})
                    if approved.get('status')=='passed' and approved.get('fingerprint')==oldfp and fp!=oldfp:
                        ctx.state.setdefault('repairs',{})[name]={'previous_fingerprint':oldfp,'reason':'only_unexecuted_ui_mock_changed'}
                        approved['fingerprint']=fp;ctx.save()
                        ctx.log('REAPROVEITADO | '+name+'; fontes, dependências e teste específico intactos')
                ctx.step(name,fp,lambda args=args:ctx.command(args,effect='verify',timeout=300) and {'passed':True},reconcile=lambda _:RETRY)
            for rel,sha in {**source,**configs,**testfiles}.items():
                if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Arquivo alterado durante verificações: '+rel)
            if not matches(root,files):raise Blocked('Payload alterado durante verificações')
            scope=sorted(set(registry['files'])|{'tools/str_wizard/package-manifest.json'}|set(files))
            result=close_local(ctx,scope,'feat(wizard): lista e revalida escolha por perfil profissional (WC-3.1 local)','str/wc31-local',logs/'backups')
            ctx.state['closure']=result;ctx.state['complete']=True;ctx.save()
            ctx.log('CONCLUIDO LOCAL | listagem e seleção por perfil; testes específicos, tipos e build aprovados')
            ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
            ctx.log('REAPROVEITADO | autenticação, e-mails, antiabuso e migração WC-005; não repetidos')
            ctx.log('PENDENTE | publicar e homologar esta seleção no Preview HML; nenhum status remoto aprovado por teste local')
            ctx.log('ESCOPO | sem push, deploy, migração, e-mail ou acesso à produção')
            return 0
    except Exception as error:
        ctx.log('BLOQUEADO | '+type(error).__name__+': '+str(error));return 2
    finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)
