"""WC39: recuperação da conferência e mensagem de erro junto ao anexo."""
from pathlib import Path
import json,sys
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,install_files,matches,close_local
from .wc40_hml import PainelHML
BRANCH='feat/str-025-modelagem-neon';BASE='4bb9505bff306b9e4090377934e411a0f400759d'

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs);package=Path(__file__).parent;ctx=Context(root,logs/'core','wc40-agenda')
    try:
        with Lock(logs/'core/locks/wc40-agenda.lock'),Lock(logs/'core/locks/wc39-tomador.lock'),Lock(logs/'core/locks/wc38-logout.lock'),Lock(logs/'core/locks/wc37-confirmacao.lock'),Lock(logs/'core/locks/wc36-painel.lock'),Lock(logs/'core/locks/wc35-candidaturas.lock'),Lock(logs/'core/locks/wc34-catalogo.lock'),Lock(logs/'core/locks/wc33-visual.lock'),Lock(logs/'core/locks/wc32-integracao.lock'),Lock(logs/'core/locks/wc31-local.lock'),Lock(logs/'core/locks/wc30-hml.lock'),Lock(logs/'core/locks/wc29-core-v1.lock'):
            def git(args):return ctx.command(['git',*args])
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da autorizada')
            previous=json.loads((logs/'core/state/wc39-tomador.json').read_text())
            if previous.get('complete') is not True or previous.get('closure',{}).get('commit')!=BASE:raise Blocked('WC39 ainda não concluído no checkpoint esperado')
            git(['merge-base','--is-ancestor',BASE,'HEAD'])
            registry=json.loads((package/'package-manifest.json').read_text());files=json.loads((package/'wc40-files.json').read_text())
            for rel,sha in registry['files'].items():
                if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Ferramenta alterada: '+rel)
            def patch(rel, replacements):
                original=git(['show',BASE+':'+rel]).stdout
                # git command output preserves source; obtain exact blob bytes separately via local git.
                import subprocess
                raw=subprocess.check_output(['git','show',BASE+':'+rel],cwd=root)
                text=raw.decode('utf-8')
                for old,new in replacements:
                    if text.count(old)!=1:raise Blocked('Marcador de interface divergiu: '+rel)
                    text=text.replace(old,new,1)
                files[rel]={'old':__import__('hashlib').sha256(raw).hexdigest(),'text':text}
            patch('src/components/wizard/perfil-conta.tsx',[
                ('import MinhaApresentacao', 'import AgendaAutonoma from "@/components/wizard/agenda-autonoma";\nimport MinhaApresentacao'),
                ('<MinhaApresentacao /><MeusServicos />','<MinhaApresentacao /><MeusServicos /><AgendaAutonoma />')])
            patch('src/app/wizard/profissionais/page.tsx',[
                ('Você pode informar uma preferência de data e horário após a seleção. A disponibilidade e a contratação ainda não estão disponíveis.', 'Os horários serão definidos exclusivamente pelo prestador. A consulta de disponibilidade e a contratação ainda não estão disponíveis.')])
            patch('src/components/wizard/preferencia-servico.tsx',[(json.loads((package/'wc39-files.json').read_text())['src/components/wizard/preferencia-servico.tsx']['text'], files.pop('src/components/wizard/preferencia-servico.tsx')['text'])])
            api=git(['show',BASE+':src/app/api/wizard/profissionais/route.ts']).stdout
            for marker in ['sessao(req)', 'CLIENTE', 'email_confirmado', 'profissionaisElegiveis', 'resultado.permitido']:
                if marker not in api:raise Blocked('Autorização existente não comprovada: '+marker)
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
                ctx.state['steps']['testes_nucleo']={'status':'passed','effect':'verify','fingerprint':core_fp,'result':{'source':'wc39-tomador','same_inputs':True}};ctx.save()
            ctx.step('testes_nucleo',core_fp,lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_core.py','-v'],effect='verify') and {'passed':True},reconcile=lambda _:RETRY)
            if ctx.state['steps'].get('instalacao',{}).get('status')=='passed' and not matches(root,files):
                ctx.state['steps']['instalacao']['status']='uncertain';ctx.save()
            ctx.step('instalacao',digest(files),lambda:install_files(ctx,files),effect='local',reconcile=lambda _:({'reconciled':True} if matches(root,files) else RETRY))
            if not matches(root,files):raise Blocked('Integração divergiu do pacote')
            nxt=['node','node_modules/next/dist/bin/next'];tsc=['node','node_modules/typescript/bin/tsc'];pw=['node','node_modules/@playwright/test/cli.js']
            runtime={
              'node':ctx.probe('node',['node','--version'],['node','--help'],['--version']),
              'next':ctx.probe('next',nxt+['--version'],nxt+['build','--help'],['build']),
              'tsc':ctx.probe('tsc',tsc+['--version'],tsc+['--help'],['--noEmit']),
              'playwright':ctx.probe('playwright',pw+['--version'],pw+['test','--help'],['--config','--reporter']),
              'git-bundle':ctx.probe('git-bundle',['git','--version'],['git','bundle','-h'],['verify','create'],help_ok=(0,129))}
            configs={p:hash_file(root/p) for p in ['package.json','package-lock.json','tsconfig.json','playwright.config.ts','playwright.wc40.config.ts']}
            for p in ['next.config.ts','next.config.js','next.config.mjs']:
                if (root/p).is_file():configs[p]=hash_file(root/p)
            source={p.relative_to(root).as_posix():hash_file(p) for name in ['src','public'] if (root/name).exists() for p in (root/name).rglob('*') if p.is_file()}
            tests={p:hash_file(root/p) for p in files if p.startswith('tests/')}
            common={'configs':configs,'runtime':{k:{a:b for a,b in v.items() if a in ['key','version']} for k,v in runtime.items() if k!='git-bundle'}}
            checks=[
              ('tipos_next',nxt+['typegen'],{'paths':sorted(source)}),
              ('typescript',tsc+['--noEmit'],{'src':source,'tests':tests}),
              ('interface_agenda',pw+['test','--config=playwright.wc40.config.ts','--reporter=list'],{'src':source,'tests':tests}),
              ('build',nxt+['build'],{'src':source})]
            for name,args,inputs in checks:ctx.step(name,digest({'common':common,'inputs':inputs}),lambda args=args:ctx.command(args,effect='verify',timeout=300) and {'passed':True},reconcile=lambda _:RETRY)
            def unchanged():
                for rel,sha in {**source,**configs,**tests}.items():
                    if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Arquivo mudou durante a execução: '+rel)
                if not matches(root,files):raise Blocked('Payload foi alterado durante a execução')
            unchanged();fingerprint=digest({'source':source,'configs':configs})
            bridge=PainelHML(ctx,logs,fingerprint);bridge.preflight();bridge.deploy();bridge.verify();bridge.alias();unchanged()
            doc='docs/wizard-commander/STATUS-4.0-AGENDA.md';p=root/doc;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text('# WC40 — agenda autônoma (interface)\n\nAgenda editável exclusivamente na interface do profissional autenticado, rascunho em memória. Horários e exceções não persistidos. Tomador não define horários nem consulta disponibilidade real. Sem reserva, cobrança ou alteração administrativa. Testes de interface simulados e GET sem sessão em Preview.\n\nURL: '+bridge.info['base']+'/wizard/profissionais\n')
            scope=sorted(set(registry['files'])|set(files)|{'tools/str_wizard/package-manifest.json',doc})
            result=close_local(ctx,scope,'feat(agenda): interface autônoma do prestador','str/wc40-agenda',logs/'backups')
            ctx.state.update(complete=True,closure=result);ctx.save()
            ctx.log('CONCLUIDO HML | interface de agenda autônoma publicada; persistência pendente')
            ctx.log('PRESTADOR | '+bridge.info['base']+'/wizard/conta');ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
            ctx.log('REAPROVEITADO | WC35/WC36 e demais módulos; sem SQL, migração, e-mail, decisão real, push ou produção')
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
