# STR Software | Manual de engenharia e resposta a falhas

**STR Serviços · Wizard Commander · Edição 1.0 · 04/12/2026**

**Estado de referência:** WC48 encerrado em HML; WC49-A inventariado; produção não autorizada. Este manual é uma especificação operacional proposta, baseada no código recuperado e nas evidências de execução. Não substitui a documentação viva nem autoriza mutações remotas.

## 1. Contrato de arquitetura e continuidade

- Repositório: `strsitemas/STR--Servicos`; branch de desenvolvimento: `feat/str-025-modelagem-neon`. Raiz local: `~/Projetos/STR--Servicos`.
- Stack observada no ZIP: Next.js 16.4.6, React 19.3.0, TypeScript 5, Tailwind 4.3.3, @neondatabase/serverless ^1.2.1, Playwright ^1.65.1, Python 3 para orquestração. Confirmar package-lock e runtime real antes de cada mudança relevante. Node 22 é o alvo registrado do Preview; não inferir a versão instalada pela tipagem @types/node.
- Neon: projeto `jolly-bread-07744005`; homologação `br-late-glitter-b60qopbx`; produção `br-hidden-cloud-b663doq8`; banco `neondb`, papel observado `neondb_owner`. IDs identificam ambientes, não substituem autorização. Validar endpoint, branch e host antes de conectar. Usar papel de menor privilégio quando disponível.
- Vercel: projeto `str-servicos-domesticos`, equipe `str-software`. Preservar alias HML e proteção; nunca desabilitar proteção global como solução de conectividade. Stripe Sandbox separado do Live. Chaves e URLs com bypass não entram em Git, relatórios ou argumentos públicos.
- Política comercial vigente: pesquisa/cadastro gratuitos; tomador paga para iniciar contato; AVULSO R$8/7 dias; MENSAL R$25/30 dias; ambos `one_time`, Checkout `payment`; sem experimental, recorrência, split ou comissão. O catálogo e a agenda pública não devem ser bloqueados pelo pagamento. Preservar a continuidade das negociações já iniciadas conforme WC48.25.
- WC014 concede acesso em transação, com idempotência por evento/pagamento e períodos acumulados por conta. WC015 desativou experimental e consolidou política avulsa; HML posteriormente ativou apenas os dois planos. Não alterar WC014/WC015 homologadas para contornar divergências.

## 2. Fonte de verdade e contrato de cada Wizard

Consultar, nesta ordem: autorização atual e regra comercial vigente; `AGENTS.md` e documentação da versão Next instalada; `docs/requisitos/escopo-inicial.md`, `docs/arquitetura/`, `docs/wizard-commander/STATUS*.md`; `tools/str_wizard/package-manifest.json`; `core/state/*.json` e `core/runs/*`; código atual e histórico Git; evidências remotas de leitura. A documentação antiga pode estar superada: registrar decisão explícita, não escolher silenciosamente uma regra contraditória.

Diretório operacional: `~/Projetos/str-servicos-logs/wizard-commander/core/`. Estados relevantes: `wc48-encerramento.json`, `wc48-financeiro-e2e.json`, `wc49-preflight.json`. Encerramento HML: `docs/wizard-commander/STATUS-4.8.26-ENCERRAMENTO-HML.md`. O ZIP anterior ao WC48.25 é histórico, não representa sozinho o HEAD atual.

Cada módulo declara: ID/versão, objetivo, dependências, arquivos e SHA-256, ambiente/identidades, ferramentas e versões, efeitos permitidos (read/local_write/hml_write/prod_write), timeout, critério de sucesso, condição de recuperação, política de retry, rollback e evidências. A nomenclatura de efeitos proposta deve ser adaptada ao Core real; não presumir que prod_write já exista.

Fingerprint: incluir bytes dos insumos relevantes, política/configuração não secreta, versão do executor e runtime, alvo, IDs de deployment e migrações quando aplicáveis. Guardar apenas identificadores de credenciais ou hashes apropriados, nunca os valores. Uma etapa aprovada só pode ser pulada quando os insumos e o contexto continuarem compatíveis.

Fluxo: lock exclusivo compartilhado; preflight sem escrita; registrar intenção; instalar/operar; validar resultado observado; salvar checkpoint atômico; avançar. Estados `running`, `passed`, `failed`, `uncertain`; `blocked` e `skipped` podem ser resultados de relatório, sem mudar silenciosamente o schema do Core. Uma interrupção durante mutação vira `uncertain` até reconciliação. O Core não é sandbox para adapters Python.

## 3. Protocolo de resposta rápida (metas, não promessa)

- 0–2 min: identificar última etapa PASS/201 e primeira falha; registrar comando, run ID, alvo, código HTTP/SQL/exit, timeout e cadeia de causas sanitizada. Classificar leitura, escrita local ou mutação remota. Se houver risco real, manter gates fechados.
- 2–5 min: ler checkpoint, código do ponto de falha e último instalador aprovado. Confirmar se a operação chegou ao destino e se deixou efeito parcial. Comparar alterações entre versões, em vez de reconstruir o Wizard inteiro.
- 5–10 min: testar a menor hipótese reproduzível por leitura ou fixture isolada. Fazer correção mínima, preferindo mecanismo que já funcionou; testar sintaxe e contrato alterado. Se causa não confirmada, registrar hipótese e evidência faltante.
- 10–15 min: executar apenas etapa impactada, revalidar invariantes, gerar relatório e checkpoint. Escalar se não houver evidência suficiente, se a escrita estiver incerta ou se houver risco de dados reais. Não sacrificar segurança para atingir prazo.

Não emitir novo instalador apenas para mudar a mensagem do erro. Não declarar uma causa confirmada sem evidência. Não declarar trabalho realizado antes de gerar o arquivo e verificar sua existência; informar o que foi testado localmente e o que depende do operador.

## 4. Matriz de falhas e respostas imediatas

**Git exit 128 / 409.** Observado: push bloqueado com `extra1357` ativa; troca para `strsitemas` permitiu envio. Investigar `gh auth status`, `git branch --show-current`, `git status --short`, `git log -1 --oneline`, `git rev-list --left-right --count origin/feat/str-025-modelagem-neon...HEAD` e `git ls-remote`. Não imprimir token/URL com credenciais. Corrigir conta somente para este repositório, configurar helper e fazer push normal após validar identidade e ancestralidade. Se commit já existe, não repetir. Nunca force push, reset destrutivo ou pull cego. Confirmar hash remoto e registrar checkpoint.

**Neon CLI indisponível / SQL_READ_FAILURE.** Observado: CLI não alcançou API; REST IPv4 funcionou. WC49-A V1 falhou em metadados; V2 com preload IPv4 obrigatório funcionou nas duas branches. Distinguir API de controle (curl REST) e conexão SQL (driver Node). Para REST usar HTTPS, `curl --ipv4`, connect timeout 10 s, max-time 30 s, até três leituras; passar token por stdin de configuração privada. Para SQL reutilizar preload que restringe `dns.lookup` de hosts Neon a IPv4, com `--dns-result-order=ipv4first --no-network-family-autoselection --require <preload>`. Validar host/endpoint/branch e TLS; jamais desligar TLS. Consultar `current_database()` e metadados em modo read-only. Sucesso da mitigação não prova causa IPv6 original.

**DNS/TCP/TLS/timeout.** Registrar curl 6 (DNS), 7 (conexão), 28 (timeout), 35 (TLS), 52/55/56 (transporte), além de códigos Node como EAI_AGAIN, ETIMEDOUT, ECONNRESET, ENETUNREACH. Retentar apenas leituras e falhas transitórias classificadas; 3 tentativas, pausa crescente de 2/4 s como padrão observado. HTTP 429: respeitar Retry-After quando presente. TLS/identidade inválida: parar e verificar certificados, relógio e host; não usar `-k`. Não repetir POST/DDL cujo efeito é desconhecido.

**Neon sem capacidade.** Observado: 10/10 pelo limite histórico, duas exclusões autorizadas WC007/WC008, depois backup WC015 e 9/10. Inventariar paginação completa, nomes, IDs, descendentes, endpoints, proteção, checkpoint e autorização. Excluir apenas IDs expressamente autorizados e elegíveis; verificar ausência antes de registrar sucesso. Uma vaga estimada não é garantia do plano contratado. Backup deve ter origem correta, estar pronto e ter estratégia de restauração; Git bundle não substitui backup SQL. Nunca excluir homologação ou produção.

**Vercel 401/404/503.** Observado no alias antigo: 401 sem bypass, 404 com bypass; novo Preview: 401 sem bypass, 503 com header e query enquanto gate fechado. Testar as três formas sem registrar URL sensível. 401 sem bypass confirma proteção esperada; 404 com bypass indica rota/artefato ausente ou alvo incorreto, não necessariamente chave inválida. 503 com gate fechado confirma transporte esperado, não assinatura. Publicar Preview novo com gate fechado e só mover alias após Ready e validação. Gate aberto: assinatura inválida deve retornar 400; válida de teste deve retornar 200, conforme contrato observado. Não alterar proteção global. Se segredo aparecer em log, tratar como incidente e rotacionar.

**Stripe preço incompatível / webhook.** Verificar `livemode`, moeda BRL, valor inteiro 800/2500, preço ativo e `one_time`; Checkout `payment`. Preço recorrente antigo não deve ser reutilizado. Buscar preço/endpoint compatível antes de criar; se resposta de escrita incerta, reconciliar identificador e idempotency key. Nunca criar cobrança real para reproduzir falha Sandbox. Segredo de assinatura deve corresponder ao endpoint e deployment, não confundir com chave API ou bypass.

**Reentrega assinada falhou.** Observado: V2 falhou na reentrega, V3 com corpo binário retornou HTTP 200 para os dois planos. Assinar bytes exatos (`timestamp + '.' + raw_body`), enviar sem reserialização ou alteração UTF-8; usar corpo binário, arquivo privado temporário se necessário, e header Stripe-Signature. Reconciliar evento real, Checkout, pagamento PAGO e concessão antes da reentrega. Comparar quantidade de acessos e validade antes/depois; o segundo processamento não pode conceder outro período. Nunca forjar compra real; testar apenas em Sandbox. O sucesso da V3 confirma a correção operacional, não demonstra isoladamente a causa da V2.

**AGENDA / HTTP 422.** Observado: D5 falhou em AGENDA; V2 corrigiu sete janelas com IDs únicos e passou. Verificar schema/validador, IDs, dia, horário, sobreposição, revisão concorrente e titularidade da sessão. Reconciliar se solicitação anterior chegou a ser criada; não duplicar. Criar fixture própria HML, executar navegador, verificar SQL e tela Minhas solicitações; cancelar apenas a solicitação fixture, desativar prestador e revogar sessões. Se cleanup falhar, registrar pendência e retomar exclusivamente limpeza.

**Ctrl+C / processo interrompido.** Observado durante Checkout; não classificar como defeito da aplicação. Preservar intenção e IDs privados, consultar sessão existente no Stripe, verificar pagamento e acesso antes de abrir nova compra. Marcar `uncertain` quando houver efeito não comprovado. Retomar módulo não aprovado; não repetir pagamentos homologados.

**Hash divergente / schema incompleto.** Bloqueio atual WC49: WC007 diverge entre arquivo e registro HML; 13 entradas WC003–015 e 26 tabelas ausentes em produção. Comparar histórico Git, pacote WC41, SQL registrado e DDL real. Diferenciar alteração de bytes/formatação de mudança semântica. Não atualizar hash à força nem reaplicar DDL com base apenas no nome da tabela. Registrar proveniência e criar nova migração corretiva se necessária, com revisão e validação direcionadas.

## 5. Convenções de log, retry e proteção

Códigos internos de log não são necessariamente respostas HTTP. 200 = verificação/skip; 201 = efeito ou etapa comprovada; 401 = autenticação; 403 = autorização; 409 = conflito, estado incerto ou bloqueio; 422 = contrato inválido; 429 = limitação; 500 = falha interna; 503 = indisponibilidade. Registrar separadamente HTTP real, exit do processo e SQLSTATE. Saída do processo proposta: 0 concluído; 2 bloqueado (compatível com Wizards observados); 130 interrupção quando adotado pelo módulo. Não usar HTTP 401 como código de saída shell.

Modelo de evento JSON: `run_id, module, step, attempt, timestamp_utc, environment, effect, status, log_code, http_status, exit_code, sqlstate, cause_codes, duration_ms, fingerprint, evidence_ref, next_action`. Sanitizar antes da gravação. Evitar stderr integral, cabeçalhos Authorization, cookies, credenciais Stripe, DSNs, tokens de bypass e dados pessoais. Usar allowlist de códigos/campos; logs privados com permissões 0600 e diretórios restritos. Não exibir conteúdos de resposta privada.

Orquestração proposta (pseudocódigo, não instalador):
```
with lock_global():
    for etapa in manifesto.ordem_topologica():
        validar_dependencias_e_alvo(etapa)
        if checkpoint_valido(etapa): continue
        reconciliar_intencao_pendente(etapa)
        registrar_intencao_atomica(etapa)
        for tentativa in range(1, 4):
            resultado = executar_com_timeout(etapa)
            if resultado.comprovado:
                validar_invariantes_e_salvar(etapa); break
            if not leitura_transitoria_segura(etapa, resultado):
                bloquear_e_registrar(etapa, resultado)
            aguardar_backoff(tentativa)
        else: bloquear_e_registrar(etapa, resultado)
```
`bloquear_e_registrar` deve interromper a execução (exception/exit). Em shell, `comando || exit 2` finaliza em erro, `&&` encadeia sucesso; em Python usar exceptions e `or`, não `||`. Limitar iterações; recursão não é necessária. Mutação incerta nunca entra automaticamente nesse retry.

## 6. WC49 — Plano de publicação com gates

Estado comprovado em 04/12/2026 pelos logs do operador: WC48 HML encerrado no commit `1caeeacb1ff2`; WC49-A V2 leu HML e produção. Produção ainda não autorizada. O checkpoint WC49-A é inventário completo, não aprovação de release.

B1 — Reconciliação WC007: consultar `git log --follow -- db/migrations/20261128_wc_007_agenda.sql`, histórico de blobs e hashes SHA-256, `tools/str_wizard/wc41-sql.json`, documentação WC41 e registro SQL HML. Comparar definição de agenda, índices, constraints, grants e funções. Se hash histórico não localizado, bloquear e registrar evidência faltante.

B2 — Grafo SQL: WC003–015 faltam no registro de produção. Conferir também WC001, modelagem inicial e lacunas de numeração; não inferir que WC002 exista nem que WC001 esteja aplicada só pelo relatório. Inventariar schemas, colunas/tipos/defaults, PK/FK/unique/checks, índices, funções, triggers, RLS, grants, extensões e dados de referência. Comparar estrutura e semântica, não apenas contagem. Gerar manifesto ordenado com precondições e pós-condições por migração, hash, transacionalidade e rollback. Validar em ambiente isolado representativo de produção antes da janela real, se capacidade permitir; não usar HML aprovada como laboratório destrutivo.

B3 — Segurança: revisar autenticação/autorização por papel e titularidade, confirmação de e-mail, CSRF/origem, limites de corpo e rate limit, segredos, SQL parametrizado, dependências e gates. Separar Sandbox/Live e Preview/Production; configuração produtiva deve ser explícita, negar combinações cruzadas e falhar fechada. Revisar cancelamento/reembolso/disputas e operação de suporte antes de vendas reais; não presumir que WC48 homologou esses fluxos.

B4 — Backup: 9 branches observadas, uma vaga estimada. Confirmar capacidade real e plano de recuperação antes de usar a última vaga. Criar backup de produção somente após autorização específica, verificar origem/estado, registrar ID e ponto de recuperação; definir recuperação de dados posteriores ao backup. Se não houver ambiente seguro para ensaio, bloquear ou obter capacidade adicional; não excluir backup sem autorização.

B5 — Manifesto: fixar commit e artefato, lista de SQL e hashes, baseline, dependências, aprovações, efeitos, plano de rollback, janela operacional, critérios de abortar e monitoramento. Somente leitura na fase B, exceto criação de documentação local. Nenhum deploy, DDL ou Stripe Live por inferência.

C — Migrações produtivas: autorização explícita, backup confirmado, lock e precondições revalidadas. Aplicar uma unidade por vez com registro de hash e transação quando suportada; verificar pós-condições. Se resposta incerta, ler estado antes de qualquer retomada. Não apagar dados nem substituir registro de migrações. Não assumir que reverter código reverte schema.

D — Stripe Live: autorização específica, conta correta, preços avulsos 800/2500 BRL, endpoint produção e segredo próprio. Não copiar fixture, preço ou chave Sandbox. Conferir contrato de webhook, privacidade de logs, política de devolução e conciliação. Qualquer cobrança real de verificação exige autorização e plano de estorno; não a executar por padrão.

E — Publicação: deployment imutável a partir de commit aprovado; proteção e rollback conhecidos; smoke tests de catálogo, login, autorização, SQL e webhook; gate financeiro fechado inicialmente. Abrir gate somente após aprovação operacional explícita. Verificar disponibilidade, erros 5xx, latência, taxa de webhook e divergências entre pagamentos/acessos. Em incidente, fechar gate, preservar eventos e reconciliar; rollback de aplicação se compatível com schema.

F — Encerramento: documentação e commit confirmados; evidências remotas, status de gates, deploy anterior/novo, backup, responsáveis, incidentes e pendências. Só marcar release concluída se critérios aprovados, sem mascarar dívida técnica. HML aprovada não equivale a produção liberada.

## 7. Inventário pendente e critérios de entrega

As 26 tabelas reportadas como ausentes em produção: acessos_pagamentos, acordos_servico, administradores_str, agendas_profissionais, anexos_profissionais, auditoria_aprovacoes, candidaturas_profissionais, clientes, contas, dossies_profissionais, eventos_dossie, limites_requisicoes, orcamentos_servico, pagamentos_eventos, pagamentos_portal, planos_portal, planos_portal_historico, profissionais, profissional_servicos, servicos, sessoes, solicitacoes, solicitacoes_eventos, solicitacoes_servico, tokens_conta, wizard_migrations. Nenhuma divergência ou entrada exclusiva de produção no registro comparado; isso não comprova equivalência completa de schema. O preflight é inventário de metadados, não auditoria integral de dados.

Checklist para entrega de qualquer correção: fonte real consultada; causa confirmada ou hipótese rotulada; menor patch possível; sintaxe e teste dirigido; hashes e dependências; arquivo realmente criado e verificável; comando exato; efeitos e autorizações declarados; retomada e rollback; relatório; nenhum segredo exposto. Não repetir testes anteriores se fingerprint e invariantes continuam válidos. Revalidar os afetados por mudança de contrato, runtime, configuração ou segurança.

## 8. Fontes e limites

Fontes locais consultadas: ZIP STR-SERVICOS-CONTEXTO (AGENTS.md, package.json, CORE-1.0.md, CORE-1.1-HML.md, STATUS-4.1-AGENDA.md, STATUS-4.8.22-ACESSOS.md); instaladores `str_wizard_wc49_preflight_v2.py`, `str_wizard_wc48_encerramento_d5_v2.py` e `str_wizard_wc48_ativacao_e2e_v3.py`; logs do operador nesta conversa referentes a Git, retenção, WC015, Stripe, Preview, D4/D5 e WC49-A. O contexto ZIP é anterior à correção avulsa e foi interpretado junto às evidências posteriores. Nenhuma consulta remota nova, execução de produção ou validação do estado atual foi realizada para elaborar este manual. Metas de triagem, formato de manifesto e plano WC49 são recomendações operacionais, não funcionalidades já implementadas. Não há confirmação ainda da causa da divergência WC007 nem do limite Neon vigente.
