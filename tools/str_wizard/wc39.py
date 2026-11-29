"""WC38: recuperação da conferência e mensagem de erro junto ao anexo."""
from pathlib import Path
import json,sys
from .core import Context,Blocked,Lock,RETRY,digest,hash_file,install_files,matches,close_local
from .wc39_hml import PainelHML
BRANCH='feat/str-025-modelagem-neon';BASE='92cf7d65d102a0bed95539092835b315ffae548f'

def run(root,logs):
    root=Path(root).resolve();logs=Path(logs);package=Path(__file__).parent;ctx=Context(root,logs/'core','wc39-tomador')
    try:
        with Lock(logs/'core/locks/wc39-tomador.lock'),Lock(logs/'core/locks/wc38-logout.lock'),Lock(logs/'core/locks/wc37-confirmacao.lock'),Lock(logs/'core/locks/wc36-painel.lock'),Lock(logs/'core/locks/wc35-candidaturas.lock'),Lock(logs/'core/locks/wc34-catalogo.lock'),Lock(logs/'core/locks/wc33-visual.lock'),Lock(logs/'core/locks/wc32-integracao.lock'),Lock(logs/'core/locks/wc31-local.lock'),Lock(logs/'core/locks/wc30-hml.lock'),Lock(logs/'core/locks/wc29-core-v1.lock'):
            def git(args):return ctx.command(['git',*args])
            if git(['branch','--show-current']).stdout.strip()!=BRANCH:raise Blocked('Branch diferente da autorizada')
            previous=json.loads((logs/'core/state/wc38-logout.json').read_text())
            if previous.get('complete') is not True or previous.get('closure',{}).get('commit')!=BASE:raise Blocked('WC38 ainda não concluído no checkpoint esperado')
            git(['merge-base','--is-ancestor',BASE,'HEAD'])
            registry=json.loads((package/'package-manifest.json').read_text());files=json.loads((package/'wc39-files.json').read_text())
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
            page='src/app/wizard/profissionais/page.tsx'
            patch(page,[
                ('import Link from "next/link";', 'import Link from "next/link";\nimport BotaoSair from "@/components/wizard/botao-sair";\nimport PreferenciaServico from "@/components/wizard/preferencia-servico";'),
                ('const [cursor, setCursor]', 'const [autorizado, setAutorizado] = useState(false);\n  const [cursor, setCursor]'),
                ('if (!r.ok) { setProfissionais([]);', 'if (!r.ok) { setAutorizado(false); setProfissionais([]);'),
                ('setProfissionais(old => apos ?', 'setAutorizado(true); setProfissionais(old => apos ?'),
                ('if (r.status === 401 || r.status === 403) { setProfissionais([]);', 'if (r.status === 401 || r.status === 403) { setAutorizado(false); setProfissionais([]);'),
                ('<Link href="/wizard/entrar">Entrar</Link></nav>', '{autorizado ? <BotaoSair /> : <Link href="/wizard/entrar">Entrar</Link>}</nav>'),
                ('<p>{p.especialidade}</p>', '<p>{/^limpesa pós obra$/i.test(p.especialidade) ? "Limpeza pós-obra" : p.especialidade}</p>'),
                ('<p>{p.cidade} — {p.uf}</p>', '<p>{[p.cidade,p.uf].filter(Boolean).join(" — ") || "Localização não informada"}</p>'),
                ('A disponibilidade por data e a solicitação do serviço ainda não estão disponíveis.', 'Você pode informar uma preferência de data e horário após a seleção. A disponibilidade e a contratação ainda não estão disponíveis.'),
                ('<p>Escolha conferida neste momento. Ainda não há reserva ou contratação.</p>', '<p>Escolha conferida neste momento. Ainda não há reserva ou contratação.</p>{servico.current ? <PreferenciaServico key={selecionado.id+servico.current}/> : <Link href="/contratar">Escolha um serviço para continuar</Link>}')])
            nav='src/components/wizard/site-nav.tsx'
            patch(nav,[
                ('import {useRef} from "react";', 'import {useRef,useEffect,useState} from "react";\nimport {usePathname} from "next/navigation";\nimport BotaoSair from "@/components/wizard/botao-sair";'),
                (' const mobile=useRef', ' const pathname=usePathname();\n const [sessao,setSessao]=useState<{path:string;ativa:boolean}|null>(null);\n useEffect(()=>{let alive=true;let controller:AbortController|undefined;const consultar=()=>{controller?.abort();const c=new AbortController();controller=c;setSessao(null);fetch("/api/wizard/eu",{cache:"no-store",credentials:"same-origin",signal:c.signal}).then(async r=>{const j=r.ok?await r.json():null;if(alive&&!c.signal.aborted)setSessao({path:pathname,ativa:!!j?.conta});}).catch(()=>{if(alive&&!c.signal.aborted)setSessao({path:pathname,ativa:false});});};consultar();window.addEventListener("focus",consultar);return()=>{alive=false;controller?.abort();window.removeEventListener("focus",consultar);};},[pathname]);\n const mobile=useRef'),
                ('<Link href="/wizard/entrar" className="str-nav-enter"><UserRound size={18} aria-hidden="true"/>Entrar</Link>', '{sessao?.path===pathname && sessao.ativa ? <div className="flex flex-wrap items-center gap-2"><Link href="/wizard/conta" className="str-nav-enter"><UserRound size={18} aria-hidden="true"/>Minha conta</Link><BotaoSair/></div> : <Link href="/wizard/entrar" className="str-nav-enter"><UserRound size={18} aria-hidden="true"/>Entrar</Link>}')])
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
                ctx.state['steps']['testes_nucleo']={'status':'passed','effect':'verify','fingerprint':core_fp,'result':{'source':'wc38-logout','same_inputs':True}};ctx.save()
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
            configs={p:hash_file(root/p) for p in ['package.json','package-lock.json','tsconfig.json','playwright.config.ts','playwright.wc39.config.ts']}
            for p in ['next.config.ts','next.config.js','next.config.mjs']:
                if (root/p).is_file():configs[p]=hash_file(root/p)
            source={p.relative_to(root).as_posix():hash_file(p) for name in ['src','public'] if (root/name).exists() for p in (root/name).rglob('*') if p.is_file()}
            tests={p:hash_file(root/p) for p in files if p.startswith('tests/')}
            common={'configs':configs,'runtime':{k:{a:b for a,b in v.items() if a in ['key','version']} for k,v in runtime.items() if k!='git-bundle'}}
            checks=[
              ('tipos_next',nxt+['typegen'],{'paths':sorted(source)}),
              ('typescript',tsc+['--noEmit'],{'src':source,'tests':tests}),
              ('interface_tomador',pw+['test','--config=playwright.wc39.config.ts','--reporter=list'],{'src':source,'tests':tests}),
              ('build',nxt+['build'],{'src':source})]
            for name,args,inputs in checks:ctx.step(name,digest({'common':common,'inputs':inputs}),lambda args=args:ctx.command(args,effect='verify',timeout=300) and {'passed':True},reconcile=lambda _:RETRY)
            def unchanged():
                for rel,sha in {**source,**configs,**tests}.items():
                    if not (root/rel).is_file() or hash_file(root/rel)!=sha:raise Blocked('Arquivo mudou durante a execução: '+rel)
                if not matches(root,files):raise Blocked('Payload foi alterado durante a execução')
            unchanged();fingerprint=digest({'source':source,'configs':configs})
            bridge=PainelHML(ctx,logs,fingerprint);bridge.preflight();bridge.deploy();bridge.verify();bridge.alias();unchanged()
            doc='docs/wizard-commander/STATUS-3.9-TOMADOR.md';p=root/doc;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text('# WC39 — continuidade do tomador\n\nNavegação conforme sessão, seleção protegida pela API existente e preferência de data/horário somente em memória. Não consulta disponibilidade, não grava solicitação, não reserva ou cobra. Testes de interface simulados e GET sem sessão em Preview.\n\nURL: '+bridge.info['base']+'/wizard/profissionais\n')
            scope=sorted(set(registry['files'])|set(files)|{'tools/str_wizard/package-manifest.json',doc})
            result=close_local(ctx,scope,'feat(tomador): navegação autenticada e preferência de serviço','str/wc39-tomador',logs/'backups')
            ctx.state.update(complete=True,closure=result);ctx.save()
            ctx.log('CONCLUIDO HML | navegação do tomador e preferência de serviço publicadas')
            ctx.log('TOMADOR | '+bridge.info['base']+'/wizard/profissionais');ctx.log('COMMIT | '+result['commit']);ctx.log('TAG | '+result['tag']);ctx.log('BACKUP GIT | '+result['bundle']['path'])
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
