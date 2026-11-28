"""HML visual: nenhum acesso Neon, fixture ou repetição de testes funcionais."""
from pathlib import Path
import json,re,tempfile
from .core import Blocked,digest,RETRY
from .wc32_hml import HMLIntegracao
from .wc30 import SCOPE
class VisualHML(HMLIntegracao):
    def __init__(self,ctx,logs,source_fingerprint):
        previous=json.loads((Path(logs)/'core/state/wc32-integracao.json').read_text())
        if previous.get('complete') is not True:raise Blocked('Integração WC32 ainda não concluída')
        origin=previous['hml']
        ctx.state.setdefault('hml',{'base':origin['base'],'old_id':origin['deployment_id'],'old_url':origin['new_url'],'projectId':origin['projectId']})
        super().__init__(ctx,logs,source_fingerprint)
    def preflight(self):
        link=json.loads((self.root/'.vercel/project.json').read_text())
        if link.get('projectId')!=self.info['projectId']:raise Blocked('Vínculo Vercel divergiu do HML aprovado')
        r=self.vc(['project','inspect','str-servicos-domesticos'])
        if not re.search(r'(?<![A-Za-z0-9_])'+re.escape(link['projectId'])+r'(?![A-Za-z0-9_])',r.stdout+r.stderr):raise Blocked('Projeto remoto não confirmado')
        if self.inspect(self.info['base']) not in {self.info['old_id'],self.info.get('deployment_id')}:raise Blocked('Alias alterado fora do wizard; não substituir')
        self.ctx.probe('vercel-deploy',['vercel','--version'],['vercel','deploy','--help'],['--environment','--env'])
        self.ctx.probe('vercel-curl',['vercel','--version'],['vercel','curl','--help'],['--deployment'])
        self.ctx.log('PASS | HML visual confirmado; sem consulta Neon, migração ou envio de e-mail')
    def verify(self):
        def check():
            home=self.http('/',200,json_body=False)
            if not all(t in home for t in ['Sua casa bem cuidada.','Seu tempo de volta.','str-hero','str-mobile-nav','lar-str-v1.png']):raise Blocked('Layout ou imagem não constam no HTML publicado')
            for route,marker in [('/servicos','str-catalog'),('/contratar','Escolha seu serviço'),('/wizard/entrar','Entrar'),('/wizard/profissional','Cadastro de profissional')]:
                if marker not in self.http(route,200,json_body=False):raise Blocked('Página integrada não acessível: '+route)
            asset=json.loads((self.package/'wc33-assets.json').read_text())
            with tempfile.TemporaryDirectory(prefix='str-wc33-image-') as tmp:
                p=Path(tmp)/'image.png'
                r=self.vc(['curl','/'+asset['path'].removeprefix('public/'),'--deployment',self.info['new_url'],'--yes','--silent','--show-error','--max-time','30','--request','GET','--output',str(p),'--write-out','WC_HTTP:%{http_code}'],effect='read',timeout=60)
                from .core import hash_file
                if 'WC_HTTP:200' not in r.stdout or not p.is_file() or hash_file(p)!=asset['sha256']:raise Blocked('Imagem publicada ausente ou diferente do pacote visual')
            self.ctx.log('PASS | novo visual e imagem íntegra no Preview; navegação integrada acessível')
            return {'pages':5,'image_integrity':'matched','business_tests':'reused_wc32'}
        self.ctx.step('visual_hml',digest({'id':self.info['deployment_id'],'source':self.fp}),check,effect='verify',reconcile=lambda _:RETRY)
