// Entrada/saída privada por pipe; nenhuma credencial em argv ou diagnósticos.
const fs = require('node:fs');
(async () => {
  let input;
  try {
    input = JSON.parse(fs.readFileSync(0, 'utf8'));
    const u = new URL(input.connectionString);
    const host = 'ep-shiny-glade-b6bdf08p.c-2.sa-east-1.aws.neon.tech';
    if (!['postgres:', 'postgresql:'].includes(u.protocol) || ![host, host.replace('.', '-pooler.')].includes(u.hostname) ||
        decodeURIComponent(u.username) !== 'neondb_owner' || !u.password || u.pathname !== '/neondb' ||
        (u.port && u.port !== '5432') || u.searchParams.get('sslmode') !== 'require') {
      process.stdout.write(JSON.stringify({ok:false,code:'HML_BINDING_INVALID'}));return;
    }
    if (input.dnsResultOrder === 'ipv4first') require('node:dns').setDefaultResultOrder('ipv4first');
    const {neon} = require('@neondatabase/serverless');
    const timeoutMs = Number.isInteger(input.timeoutMs) && input.timeoutMs>=1000 && input.timeoutMs<=70000 ? input.timeoutMs : 70000;
    const sql = neon(input.connectionString, {fetchOptions:{signal:AbortSignal.timeout(timeoutMs)}});
    if (input.mode === 'transaction') {
      const results = await sql.transaction(input.statements.map(s => sql.query(s.sql, s.params || [])), {isolationLevel:'Serializable'});
      process.stdout.write(JSON.stringify({ok:true,rows:results.at(-1) || []}));
    } else if (input.mode === 'query' || input.mode === 'expect_error') {
      const rows = await sql.query(input.sql, input.params || []);
      process.stdout.write(JSON.stringify(input.mode === 'expect_error' ? {ok:false,code:'EXPECTED_REJECTION_MISSING'} : {ok:true,rows}));
    } else process.stdout.write(JSON.stringify({ok:false,code:'MODE_INVALID'}));
  } catch (error) {
    const code = typeof error?.code === 'string' && /^[A-Z0-9_]{3,40}$/.test(error.code) ? error.code : 'NEON_HTTP_FAILURE';
    const safe = value => {
      let text = typeof value === 'string' ? value.slice(0,4000) : '';
      const known = [input?.connectionString];
      try { const u = new URL(input.connectionString); known.push(u.password,decodeURIComponent(u.password)); } catch {}
      for (const secret of known.filter(Boolean).sort((a,b)=>b.length-a.length)) text = text.split(secret).join('[SEGREDO]');
      return text.replace(/postgres(?:ql)?:\/\/[^\s"']+/gi,'[CONEXAO]').replace(/re_[A-Za-z0-9_-]{16,}/g,'[CREDENCIAL]');
    };
    const seen = new Set();
    const causes = [];
    function collect(value, depth=0) {
      if (!value || depth>5 || seen.has(value)) return;
      seen.add(value);
      const entry={};
      for (const field of ['name','code','syscall','hostname','address','port','message']) {
        if (typeof value[field]==='string' || typeof value[field]==='number') entry[field]=safe(String(value[field]));
      }
      if (Object.keys(entry).length) causes.push(entry);
      collect(value.sourceError,depth+1);collect(value.cause,depth+1);
      if (Array.isArray(value.errors)) for (const nested of value.errors.slice(0,8)) collect(nested,depth+1);
    }
    collect(error);
    process.stdout.write(JSON.stringify(input?.mode === 'expect_error' && code === input.expected ? {ok:true,expected:code,rows:[]} : {ok:false,code,error:{message:safe(error?.message),detail:safe(error?.detail),causes}}));
  }
})();
