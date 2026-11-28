"use client";
import { useEffect, useState, type FormEvent } from "react";

type Modo = "confirmar-email" | "recuperar-senha" | "redefinir-senha";
const titulos = { "confirmar-email": "Confirmar e-mail", "recuperar-senha": "Recuperar acesso", "redefinir-senha": "Redefinir senha" };
export default function EmailForm({ modo }: { modo: Modo }) {
  const [token, setToken] = useState("");
  const [pronto, setPronto] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const [concluido, setConcluido] = useState(false);
  const [mensagem, setMensagem] = useState("");
  useEffect(() => {
    let ativo = true;
    void Promise.resolve().then(() => {
    if (!ativo) return;
    const url = new URL(window.location.href);
    setToken(url.searchParams.get("token") || "");
    if (url.searchParams.has("token")) {
      url.searchParams.delete("token");
      window.history.replaceState(null, "", url.pathname + url.search + url.hash);
    }
    setPronto(true);
    });
    return () => { ativo = false; };
  }, []);
  const tokenValido = /^[0-9a-f]{64}$/.test(token);
  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (ocupado || concluido) return;
    const form = evento.currentTarget;
    const campos = new FormData(form);
    if (modo === "redefinir-senha" && campos.get("senha") !== campos.get("confirmacao")) {
      setMensagem("As senhas precisam ser iguais."); return;
    }
    setOcupado(true); setMensagem("");
    const rota = modo === "recuperar-senha" ? "solicitar-recuperacao" : modo;
    const payload = modo === "recuperar-senha" ? { email: campos.get("email") }
      : modo === "confirmar-email" ? { token } : { token, senha: campos.get("senha") };
    try {
      const resposta = await fetch(`/api/wizard/${rota}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload), cache: "no-store", signal: AbortSignal.timeout(15000),
      });
      const dados = await resposta.json();
      if (!resposta.ok) {
        setMensagem(resposta.status === 429 ? "Muitas tentativas. Aguarde 15 minutos antes de tentar novamente."
          : resposta.status === 503 ? "Serviço temporariamente indisponível. Tente mais tarde."
          : dados.erro || "Não foi possível concluir. Solicite um novo link.");
        return;
      }
      setConcluido(true); form.reset(); setToken("");
      setMensagem(modo === "recuperar-senha" ? "Se houver conta elegível, enviaremos instruções."
        : modo === "confirmar-email" ? "E-mail confirmado. Você já pode voltar à sua conta."
        : "Senha redefinida. Entre novamente com sua nova senha.");
    } catch { setMensagem("Não foi possível conectar. Tente novamente."); }
    finally { setOcupado(false); }
  }
  return <main className="mx-auto max-w-md p-8">
    <h1 className="text-2xl font-bold">{titulos[modo]}</h1>
    {pronto && !concluido && (modo === "recuperar-senha" || tokenValido) &&
      <form onSubmit={enviar} className="mt-5 grid gap-3">
        {modo === "recuperar-senha" && <label>E-mail<input name="email" type="email" autoComplete="email" maxLength={254} required className="block w-full border p-3" /></label>}
        {modo === "redefinir-senha" && <>
          <p>Use de 12 a 128 caracteres, com maiúscula, minúscula e número.</p>
          <label>Nova senha<input name="senha" type="password" autoComplete="new-password" minLength={12} maxLength={128} pattern="(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9]).{12,128}" required className="block w-full border p-3" /></label>
          <label>Repita a nova senha<input name="confirmacao" type="password" autoComplete="new-password" minLength={12} maxLength={128} required className="block w-full border p-3" /></label>
        </>}
        {modo === "confirmar-email" && <p>Confirme abaixo para validar seu contato.</p>}
        <button disabled={ocupado} className="rounded bg-slate-900 p-3 text-white disabled:opacity-50">{ocupado ? "Aguarde..." : titulos[modo]}</button>
      </form>}
    {pronto && !concluido && modo !== "recuperar-senha" && !tokenValido && <p className="mt-4">Link inválido ou incompleto. Solicite um novo link.</p>}
    <p role="status" aria-live="polite" className="mt-4">{mensagem}</p>
    <nav className="mt-5 flex gap-4"><a href="/wizard/entrar">Entrar</a><a href={modo === "confirmar-email" ? "/wizard/conta" : "/wizard/recuperar-senha"}>{modo === "confirmar-email" ? "Minha conta" : "Solicitar novo link"}</a></nav>
  </main>;
}
