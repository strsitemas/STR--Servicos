import {sessao} from "@/lib/wizard/session";
import {jsonError,lerJson} from "@/lib/wizard/security";
import {vinculosHabilitados} from "@/lib/wizard/perfil";
import {minhaApresentacao,salvarApresentacao} from "@/lib/wizard/apresentacao-profissional";
import {mesmaOrigem} from '@/lib/wizard/dossie-seguranca';
async function atender(req: Request, escrever: boolean) {
  if (!vinculosHabilitados()) return jsonError(503,"Apresentação temporariamente indisponível");
  try {
    const conta=await sessao(req);
    if (!conta) return jsonError(401,"Entre com sua conta");
    if (conta.papel!=="PROFISSIONAL") return jsonError(403,"Área exclusiva do profissional");
    const headers={"Cache-Control":"private, no-store"};
    if (!escrever) {
      const perfil=await minhaApresentacao(String(conta.id));
      return perfil ? Response.json({perfil},{headers}) : jsonError(404,"Complete seu cadastro profissional antes de continuar");
    }
    if(!mesmaOrigem(req))return jsonError(403,'Origem da operação não permitida');
    const data=await lerJson(req);
    if (!data || typeof data.apresentacao!=="string" || data.apresentacao.length>2000 ||
        typeof data.revisao!=="string" || !/^[a-f0-9]{64}$/.test(data.revisao) ||
        /[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(data.apresentacao))
      return jsonError(400,"Informe uma apresentação de até 2.000 caracteres e uma revisão válida");
    // Conta, papel, status, ativo e ID de perfil do corpo nunca são autoridade.
    const result=await salvarApresentacao(String(conta.id),data.apresentacao.trim(),data.revisao);
    if (result.status==="ausente") return jsonError(404,"Complete seu cadastro profissional antes de continuar");
    if (result.status==="conflito") return jsonError(409,"A apresentação mudou. Consulte a versão atual antes de salvar novamente");
    return Response.json({perfil:result.perfil},{headers});
  } catch {return jsonError(503,"Apresentação temporariamente indisponível");}
}
export async function GET(req: Request){return atender(req,false);}
export async function PUT(req: Request){return atender(req,true);}
