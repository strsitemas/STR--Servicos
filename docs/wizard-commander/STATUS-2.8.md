# STR Serviços — fechamento da autenticação e continuidade

## Evidências aprovadas

- WC-2.2: interfaces locais e testes específicos aprovados.
- WC-2.4: Preview publicado e confirmado Ready.
- WC-2.5: alias HML, URL base e novas rotas HTTP aprovados.
- WC-2.6: e-mail técnico recebido pelo usuário, gates ativos somente no Preview isolado e antiabuso real 429 aprovado.
- WC-2.7: confirmação e recuperação reais nas APIs, hashes, finalidade, neutralidade, uso único, expiração, senha anterior recusada, nova aceita e sessão anterior revogada. Fixture removida.

URL de homologação: https://str-servicos-hml-6b68f5c62adbf819-str-software.vercel.app

## Próxima entrega funcional

Vincular contas às entidades clientes/profissionais, conforme docs/requisitos/escopo-inicial.md e modelagem existente. A candidatura profissional não substitui a triagem e a aprovação administrativa. Reutilizar autenticação e controles já homologados; testar apenas o vínculo, autorização e comportamentos afetados.

## Limites

API real e envio validados; não confundir com novo E2E de navegador em ambiente remoto. Produção, migrações e dados de outras contas preservados. WC-2.8 registra commit local; push é uma etapa separada.
