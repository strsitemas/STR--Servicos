"use client";
import { useState } from "react";
import { destinoSeguro } from "@/lib/wizard/navegacao";
export default function Cadastro() {
  const [msg, setMsg] = useState("");
  const [criado,setCriado]=useState(false);
  const [destino,setDestino]=useState("/wizard/conta");
  const [ocupado,setOcupado]=useState(false);
  async function enviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); if(ocupado||criado)return;setOcupado(true);setMsg("Processando...");
    const form = new FormData(e.currentTarget);
    const payload = Object.fromEntries(form.entries());
    try {
      const resp = await fetch("/api/wizard/cadastrar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...payload, papel: "CLIENTE" }) });
      const data = await resp.json();
      if(resp.ok){setCriado(true);setDestino(destinoSeguro(window.location.search));}
      setMsg(resp.ok ? "Cadastro criado. Entre com seu e-mail e senha para confirmar seu contato e continuar." : data.erro || "Erro");
    } catch { setMsg("Serviço indisponível"); }
    finally {setOcupado(false);}
  }
  return <main className="mx-auto max-w-md p-8"><h1 className="text-2xl font-bold">Cadastro de cliente</h1><form className="mt-5 grid gap-3" onSubmit={enviar}><input name="nome" aria-label="Nome" placeholder="Nome completo" required minLength={2} maxLength={160} className="border p-3"/><input name="email" aria-label="E-mail" type="email" placeholder="E-mail" required className="border p-3"/><input name="senha" aria-label="Senha" type="password" placeholder="Senha (12+ caracteres, maiúscula, minúscula, número)" required minLength={12} className="border p-3"/><button disabled={ocupado||criado} className="rounded bg-slate-900 p-3 text-white disabled:opacity-50">Cadastrar</button></form><p role="status" className="mt-4">{msg}</p>{criado && <p className="mt-4"><a className="underline" href={"/wizard/entrar?next="+encodeURIComponent(destino)}>Entrar e continuar</a></p>}</main>;
}
