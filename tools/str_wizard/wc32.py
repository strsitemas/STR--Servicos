"""WC32: integra as funcionalidades existentes, verifica local/HML e fecha numa execução."""
from pathlib import Path
import json,sys
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,install_files,matches,close_local
from .wc32_hml import HMLIntegracao
BRANCH='feat/str-025-modelagem-neon';BASE='b185c56cb5a1bc1317cc8b754859c47a35489b56'

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs);package=Path(__file__).parent;ctx=Context(root,logs/'core','wc32-integracao')
    try:
        with Lock(logs/'core/locks/wc32-integracao.lock'),Lock(logs/'core/locks/wc31-local.lock'),Lock(logs/'core/locks/wc30-hml.lock'),Lock(logs/'core/locks/wc29-core-v1.lock'):
            def git(args):return ctx.command(['git',*args])
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da autorizada')
            previous=json.loads((logs/'core/state/wc31-local.json').read_text())
            if previous.get('complete') is not True or previous.get('closure',{}).get('commit')!=BASE:raise Blocked('WC31 local ainda não concluído no checkpoint esperado')
            git(['merge-base','--is-ancestor',BASE,'HEAD'])
            registry=json.loads((package/'package-manifest.json').read_text());files=json.loads((package/'wc32-files.json').read_text())
            for rel,sha in registry['files'].items():
                if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Ferramenta alterada: '+rel)
            baseline=git(['ls-tree','-r','--name-only',BASE,'--','src','db','public']).stdout.splitlines()
            for rel in baseline:
                if rel in files:continue
                p=root/rel
                if p.is_symlink() or not p.is_file() or git(['hash-object','--no-filters','--',rel]).stdout.strip()!=git(['rev-parse','--verify',BASE+':'+rel]).stdout.strip():raise Blocked('Fonte fora da integração alterada: '+rel)
            inventory={p.relative_to(root).as_posix() for name in ['src','db','public'] if (root/name).exists() for p in (root/name).rglob('*') if p.is_file()}
            if inventory-set(baseline)-set(files):raise Blocked('Fonte nova fora da integração; preservada')
            core_fp=digest({'python':sys.version,'core':hash_file(package/'core.py'),'tests':hash_file(package/'tests/test_core.py')})
            old=previous.get('steps',{}).get('testes_nucleo',{})
            if old.get('status')=='passed' and old.get('fingerprint')==core_fp and ctx.state['steps'].get('testes_nucleo',{}).get('status')!='passed':
                ctx.state['steps']['testes_nucleo']={'status':'passed','effect':'verify','fingerprint':core_fp,'result':{'source':'wc31-local','same_inputs':True}};ctx.save()
            ctx.step('testes_nucleo',core_fp,lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_core.py','-v'],effect='verify') and {'passed':True},reconcile=lambda _:RETRY)
            prior_files=json.loads((package/'wc32-previous-files.json').read_text())
            ui_test='tests/e2e/wc32-integracao.spec.ts'
            if set(prior_files)!=set(files) or any(prior_files[p]!=files[p] for p in files if p!=ui_test):raise Blocked('Reparo deve alterar somente o teste conhecido')
            install_set=json.loads(json.dumps(files))
            if (root/ui_test).is_file() and hash_file(root/ui_test)==digest(prior_files[ui_test]['text'].encode()):install_set[ui_test]['old']=digest(prior_files[ui_test]['text'].encode())
            entry=ctx.state['steps'].get('instalacao',{})
            if entry.get('status')=='passed' and entry.get('fingerprint')==digest(prior_files) and digest(files)!=digest(prior_files):
                if not all((root/p).is_file() and hash_file(root/p) in {digest(prior_files[p]['text'].encode()),digest(files[p]['text'].encode())} for p in files):raise Blocked('Instalação divergiu do estado conhecido; conteúdo preservado')
                ctx.state.setdefault('repairs',{})['checkbox_test_installation']=dict(entry);entry['status']='failed';entry['reason']='known_checkbox_test_upgrade';ctx.save()
                ctx.log('REPARO | teste aguarda persistência assíncrona antes de conferir checkbox')
            if ctx.state['steps'].get('instalacao',{}).get('status')=='passed' and not matches(root,files):
                ctx.state['steps']['instalacao']['status']='uncertain';ctx.save()
            ctx.step('instalacao',digest(files),lambda:install_files(ctx,install_set),effect='local',reconcile=lambda _:({'reconciled':True} if matches(root,files) else RETRY))
            if not matches(root,files):raise Blocked('Integração divergiu do pacote')
            nxt=['node','node_modules/next/dist/bin/next'];tsc=['node','node_modules/typescript/bin/tsc'];pw=['node','node_modules/@playwright/test/cli.js']
            runtime={
              'node':ctx.probe('node',['node','--version'],['node','--help'],['--version']),
              'next':ctx.probe('next',nxt+['--version'],nxt+['build','--help'],['build']),
              'tsc':ctx.probe('tsc',tsc+['--version'],tsc+['--help'],['--noEmit']),
              'playwright':ctx.probe('playwright',pw+['--version'],pw+['test','--help'],['--config','--reporter']),
              'git-bundle':ctx.probe('git-bundle',['git','--version'],['git','bundle','-h'],['verify','create'],help_ok=(0,129))}
            configs={p:hash_file(root/p) for p in ['package.json','package-lock.json','tsconfig.json','playwright.config.ts','playwright.wc32.config.ts']}
            for p in ['next.config.ts','next.config.js','next.config.mjs']:
                if (root/p).is_file():configs[p]=hash_file(root/p)
            source={p.relative_to(root).as_posix():hash_file(p) for name in ['src','public'] if (root/name).exists() for p in (root/name).rglob('*') if p.is_file()}
            tests={p:hash_file(root/p) for p in files if p.startswith('tests/')}
            common={'configs':configs,'runtime':{k:{a:b for a,b in v.items() if a in ['key','version']} for k,v in runtime.items() if k!='git-bundle'}}
            checks=[('api_integracao',['node','--test','tests/wizard/wc32-integracao.test.mjs'],{'src':source,'test':tests['tests/wizard/wc32-integracao.test.mjs']}),
              ('tipos_next',nxt+['typegen'],{'paths':sorted(source)}),
              ('typescript',tsc+['--noEmit'],{'src':source,'tests':tests}),
              ('percurso_integrado',pw+['test','--config=playwright.wc32.config.ts','--reporter=list'],{'src':source,'tests':tests}),
              ('build',nxt+['build'],{'src':source})]
            for name,args,inputs in checks:
                fp=digest({'common':common,'inputs':inputs});reuse=None
                if name=='percurso_integrado':
                    oldtests={**tests,ui_test:digest(prior_files[ui_test]['text'].encode())}
                    previous_fp=digest({'common':common,'inputs':{**inputs,'tests':oldtests}})
                    approved=ctx.state['steps'].get(name,{})
                    diagnostic=logs/'core/runs/wc32-integracao-1795885053941614651/diagnostico-1.txt'
                    if approved.get('status')=='failed' and approved.get('fingerprint')==previous_fp and diagnostic.is_file():
                        import re
                        evidence=diagnostic.read_text(errors='replace')
                        if re.search(r'\b6 passed\b',evidence) and re.search(r'\b1 failed\b',evidence) and 'WC32 profissional configura seus serviços' in evidence and 'check' in evidence:
                            args=[*args,'--grep','WC32 profissional configura seus serviços sem aprovar a própria candidatura']
                            reuse={'passed_unchanged':6,'diagnostic':str(diagnostic),'sha256':hash_file(diagnostic),'prior_fingerprint':previous_fp}
                            ctx.log('REAPROVEITADO | seis cenários de navegação aprovados; executar somente o cenário corrigido')
                ctx.step(name,fp,lambda args=args,reuse=reuse:ctx.command(args,effect='verify',timeout=300) and {'passed':True,'reused':reuse},reconcile=lambda _:RETRY)
            def unchanged():
                for rel,sha in {**source,**configs,**tests}.items():
                    if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Arquivo mudou durante a execução: '+rel)
                if not matches(root,files):raise Blocked('Payload foi alterado durante a execução')
            unchanged();fingerprint=digest({'source':source,'configs':configs})
            bridge=HMLIntegracao(ctx,logs,fingerprint);bridge.preflight();bridge.deploy();bridge.verify();bridge.alias();unchanged()
            doc='docs/wizard-commander/STATUS-3.2-INTEGRACAO.md';p=root/doc;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text('# WC32 — percurso integrado em homologação\n\nSite público → catálogo real → serviço escolhido → cadastro/entrada → confirmação e vínculo → profissionais do serviço → escolha revalidada.\n\nPáginas públicas não exigem conta da agência. A proteção da Vercel no Preview não foi alterada.\n\nAutenticação, confirmação, recuperação, antiabuso e migrações anteriores preservados, sem reexecutar os respectivos E2E. Testes novos cobrem navegação/contratos alterados, redirecionamento seguro, vínculo serviço-profissional e retirada de elegibilidade. As sessões de fixture foram preparadas diretamente no HML: não representam novo teste de login. Fixtures removidas.\n\nURL: '+bridge.info['base']+'\nDeployment: '+bridge.info['new_url']+'\n\nNão implementa disponibilidade por data, preços reais, solicitação, aceite, cobrança, documentos, referências ou avaliações. Sem push ou alteração de produção; gates globais Preview permanecem fechados.\n')
            scope=sorted(set(registry['files'])|set(files)|{'tools/str_wizard/package-manifest.json',doc})
            result=close_local(ctx,scope,'feat(agencia): integra site publico, cadastro e selecao por servico em HML','str/wc32-integracao',logs/'backups')
            ctx.state.update(complete=True,closure=result);ctx.save()
            ctx.log('CONCLUIDO HML | site público, cadastro e seleção integrados; fixtures removidas')
            ctx.log('ABRIR SITE | '+bridge.info['base']+'/');ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
            ctx.log('REAPROVEITADO | autenticação, e-mails, antiabuso e WC005; nenhum E2E desses módulos repetido')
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
