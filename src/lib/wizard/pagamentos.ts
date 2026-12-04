import {createHmac,timingSafeEqual} from 'node:crypto';
export function configuracaoStripe(){
 const key=process.env.STRIPE_SECRET_KEY, secret=process.env.STRIPE_WEBHOOK_SECRET, base=process.env.STR_PUBLIC_BASE_URL;
 if(process.env.VERCEL_ENV!=='preview'||process.env.STR_PAYMENTS_ENABLED!=='true'||!key?.startsWith('sk_test_')||!secret?.startsWith('whsec_')||!base)return null;
 const url=new URL(base);if(url.protocol!=='https:'||url.username||url.password||url.pathname!=='/'||url.search||url.hash)return null;
 return {key,secret,base:url.origin};
}
export async function stripe(path:string,key:string,body?:URLSearchParams,idempotency?:string){
 const headers:Record<string,string>={Authorization:`Bearer ${key}`};
 if(body)headers['Content-Type']='application/x-www-form-urlencoded';
 if(idempotency)headers['Idempotency-Key']=idempotency;
 const res=await fetch('https://api.stripe.com/v1/'+path,{method:body?'POST':'GET',headers,body,cache:'no-store',signal:AbortSignal.timeout(15000)});
 if(!res.ok)throw new Error('Stripe indisponível');return await res.json();
}
export function assinatura(raw:string,header:string,secret:string,now=Math.floor(Date.now()/1000)){
 const parts=header.split(',').map(s=>s.split('='));const timestamps=parts.filter(p=>p[0]==='t');
 if(timestamps.length!==1||!/^\d+$/.test(timestamps[0][1]??''))return false;
 const ts=Number(timestamps[0][1]);if(!Number.isSafeInteger(ts)||Math.abs(now-ts)>300)return false;
 const digest=createHmac('sha256',secret).update(`${ts}.${raw}`).digest();
 return parts.some(([k,v])=>k==='v1'&&/^[a-f0-9]{64}$/.test(v??'')&&timingSafeEqual(digest,Buffer.from(v,'hex')));
}
