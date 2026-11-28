"use client";
import {useRef,useState} from 'react';
export default function BotaoSair({admin=false,disabled=false}:{admin?:boolean;disabled?:boolean}){
 const lock=useRef(false);const [ocupado,setOcupado]=useState(false),[erro,setErro]=useState('');
 async function sair(){
  if(lock.current||disabled)return;lock.current=true;setOcupado(true);setErro('');
  try{const r=await fetch('/api/wizard/sair',{method:'POST',credentials:'same-origin',cache:'no-store',signal:AbortSignal.timeout(15000)});
   if(!r.ok)throw Error('Logout recusado');
   window.location.replace(admin?'/wizard/entrar?next=/str':'/wizard/entrar');
  }catch{setErro('Não foi possível confirmar o encerramento da sessão. Tente novamente.');lock.current=false;setOcupado(false);}
 }
 return <div className="my-3 flex flex-wrap items-center justify-end gap-2"><button type="button" disabled={disabled||ocupado} onClick={()=>void sair()} className="rounded-lg border border-slate-400 bg-white px-4 py-2 font-semibold text-slate-900 disabled:opacity-50">{ocupado?'Saindo…':'Sair'}</button>{erro&&<p role="alert" className="text-sm text-red-700">{erro}</p>}</div>;
}
