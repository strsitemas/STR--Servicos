"""WC35: ficha, documentos privados e análise administrativa integrados."""
from pathlib import Path
import json,sys
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,install_files,matches,close_local
from .wc35_hml import CadastroHML
BRANCH='feat/str-025-modelagem-neon';BASE='c3b85109a13d3b2ce77ba6f69b146ad4edc54f73'

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs);package=Path(__file__).parent;ctx=Context(root,logs/'core','wc35-candidaturas')
    try:
        with Lock(logs/'core/locks/wc35-candidaturas.lock'),Lock(logs/'core/locks/wc34-catalogo.lock'),Lock(logs/'core/locks/wc33-visual.lock'),Lock(logs/'core/locks/wc32-integracao.lock'),Lock(logs/'core/locks/wc31-local.lock'),Lock(logs/'core/locks/wc30-hml.lock'),Lock(logs/'core/locks/wc29-core-v1.lock'):
            def git(args):return ctx.command(['git',*args])
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da autorizada')
            previous=json.loads((logs/'core/state/wc34-catalogo.json').read_text())
            if previous.get('complete') is not True or previous.get('closure',{}).get('commit')!=BASE:raise Blocked('WC34 catálogo ainda não concluído no checkpoint esperado')
            git(['merge-base','--is-ancestor',BASE,'HEAD'])
            registry=json.loads((package/'package-manifest.json').read_text());files=json.loads((package/'wc35-files.json').read_text())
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
            core_previous=json.loads((logs/'core/state/wc33-visual.json').read_text())
            old=core_previous.get('steps',{}).get('testes_nucleo',{})
            if old.get('status')=='passed' and old.get('fingerprint')==core_fp and ctx.state['steps'].get('testes_nucleo',{}).get('status')!='passed':
                ctx.state['steps']['testes_nucleo']={'status':'passed','effect':'verify','fingerprint':core_fp,'result':{'source':'wc33-visual','same_inputs':True}};ctx.save()
            ctx.step('testes_nucleo',core_fp,lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_core.py','-v'],effect='verify') and {'passed':True},reconcile=lambda _:RETRY)
            prior_files=json.loads((package/'wc35-previous-ui-files.json').read_text())
            ui_test='tests/e2e/wc35-dossie.spec.ts'
            if set(prior_files)!=set(files) or any(prior_files[p]!=files[p] for p in files if p!=ui_test):raise Blocked('Reparo deve alterar somente o seletor do teste conhecido')
            install_set=json.loads(json.dumps(files))
            if (root/ui_test).is_file() and hash_file(root/ui_test)==digest(prior_files[ui_test]['text'].encode()):install_set[ui_test]['old']=digest(prior_files[ui_test]['text'].encode())
            entry=ctx.state['steps'].get('instalacao',{})
            if entry.get('status')=='passed' and entry.get('fingerprint')==digest(prior_files) and digest(files)!=digest(prior_files):
                if not all((root/p).is_file() and hash_file(root/p) in {digest(prior_files[p]['text'].encode()),digest(files[p]['text'].encode())} for p in files):raise Blocked('Instalação divergiu do estado conhecido; conteúdo preservado')
                ctx.state.setdefault('repairs',{})['wc35_ui_selector']=dict(entry);entry['status']='failed';entry['reason']='known_ui_selector_upgrade';ctx.save()
                ctx.log('REPARO | campo de experiência identificado pelo nome próprio do formulário; aplicação preservada')
            if ctx.state['steps'].get('instalacao',{}).get('status')=='passed' and not matches(root,files):
                ctx.state['steps']['instalacao']['status']='uncertain';ctx.save()
            ctx.step('instalacao',digest(files),lambda:install_files(ctx,install_set),effect='local',reconcile=lambda _:({'reconciled':True} if matches(root,files) else RETRY))
            if not matches(root,files):raise Blocked('Integração divergiu do pacote')
            ctx.step('testes_candidaturas',digest({'module':hash_file(package/'wc35_hml.py'),'tests':hash_file(package/'tests/test_wc35.py')}),lambda:ctx.command([sys.executable,'-m','unittest','discover','-s','tools/str_wizard/tests','-p','test_wc35.py','-v'],effect='verify') and {'passed':True},reconcile=lambda _:RETRY)
            nxt=['node','node_modules/next/dist/bin/next'];tsc=['node','node_modules/typescript/bin/tsc'];pw=['node','node_modules/@playwright/test/cli.js']
            runtime={
              'node':ctx.probe('node',['node','--version'],['node','--help'],['--version']),
              'next':ctx.probe('next',nxt+['--version'],nxt+['build','--help'],['build']),
              'tsc':ctx.probe('tsc',tsc+['--version'],tsc+['--help'],['--noEmit']),
              'playwright':ctx.probe('playwright',pw+['--version'],pw+['test','--help'],['--config','--reporter']),
              'git-bundle':ctx.probe('git-bundle',['git','--version'],['git','bundle','-h'],['verify','create'],help_ok=(0,129))}
            configs={p:hash_file(root/p) for p in ['package.json','package-lock.json','tsconfig.json','playwright.config.ts','playwright.wc35.config.ts']}
            for p in ['next.config.ts','next.config.js','next.config.mjs']:
                if (root/p).is_file():configs[p]=hash_file(root/p)
            source={p.relative_to(root).as_posix():hash_file(p) for name in ['src','public'] if (root/name).exists() for p in (root/name).rglob('*') if p.is_file()}
            tests={p:hash_file(root/p) for p in files if p.startswith('tests/')}
            common={'configs':configs,'runtime':{k:{a:b for a,b in v.items() if a in ['key','version']} for k,v in runtime.items() if k!='git-bundle'}}
            checks=[
              ('api_documentos',['node','--test','tests/wizard/wc35-apresentacao.test.mjs','tests/wizard/wc35-dossie.test.mjs'],{'src':source,'tests':tests}),
              ('tipos_next',nxt+['typegen'],{'paths':sorted(source)}),
              ('typescript',tsc+['--noEmit'],{'src':source,'tests':tests}),
              ('interface_candidaturas',pw+['test','--config=playwright.wc35.config.ts','--reporter=list'],{'src':source,'tests':tests}),
              ('build',nxt+['build'],{'src':source})]
            for name,args,inputs in checks:
                fp=digest({'common':common,'inputs':inputs});oldtests={**tests,ui_test:digest(prior_files[ui_test]['text'].encode())}
                prior_fp=digest({'common':common,'inputs':{**inputs,'tests':oldtests}}) if 'tests' in inputs else None
                approved=ctx.state['steps'].get(name,{});reuse=None
                if name=='api_documentos' and approved.get('status')=='passed' and approved.get('fingerprint')==prior_fp and fp!=prior_fp:
                    ctx.state.setdefault('repairs',{})['api_documentos_selector_reuse']=dict(approved)
                    approved['fingerprint']=fp;approved['evidence']={'unchanged_api_sources_and_tests':True,'prior_fingerprint':prior_fp,'only_ui_test_changed':ui_test};ctx.save()
                    ctx.log('REAPROVEITADO | API aprovada; somente seletor de teste de interface alterado')
                if name=='interface_candidaturas' and approved.get('status')=='failed' and approved.get('fingerprint')==prior_fp:
                    import re
                    diagnostic=logs/'core/runs/wc35-candidaturas-1795901488551074426/diagnostico-1.txt'
                    if diagnostic.is_file():
                        evidence=diagnostic.read_text(errors='replace')
                        if re.search(r'\b6 passed\b',evidence) and re.search(r'\b1 failed\b',evidence) and 'WC35 ficha mantém rascunho após conflito e só envia anexos depois de salvar' in evidence and 'locator.fill' in evidence:
                            args=[*args,'--grep','WC35 ficha mantém rascunho após conflito e só envia anexos depois de salvar']
                            reuse={'passed_unchanged':6,'diagnostic':str(diagnostic),'sha256':hash_file(diagnostic),'prior_fingerprint':prior_fp}
                            ctx.log('REAPROVEITADO | seis cenários de interface comprovados; executar somente o cenário corrigido')
                ctx.step(name,fp,lambda args=args,reuse=reuse:ctx.command(args,effect='verify',timeout=300) and {'passed':True,'reused':reuse},reconcile=lambda _:RETRY)

            def unchanged():
                for rel,sha in {**source,**configs,**tests}.items():
                    if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Arquivo mudou durante a execução: '+rel)
                if not matches(root,files):raise Blocked('Payload foi alterado durante a execução')
            unchanged();fingerprint=digest({'source':source,'configs':configs})
            bridge=CadastroHML(ctx,logs,fingerprint);bridge.preflight();bridge.migration_state();bridge.backup();bridge.migrate();bridge.configure_key();bridge.grant_admin();bridge.deploy();bridge.verify();bridge.alias();unchanged()
            doc='docs/wizard-commander/STATUS-3.5-CANDIDATURAS.md';p=root/doc;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text('# WC35 — cadastro documental e avaliação STR\n\nFicha privada, apresentação profissional, foto, identidade frente/verso, certidão de antecedentes; rascunho, envio, correção e reenvio. Anexos de até 1 MB, cifrados AES-256-GCM no banco, downloads autenticados e auditados. Sem URL pública ou documentos no catálogo. O sistema limita formato e tamanho, mas não executa antivírus, consulta de antecedentes ou validação automática de autenticidade. Conferência humana registrada por anexo.\n\nPainel /str: sessão individual confirmada e permissão administrativa em tabela separada, sem token da infraestrutura no navegador. Administrador autorizado: strsitemas@gmail.com. Conta existente preservada; se ausente, preparada sem senha conhecida, usando os fluxos existentes de recuperação e confirmação para o titular definir seu acesso. Sem conceder privilégios por campos do cadastro. Aprovação exige ficha, anexos conferidos, contato confirmado e serviço ativo; suspensão integra os vínculos já existentes. Cada decisão tem identidade do ator, motivo e revisão, com proteção contra sobrescrita concorrente.\n\nWC006 aplicada somente após backup Neon HML; WC005 e homologações de autenticação/e-mail não repetidas. Contas e anexos de fixture removidos; candidatos reais preservados. Chave privada persistida fora do repositório em ~/.config/str-servicos/wc35-seguranca.json; não excluir nem rotacionar sem procedimento de migração de dados. Novo Preview isolado; gates globais permanecem fechados. Sem envio de e-mail automático, push ou alteração de produção.\n\nURL: '+bridge.info['base']+'\nCadastro: /wizard/documentos\nAdministração: /str\n\nSolicitação, aceite, agenda, cobrança, verificação externa de documentos e política operacional de retenção para produção continuam fora desta entrega.\n')
            scope=sorted(set(registry['files'])|set(files)|{'tools/str_wizard/package-manifest.json',doc})
            result=close_local(ctx,scope,'feat(candidaturas): integra ficha, anexos privados e painel de avaliacao STR','str/wc35-candidaturas',logs/'backups')
            ctx.state.update(complete=True,closure=result);ctx.save()
            ctx.log('CONCLUIDO HML | ficha, anexos privados, correções e avaliação administrativa integrados; fixtures removidas')
            ctx.log('CADASTRO | '+bridge.info['base']+'/wizard/documentos');ctx.log('ADMINISTRAÇÃO | '+bridge.info['base']+'/str')
            ctx.log('ACESSO | strsitemas@gmail.com; use sua senha existente. Se necessário, defina em /wizard/recuperar-senha e confirme o e-mail em Minha conta')
            ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
            ctx.log('REAPROVEITADO | autenticação, e-mails, antiabuso, catálogo e WC005; sem repetir E2E anteriores')
            ctx.log('ESCOPO | HML; sem push, envio automático de e-mail ou alteração de produção')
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
