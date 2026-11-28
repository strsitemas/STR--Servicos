# WC37 — confirmação consultada após falha

Em resposta de gravação recusada ou perdida, a interface faz somente uma consulta GET para verificar a persistência. Ações aguardando são canceladas. Se a consulta responde, um novo clique explícito pode ser feito; se a leitura falha, permanece necessário recarregar a ficha. Erros aparecem no documento, com opção de recarregar. Downloads usam fetch sem cache e aguardam a resposta antes de permitir a conferência. Nenhum arquivo é marcado automaticamente por baixar. Um clique explícito gera uma única ação no documento escolhido. Somente o botão acionado mostra salvamento; outros documentos podem ser conferidos por novos cliques e aguardam sua própria vez. As gravações são serializadas usando a última revisão recebida; cliques duplicados são ignorados. Em falha, ações ainda não enviadas são canceladas e é necessário consultar a ficha. Nenhum reenvio automático de decisões.

Conferências não apagam o motivo da decisão final. Cada documento tem seu próprio campo de pendência e mensagem. A aprovação enumera o que falta, mantendo os requisitos já homologados no WC35. APIs, autenticação, anexos, cifragem, banco e migrações intactos.

Testes novos: fila, duplicação, revisão, falha, pendências e interação de três cenários de painel. TypeScript/build e verificação HTTP do novo Preview; sem SQL, fixtures, envio de e-mail, push ou decisões sobre candidatos reais.

URL: https://str-servicos-hml-6b68f5c62adbf819-str-software.vercel.app/str
