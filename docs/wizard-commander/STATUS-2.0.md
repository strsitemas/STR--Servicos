# STR Wizard Commander 2.0 — WC-M03B

## Código produzido (localmente)
- Tabela `str_servicos.limites_requisicoes` para rate limiting distribuído por janelas de 15 minutos.
- Contadores por IP e identificador, usando HMAC-SHA256; nenhum IP/email em claro na tabela.
- Gate `STR_RATE_LIMIT_ENABLED=true` e segredo servidor `STR_RATE_LIMIT_SECRET` de 32+ caracteres.
- Rotas de cadastro, login, pedido de confirmação e pedido de recuperação integradas.
- Respostas 429 para limite excedido; 503 se proteção ligada, mas indisponível.
- Gatilho de e-mail permanece fechado sem antiabuso, provedor e URL HTTPS configurados.

## Não habilitado remotamente
- Migration WC-004 NÃO aplicada; WC-003 também pendente.
- STR_RATE_LIMIT_ENABLED **NÃO configurada** nesta execução.
- Nenhum deploy ou envio real de e-mails executado.
- O cabeçalho IP confiável precisa ser homologado na borda do Preview antes da ativação.
- O funcionamento real sob concorrência deve ser homologado em HML antes de liberar tráfego.
- Sem limpeza automática de contadores: definir política de expurgo e retenção antes de produção.
- Envio de e-mail, páginas e confirmação/redefinição ainda pendentes de E2E específico.

## Segurança
- Nenhuma alteração em produção ou migração remota.
- Gate desligado para preservar o fluxo de login previamente homologado.
- Manter os controles de identidade por conta e antiabuso ativo antes de habilitar e-mail.
