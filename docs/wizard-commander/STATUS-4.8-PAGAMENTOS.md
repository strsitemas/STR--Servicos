# WC48 — Pagamentos (implementação local)
- Stripe REST API, preços BRL conferidos com catálogo, Checkout avulso/mensal, sessão autorizada, idempotência, webhook assinado e histórico por conta.
- Gate fechado por padrão: Preview + STR_PAYMENTS_ENABLED=true + chave sk_test_ + webhook secret. Sem cobrança em produção.
- WC-012 preparada, não aplicada. Sem deploy, ativação de plano, renovação, cancelamento, split ou interface de compra. Homologação pendente.
- Não considerar WC48 concluído até validar migration, webhook real, checkout Sandbox e regras comerciais.
