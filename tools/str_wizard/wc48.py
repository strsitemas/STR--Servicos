from pathlib import Path
import json,subprocess,hashlib,os
from .core import Context,Lock,RETRY,digest,install_files,matches
BASE='55eafca33069bd1e4f09bd2b9cd6ff181c1a172d'
def run(root,logs):
 root=Path(root);logs=Path(logs);ctx=Context(root,logs/'core','wc48-pagamentos')
 try:
  with Lock(logs/'core/locks/wc48-pagamentos.lock'):
   p=json.loads((logs/'core/state/wc47-planos.json').read_text())
   if not p.get('complete') or p['closure']['commit']!=BASE:raise RuntimeError('WC47 divergente')
   files=json.loads((Path(__file__).parent/'wc48-files.json').read_text())
   ctx.step('instalacao',digest(files),lambda:install_files(ctx,files),effect='local',reconcile=lambda _:({'reconciled':True} if matches(root,files) else RETRY))
   if not matches(root,files):raise RuntimeError('Arquivos divergentes')
   fp=digest(files)
   for name,args in [('tipos_next',['node','node_modules/next/dist/bin/next','typegen']),('typescript',['node','node_modules/typescript/bin/tsc','--noEmit']),('regras_pagamentos',['node','--experimental-strip-types','--test','tests/wizard/wc48-pagamentos.test.mjs']),('build',['node','node_modules/next/dist/bin/next','build'])]:
    ctx.step(name,fp,lambda args=args:ctx.command(args,effect='verify',timeout=300) and {'passed':True},reconcile=lambda _:RETRY)
   ctx.state.update(complete=False,local_validated=True);ctx.save();ctx.log('PASS | WC48 local; HML e WC012 pendentes; gate fechado');return 0
 except Exception as e:ctx.log('BLOQUEADO | '+type(e).__name__+': '+str(e));return 2
 finally:print('RELATORIO:',ctx.run_dir/'relatorio.md',flush=True)
