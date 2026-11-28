"use client";
import { useState } from "react";
import { destinoSeguro } from "@/lib/wizard/navegacao";
export default function CadastroProfissional() {
  const [msg, setMsg] = useState("");
  const [criado,setCriado]=useState(false);
  const [destino,setDestino]=useState("/wizard/conta");
  const [ocupado,setOcupado]=useState(false);
  async function enviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); if(ocupado||criado)return;setOcupado(true);setMsg("Processando...");
    const form = new FormData(e.currentTarget);
    const payload = Object.fromEntries(form.entries());
    try {
      const resp = await fetch("/api/wizard/cadastrar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...payload, papel: "PROFISSIONAL" }) });
      const data = await resp.json();
      if(resp.ok){setCriado(true);setDestino(destinoSeguro(window.location.search));}
      setMsg(resp.ok ? "Conta criada. Entre para completar a ficha, escolher seus serviços, anexar os documentos e enviar para análise da STR." : data.erro || "Erro");
    } catch { setMsg("Serviço indisponível"); }
    finally {setOcupado(false);}
  }
  return <main className="mx-auto max-w-md p-8"><h1 className="text-2xl font-bold">Cadastro de profissional</h1><form className="mt-5 grid gap-3" onSubmit={enviar}><input name="nome" aria-label="Nome" placeholder="Nome completo" required className="border p-3"/><input name="email" aria-label="E-mail" type="email" placeholder="E-mail" required className="border p-3"/><input name="senha" aria-label="Senha" type="password" placeholder="Senha forte" required minLength={12} className="border p-3"/><input name="cidade" aria-label="Cidade" placeholder="Cidade" required className="border p-3"/><input name="uf" aria-label="UF" placeholder="UF" minLength={2} maxLength={2} required className="border p-3"/><input name="especialidade" aria-label="Especialidade" placeholder="Especialidade" required className="border p-3"/><button disabled={ocupado||criado} className="rounded bg-slate-900 p-3 text-white disabled:opacity-50">Enviar candidatura</button></form><p role="status" className="mt-4">{msg}</p>{criado && <p className="mt-4"><a className="underline" href={"/wizard/entrar?next="+encodeURIComponent(destino)}>Entrar e continuar</a></p>}</main>;
}
