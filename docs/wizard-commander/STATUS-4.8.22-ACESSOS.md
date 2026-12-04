# WC48.22 — concessão inicial (local)
- WC014 preparada; não aplicada. Não modificar WC012/WC013.
- Pagamento inicial confirmado e concessão em transação única; idempotência por evento e pagamento; períodos acumulados por conta; 7/30 dias de 24 horas.
- GET financeiro expõe validade da conta autenticada. O gate existente permanece fechado.
- Pendente: aplicar WC014 com backup HML; testar SQL real, implementar enforcement nas rotas de negócio e renovação/cancelamento/reembolso conforme política; configurar webhook, checkout UI e homologar E2E. Não habilitar gate antes desses passos.
- Não houve deploy ou escrita remota nesta instalação.
