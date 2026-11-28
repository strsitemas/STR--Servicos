# WC36 — conferência individual no painel STR

Um clique explícito gera uma única ação no documento escolhido. Somente o botão acionado mostra salvamento; outros documentos podem ser conferidos por novos cliques e aguardam sua própria vez. As gravações são serializadas usando a última revisão recebida; cliques duplicados são ignorados. Em falha, ações ainda não enviadas são canceladas e é necessário consultar a ficha. Nenhum reenvio automático de decisões.

Conferências não apagam o motivo da decisão final. Cada documento tem seu próprio campo de pendência e mensagem. A aprovação enumera o que falta, mantendo os requisitos já homologados no WC35. APIs, autenticação, anexos, cifragem, banco e migrações intactos.

Testes novos: fila, duplicação, revisão, falha, pendências e interação de três cenários de painel. TypeScript/build e verificação HTTP do novo Preview; sem SQL, fixtures, envio de e-mail, push ou decisões sobre candidatos reais.

URL: https://str-servicos-hml-6b68f5c62adbf819-str-software.vercel.app/str
