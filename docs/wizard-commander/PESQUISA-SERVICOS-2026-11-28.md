# Pesquisa de serviços domésticos e regiões — Agência STR
Consulta: 28/11/2026. Recorte: Brasil; aplicação inicial ao eixo Salto–Itu–Indaiatuba.

## Decisão comercial
Começar pela limpeza residencial/diarista. Completar o catálogo com oito categorias descritas abaixo, preservando os IDs, descrições, vínculos e ativações já existentes. A ordem é uma decisão comercial da STR, não um ranking estatístico dos oito serviços.

| Categoria para cadastrar | Termos relacionados na pesquisa | Descrição de escopo |
|---|---|---|
| Limpeza residencial | diarista, faxineira, limpeza padrão | Manutenção de casas e apartamentos. |
| Faxina completa | faxina pesada, limpeza pesada | Limpeza detalhada de áreas acessíveis. |
| Passadoria | passadeira, passar roupas | Passar e organizar peças no domicílio. |
| Organização doméstica | personal organizer, organização residencial | Organização de armários e ambientes. |
| Limpeza pré-mudança | limpeza antes da mudança | Limpeza do imóvel vazio. |
| Limpeza pós-obra | limpeza após reforma | Poeira e resíduos leves; sem entulho. |
| Lavagem de roupas | lavadeira, lavar roupas | Lavagem com equipamentos do domicílio. |
| Preparo de refeições | cozinheira em domicílio, cozinha do dia a dia | Refeições domésticas com cardápio combinado. |

As descrições completas e o enquadramento de evidência estão em tools/str_wizard/wc34-catalogo.json. Os sinônimos auxiliam a conciliação do cadastro e o planejamento de conteúdo; não implantam um motor de busca ou SEO automaticamente.

## O que está medido
**Pedidos reais numa plataforma.** O relatório original GetNinjas do 3º trimestre de 2026 usa dados internos e compara cinco capitais. A posição de diarista no ranking geral de cada cidade é: Brasília 1º; Belo Horizonte e Curitiba 2º; Rio de Janeiro 6º; São Paulo 7º. Isso demonstra relevância da categoria, mas não ordena o volume de diaristas entre cidades.

O comunicado sobre o 1º trimestre de 2025 atribui a diaristas 50,07% da categoria doméstica da plataforma. Nele, São Paulo, Rio e BH respondem por 18,36%, 5,23% e 3,83% dos pedidos de diaristas, respectivamente. São recortes históricos de uma empresa, não percentuais do mercado brasileiro.

**Buscas na internet.** A página Loqal consultada estima, por mês, “faxineira” em 18,1 mil e “diarista” em 14,8 mil buscas. O mesmo retrato apresenta SP, MG e RJ como os maiores estados por volume estimado. É uma estimativa privada, sem auditoria STR da base de origem; não mede pessoas únicas, contratação ou receita. As páginas agregadas e mensais têm recortes diferentes: não misturar média com outubro/2026.

**Interesse relativo.** O Google explica que o mapa do Trends é normalizado pelo total de pesquisas da região. Um índice maior não significa mais pedidos absolutos. Não foi realizada extração própria do Google Ads nem de séries do Trends nesta pesquisa.

**Oferta comercial.** Parafuzo identifica limpeza padrão como modalidade mais pedida em seu catálogo e oferece limpeza pesada, passadoria, pós-obra e pré-mudança. A presença dessas modalidades comprova oferta, não a ordem de procura entre elas. O catálogo Mary Help acrescenta organização, lavagem de roupas e cozinha. Por isso, as três últimas entram como complementos do catálogo, sem alegação de liderança estatística.

“Lavanderia” inclui estabelecimentos e entregas de roupas: seu volume não deve ser atribuído automaticamente à lavagem no domicílio. Termos de ocupação também podem incluir pessoas procurando emprego.

## Limite do catálogo inicial
Este lote não é uma lista exaustiva de tudo o que as famílias buscam. Babá, cuidados de pessoas, higienização de estofados, jardinagem, piscina e reparos residenciais são frentes adjacentes. A oferta de parte delas aparece nos catálogos consultados, mas sua ausência deste lote não significa menor procura. Elas devem receber escopo, especialização e triagem próprios antes de ampliar a oferta STR. Não foi atribuída a elas uma posição nacional com base em termos genéricos de emprego ou estabelecimento.

## Regiões: onde atuar
**Referência nacional:** São Paulo é a principal hipótese de foco comercial da STR pela evidência disponível de pedidos e buscas, com Rio e BH como mercados relevantes. O relatório 3T26 também inclui Brasília e Curitiba. Isso não fundamenta abrir atendimento nacional.

**Piloto recomendado:** Salto, Itu e Indaiatuba, considerando a base operacional do projeto. Não foi localizada uma série pública comparável de pedidos ou buscas municipais que permita afirmar que uma das três lidera a demanda.

| Município | População no Censo 2022 | Uso do dado |
|---|---:|---|
| Salto | 134.319 | Dimensionamento demográfico; base operacional. |
| Itu | 168.240 | Dimensionamento demográfico; mercado adjacente. |
| Indaiatuba | 255.748 | Maior população entre as três; hipótese de potencial a testar. |

Fonte: IBGE. Total calculado: 558.307 habitantes. Não são clientes, domicílios contratantes ou estimativa de conversão. População, PIB municipal e quantidade de prestadores não substituem medição de demanda.

Listagens locais mostram concorrência e prestadores que atendem mais de uma cidade. Não se deve contar cada listagem como profissional exclusivo do município ou como cliente disponível. Campinas, Sorocaba e Jundiaí ficam como possibilidades de expansão, condicionadas à oferta real de profissionais e à operação.

Nenhuma região é gravada como “atendida” pelo cadastro deste módulo. A cobertura efetiva e a busca por cidade continuam dependentes de implementação e confirmação operacional.

## Como validar a oportunidade na STR
Quando solicitação e aceite estiverem implementados, acompanhar por cidade e serviço: visitantes interessados, cadastros concluídos, pedidos válidos, profissionais disponíveis, aceites, cancelamentos, distância de atendimento e margem. Só então ordenar regiões por demanda própria e viabilidade. Não transformar cliques ou cadastros em contratos contabilizados.

## Cadastro automático desta entrega
- Apenas Neon homologação já aprovado; produção excluída.
- Lê o catálogo inteiro e salva um retrato anterior no relatório.
- Concilia acentos e nomes equivalentes sem renomear categorias antigas.
- Mantém IDs, descrições, ativo/inativo e vínculos existentes. Não mescla nem apaga categorias.
- Cria apenas categorias ausentes, numa transação com bloqueio e conferência do retrato anterior.
- Se houver resultados incertos, consulta o estado antes de repetir uma escrita.
- Verifica o catálogo público no Preview existente, sem novo deploy ou repetição dos E2E aprovados.
- Não fixa preços, não cria profissionais e não afirma disponibilidade imediata.
- Registra documentação, commit, tag e backup Git locais.

## Fontes
Acessadas em 28/11/2026:
1. [Índice GetNinjas 3T26 — relatório original](https://drive.google.com/file/d/1mkKNTa3nq1mud1LvL2EOwdKWU9PZjx_2/view), arquivo disponibilizado em outubro/2026; conteúdo integral lido pelo conector Drive.
2. [Página oficial dos relatórios GetNinjas 2026](https://blog.getninjas.com.br/indice-getninjas-de-servicos-2026/), atualizada em 07/10/2026.
3. [Comunicado GetNinjas republicado pelo Jornal do Brás](https://jornaldobras.com.br/noticia/69690/diaristas-estao-entre-os-servicos-mais-solicitados-no-app-getninjas), 20/05/2025.
4. [Loqal — diarista e estimativa privada de procura](https://loqal.com.br/servicos/diarista).
5. [Google Trends — interpretação por região](https://support.google.com/trends/answer/4355212?hl=pt-br).
6. [Parafuzo — catálogo de serviços](https://parafuzo.com/servicos/).
7. [Mary Help — cozinha e catálogo de modalidades](https://www.maryhelp.com.br/servico/cozinheira).
8. IBGE: [Salto](https://www.ibge.gov.br/cidades-e-estados/sp/salto.html), [Itu](https://www.ibge.gov.br/cidades-e-estados/sp/itu.html) e [Indaiatuba](https://www.ibge.gov.br/cidades-e-estados/sp/indaiatuba.html). Dados censitários também encontrados nas páginas oficiais indexadas e em documentos públicos municipais.
9. Contexto concorrencial, sem medir demanda: Loqal [Salto](https://loqal.com.br/servicos/diarista/sp/salto), [Itu](https://loqal.com.br/servicos/diarista/sp/itu) e [Indaiatuba](https://loqal.com.br/servicos/diarista/sp/indaiatuba).
