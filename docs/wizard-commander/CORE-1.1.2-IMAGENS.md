# Núcleo 1.1.2 — arquivos binários no fechamento

A comparação posterior ao commit usa IDs de blob do Git (hash-object sem filtros / rev-parse). Não decodifica o conteúdo como UTF-8: imagens e fontes podem ser conferidas e a execução pode ser retomada sem outro commit. Arquivos ausentes, simbólicos ou divergentes bloqueiam o fechamento.

Uma verificação própria cobre commit de PNG binário, repetição idempotente e bloqueio após alteração. As regras de negócio e homologações WC32 são preservadas.
