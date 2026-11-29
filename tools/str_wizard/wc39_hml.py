"""Retomada de confirmação de interface: sem SQL, fixtures ou decisões em candidatos reais."""
from pathlib import Path
import json,re,tempfile
from .core import Blocked,RETRY,digest
from .wc33_hml import VisualHML
BASE='92cf7d65d102a0bed95539092835b315ffae548f'
class PainelHML(VisualHML):
 def __init__(self,ctx,logs,fp):
  previous=json.loads((Path(logs)/'core/state/wc38-logout.json').read_text())
  if previous.get('complete') is not True or previous.get('closure',{}).get('commit')!=BASE:raise Blocked('WC38 ainda não concluído no checkpoint esperado')
  origin=previous['hml'];ctx.state.setdefault('hml',{'base':origin['base'],'old_id':origin['deployment_id'],'old_url':origin['new_url'],'projectId':origin['projectId']})
  super().__init__(ctx,logs,fp)
 def authorizer(self,args):
  # Publicação Preview e alias herdados; nenhum driver SQL ou PATCH é permitido.
  return bool(args and args[0]=='vercel' and len(args)>1 and (args[1]=='deploy' or args[1:3]==['alias','set'])) and super().authorizer(args)
 def verify(self):
  def check():
   for route,expected,marker in [('/str',200,'Conferência individual com confirmação da situação salva.'),('/api/wizard/str',403,None),('/api/wizard/dossie',401,None),('/api/wizard/profissionais',401,None)]:
    with tempfile.TemporaryDirectory(prefix='str-wc39-http-') as tmp:
     body=Path(tmp)/'body';r=self.vc(['curl',route,'--deployment',self.info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request','GET','--output',str(body),'--write-out','WC_HTTP:%{http_code}'],effect='read',timeout=60)
     codes=re.findall(r'WC_HTTP:(\d{3})',r.stdout)
     if not codes or int(codes[-1])!=expected or not body.is_file():raise Blocked('Painel HML não confirmado: '+route)
     if marker and marker not in body.read_text(errors='replace'):raise Blocked('Correção do painel ausente no HTML publicado')
   self.ctx.log('PASS | Preview publicado; consulta de profissionais sem sessão bloqueada; nenhuma contratação criada')
   return {'panel':'published','guards':'preserved','no_sql':True,'no_real_decisions':True}
  self.ctx.step('tomador_hml',digest({'deployment':self.info['deployment_id'],'source':self.fp}),check,effect='verify',reconcile=lambda _:RETRY)
