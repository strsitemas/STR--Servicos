"use client";
import { useEffect, useState } from "react";
import AgendaAutonoma from "@/components/wizard/agenda-autonoma";
import MinhaApresentacao from "@/components/wizard/minha-apresentacao";
import MeusServicos from "@/components/wizard/meus-servicos";
type Perfil = { nome: string; ativo: boolean; status_validacao?: string; cidade?: string; uf?: string };
const STATUS: Record<string, string> = { PENDENTE: "Cadastro pendente", APROVADO: "Aprovado", REPROVADO: "Não aprovado", SUSPENSO: "Suspenso" };
export default function PerfilConta({ papel, confirmado }: { papel: string; confirmado: boolean }) {
  const [perfil, setPerfil] = useState<Perfil | null>(null);
  const [falta, setFalta] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const [mensagem, setMensagem] = useState("Consultando seu cadastro...");
  useEffect(() => {
    const controller = new AbortController();
    void fetch("/api/wizard/perfil", { cache: "no-store", signal: controller.signal }).then(async r => {
      const data = await r.json();
      if (controller.signal.aborted) return;
      if (r.ok) { setPerfil(data.perfil); setMensagem(""); }
      else if (r.status === 404) { setFalta(true); setMensagem("Complete seu cadastro para continuar."); }
      else setMensagem("Não foi possível consultar seu cadastro agora.");
    }).catch(() => { if (!controller.signal.aborted) setMensagem("Não foi possível conectar. Tente mais tarde."); });
    return () => controller.abort();
  }, []);
  async function completar() {
    if (ocupado) return;
    setOcupado(true);
    try {
      const r = await fetch("/api/wizard/perfil", { method: "POST", signal: AbortSignal.timeout(15000) });
      const data = await r.json();
      if (r.ok) { setPerfil(data.perfil); setFalta(false); setMensagem("Cadastro vinculado à sua conta."); }
      else setMensagem(data.erro || "Não foi possível completar o cadastro.");
    } catch { setMensagem("Não foi possível conectar. Tente novamente."); }
    finally { setOcupado(false); }
  }
  const precisaConfirmar = papel === "CLIENTE" && !confirmado;
  return <section className="mt-6 rounded border p-4" aria-label="Meu cadastro">
    <h2 className="text-xl font-semibold">Meu cadastro</h2>
    {perfil && <><p>{perfil.nome}</p>{perfil.status_validacao && <p>Situação: {STATUS[perfil.status_validacao] || "Em análise"}.</p>}
      {papel === "PROFISSIONAL" && <><p>{perfil.cidade} / {perfil.uf}</p><p>{perfil.ativo ? "Disponível após aprovação e confirmação de contato." : "A participação depende da análise da STR e da confirmação de contato."}</p></>}
    </>}
    {falta && <><button className="mt-3 rounded border p-3 disabled:opacity-50" onClick={completar} disabled={ocupado || precisaConfirmar}>{ocupado ? "Aguarde..." : "Completar meu cadastro"}</button>
      {precisaConfirmar && <p>Confirme seu e-mail antes de completar o cadastro.</p>}</>}
    {perfil && papel === "PROFISSIONAL" && <><MinhaApresentacao /><MeusServicos /><AgendaAutonoma /></>}
    <p aria-live="polite">{mensagem}</p>{perfil && confirmado && (papel === "CLIENTE" || papel === "PROFISSIONAL") && <p className="mt-3"><a className="underline" href="/wizard/solicitacoes">Minhas solicitações</a></p>}
  </section>;
}
