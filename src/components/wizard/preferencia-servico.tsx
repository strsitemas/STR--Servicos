"use client";
import {useState} from "react";
export default function PreferenciaServico(){
 const [data,setData]=useState("");const [hora,setHora]=useState("");const [conferido,setConferido]=useState(false);
 const hoje=new Date();const min=`${hoje.getFullYear()}-${String(hoje.getMonth()+1).padStart(2,"0")}-${String(hoje.getDate()).padStart(2,"0")}`;
 return <form className="mt-4 grid gap-3" onSubmit={e=>{e.preventDefault();if(data>=min&&hora)setConferido(true);}}>
 <h3 className="font-bold">Preferência de atendimento</h3><p>Informe quando gostaria de receber o serviço. A disponibilidade ainda não é consultada.</p>
 <label>Data preferida<input className="block rounded border p-2" type="date" required min={min} value={data} onChange={e=>{setData(e.target.value);setConferido(false);}}/></label>
 <label>Horário preferido<input className="block rounded border p-2" type="time" required value={hora} onChange={e=>{setHora(e.target.value);setConferido(false);}}/></label>
 <button type="submit" className="rounded border p-3">Conferir preferência</button>
 {conferido&&<p role="status">Preferência informada: {data.split('-').reverse().join('/')} às {hora}. Não salva, sem reserva ou contratação.</p>}
 </form>;
}
