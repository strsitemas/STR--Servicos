export type Periodo={data:string;inicio:string;fim:string};
export type Acao='aceitar'|'recusar'|'contrapropor'|'confirmar'|'cancelar';
export type Estado='PENDENTE'|'CONTRAPROPOSTA'|'ACEITA'|'RECUSADA'|'CANCELADA';
export const uuid=(v:unknown):v is string=>typeof v==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(v);
export function periodo(v:Record<string,unknown>):Periodo|null{
 const {data,inicio,fim}=v;const hora=/^(?:[01]\d|2[0-3]):[0-5]\d$/;
 if(typeof data!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(data)||typeof inicio!=='string'||typeof fim!=='string'||!hora.test(inicio)||!hora.test(fim)||inicio>=fim)return null;
 const dt=new Date(data+'T12:00:00Z');if(!Number.isFinite(dt.getTime())||dt.toISOString().slice(0,10)!==data)return null;
 return {data,inicio,fim};
}
export function texto(v:unknown,min:number,max:number):string|null{if(typeof v!=='string')return null;const s=v.trim();return s.length>=min&&s.length<=max&&!/\u0000/.test(s)?s:null;}
export function acoes(papel:'CLIENTE'|'PROFISSIONAL',estado:Estado):Acao[]{
 if(estado==='PENDENTE')return papel==='PROFISSIONAL'?['aceitar','recusar','contrapropor','cancelar']:['cancelar'];
 if(estado==='CONTRAPROPOSTA')return papel==='CLIENTE'?['confirmar','recusar','cancelar']:['cancelar'];
 if(estado==='ACEITA')return ['cancelar'];return [];
}
export type Janela={inicio:string;fim:string};
export function subtrairOcupados(janelas:Janela[],ocupados:Janela[]):Janela[]{
 let livres=janelas.map(x=>({...x}));
 for(const o of ocupados){if(o.inicio>=o.fim)continue;livres=livres.flatMap(j=>{if(o.fim<=j.inicio||o.inicio>=j.fim)return [j];const partes:Janela[]=[];if(j.inicio<o.inicio)partes.push({inicio:j.inicio,fim:o.inicio});if(o.fim<j.fim)partes.push({inicio:o.fim,fim:j.fim});return partes;});}
 return livres.sort((a,b)=>a.inicio.localeCompare(b.inicio));
}
