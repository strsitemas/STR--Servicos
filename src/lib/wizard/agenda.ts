export type Janela={id:number;dia:number;inicio:string;fim:string};
export type Agenda={revisao:number;janelas:Janela[];bloqueios:string[];pausa:boolean};
export const vazia=():Agenda=>({revisao:0,janelas:[],bloqueios:[],pausa:false});
export function validar(v:unknown):Agenda|null{
 if(!v||typeof v!=="object")return null;const a=v as Agenda;
 if(!Number.isSafeInteger(a.revisao)||a.revisao<0||a.revisao>=2147483647||typeof a.pausa!=="boolean"||!Array.isArray(a.janelas)||a.janelas.length>56||!Array.isArray(a.bloqueios)||a.bloqueios.length>366)return null;
 const hora=/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/;const ids=new Set<number>();const janelas:Janela[]=[];
 for(const j of a.janelas){if(!j||!Number.isSafeInteger(j.id)||j.id<1||ids.has(j.id)||!Number.isInteger(j.dia)||j.dia<0||j.dia>6||typeof j.inicio!=="string"||typeof j.fim!=="string"||!hora.test(j.inicio)||!hora.test(j.fim)||j.inicio>=j.fim||janelas.some(x=>x.dia===j.dia&&x.inicio<j.fim&&x.fim>j.inicio))return null;ids.add(j.id);janelas.push({id:j.id,dia:j.dia,inicio:j.inicio,fim:j.fim});}
 for(const d of a.bloqueios){if(typeof d!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(d))return null;const t=new Date(d+"T12:00:00Z");if(!Number.isFinite(t.getTime())||t.toISOString().slice(0,10)!==d)return null;}
 return {revisao:a.revisao,janelas,bloqueios:[...new Set(a.bloqueios)].sort(),pausa:a.pausa};
}
