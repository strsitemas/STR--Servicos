from pathlib import Path
import json,sys,unittest,copy,uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from str_wizard.wc34 import chave,preparar_plano,estado_do_plano,statements_do_plano
from str_wizard.core import Blocked
DATA=json.loads((Path(__file__).resolve().parents[1]/'wc34-catalogo.json').read_text())['services']
def row(name='Passar roupas',active=False,description='Descrição antiga'):
    return {'id':str(uuid.uuid5(uuid.NAMESPACE_URL,name)),'nome':name,'descricao':description,'ativo':active}
class CatalogoTests(unittest.TestCase):
    def test_normaliza_acentos_hifens_e_espacos(self):
        self.assertEqual(chave(' LIMPEZA  PÓS-OBRA '),chave('limpeza pos obra'))
    def test_cria_oito_categorias_sem_precos_ou_profissionais(self):
        p=preparar_plano([],DATA);self.assertEqual(len(p['new']),8)
        self.assertTrue(all(set(x)=={'id','nome','descricao','ativo'} for x in p['new']))
    def test_ids_deterministicos_e_reexecucao_sem_duplicatas(self):
        a=preparar_plano([],DATA);b=preparar_plano(a['new'],DATA)
        self.assertEqual(b['new'],[]);self.assertEqual({x['id'] for x in a['mapping']},{x['id'] for x in b['mapping']})
    def test_alias_preserva_id_descricao_e_inativacao(self):
        existing=row();p=preparar_plano([existing],DATA)
        mapped=next(x for x in p['mapping'] if x['codigo']=='passadoria')
        self.assertEqual(mapped['id'],existing['id']);self.assertFalse(mapped['ativo']);self.assertEqual(p['before'],[existing])
        self.assertEqual(len(p['new']),7)
    def test_canonico_tem_preferencia_sem_apagar_alias(self):
        a=row('Limpeza residencial',True);b=row('Diarista',True);p=preparar_plano([a,b],DATA)
        m=next(x for x in p['mapping'] if x['codigo']=='limpeza-residencial')
        self.assertEqual(m['id'],a['id']);self.assertEqual(m['equivalentes_preservados'],[b['id']]);self.assertEqual(len(p['before']),2)
    def test_aliases_ambiguos_bloqueiam_sem_plano_parcial(self):
        with self.assertRaises(Blocked):preparar_plano([row('Diarista'),row('Faxineira')],DATA)
    def test_dois_canonicos_que_diferem_so_em_caixa_bloqueiam(self):
        with self.assertRaises(Blocked):preparar_plano([row('Passadoria'),row('PASSADORIA')],DATA)
    def test_mesmo_alias_em_duas_categorias_bloqueia(self):
        data=copy.deepcopy(DATA);data[1]['aliases'].append('Diarista')
        with self.assertRaises(Blocked):preparar_plano([],data)
    def test_concilia_pristino_aplicado_e_divergente(self):
        old=row();p=preparar_plano([old],DATA)
        self.assertEqual(estado_do_plano(p,[old]),'PRISTINO')
        self.assertEqual(estado_do_plano(p,[old,*p['new']]),'APLICADO')
        changed={**old,'ativo':True};self.assertEqual(estado_do_plano(p,[changed,*p['new']]),'DIVERGENTE')
        self.assertEqual(estado_do_plano(p,[old,p['new'][0]]),'DIVERGENTE')
    def test_alteracao_de_categoria_criada_nao_e_sobrescrita(self):
        p=preparar_plano([],DATA);rows=copy.deepcopy(p['new']);rows[0]['descricao']='Mudança humana'
        self.assertEqual(estado_do_plano(p,rows),'DIVERGENTE')
    def test_inclusao_alheia_posterior_nao_e_removida(self):
        p=preparar_plano([],DATA);self.assertEqual(estado_do_plano(p,[*p['new'],row('Serviço alheio',True)]),'APLICADO')
    def test_transacao_parametrizada_sem_update_delete_ou_ddl(self):
        p=preparar_plano([],DATA);queries=statements_do_plano(p);sql='\n'.join(s['sql'] for s in queries)
        self.assertIn('LOCK TABLE str_servicos.servicos IN SHARE ROW EXCLUSIVE MODE',sql)
        self.assertIn('snapshot_ok',sql);self.assertNotRegex(sql,r'\b(?:UPDATE|DELETE|ALTER|CREATE|DROP)\b')
        self.assertEqual(sum(s['sql'].startswith('INSERT') for s in queries),8)
if __name__=='__main__':unittest.main()
