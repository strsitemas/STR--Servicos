import {sessao} from "@/lib/wizard/session";
import {vinculosHabilitados} from "@/lib/wizard/perfil";
import {jsonError,lerJson} from "@/lib/wizard/security";
import {meusServicos,definirMeuServico} from "@/lib/wizard/meus-servicos";
import {UUID_PERFIL} from "@/lib/wizard/navegacao";
async function atender(req:Request,escrever:boolean){
 if(!vinculosHabilitados())return jsonError(503,'Serviço temporariamente indisponível');
 try{
 const conta=await sessao(req);if(!conta)return jsonError(401,'Entre com sua conta');if(conta.papel!=='PROFISSIONAL')return jsonError(403,'Área exclusiva do profissional');
 if(escrever){const data=await lerJson(req);if(!data||typeof data.servico_id!=='string'||!UUID_PERFIL.test(data.servico_id)||typeof data.selecionado!=='boolean')return jsonError(400,'Seleção inválida');
 if(!await definirMeuServico(String(conta.id),data.servico_id,data.selecionado))return jsonError(409,'Complete seu cadastro e selecione um serviço ativo');
 return Response.json({atualizado:true},{headers:{'Cache-Control':'private, no-store'}});}
 const resultado=await meusServicos(String(conta.id));if(!resultado?.vinculado)return jsonError(404,'Complete seu cadastro profissional');
 return Response.json({servicos:resultado.servicos},{headers:{'Cache-Control':'private, no-store'}});
 }catch{return jsonError(503,'Serviço temporariamente indisponível');}
}
export async function GET(req:Request){return atender(req,false);}
export async function POST(req:Request){return atender(req,true);}
