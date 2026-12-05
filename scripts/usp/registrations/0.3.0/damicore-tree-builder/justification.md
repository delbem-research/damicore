# Justificativa do Pedido de Registro — DAMICORE Tree Builder 0.3.0

## Aplicações

Análise de relações entre objetos a partir de matrizes de distâncias; visualização hierárquica de similaridade; etapas de exploração de dados e filogenia computacional. O programa pode ser empregado de forma autônoma ou em processamento integrado por outras ferramentas, sem que a comunicação deste módulo inclua o código-fonte dos demais componentes DAMICORE.

## Soluções comparáveis

O módulo Bio.Phylo do Biopython fornece construtores de árvores, incluindo Neighbor Joining. O Tree Builder é direcionado aos artefatos de distância DAMICORE e incorpora regras explícitas de desempate, armazenamento intermediário por memória mapeada e exportação estruturada em JSON e Newick. Não há benchmark comprovando superioridade.

Referências públicas para conferência funcional:
- Bio.Phylo DistanceTreeConstructor.nj: https://biopython.org/wiki/Phylo

## Potencial de utilização ou comercialização

O software pode ser integrado a rotinas acadêmicas ou de desenvolvimento que utilizem matrizes de distâncias para produzir representações arbóreas. Há disponibilidade pública como pacote Python; não foram identificados estudos de demanda, números de clientes ou vendas.

O software é publicado como pacote Python sob licença Apache-2.0. O uso comercial e eventuais serviços de integração, manutenção ou suporte dependem de decisões dos responsáveis e da análise institucional; não há estimativa de faturamento ou participação de mercado sustentada pelo código-fonte.

## Fundamentação do pedido

O registro delimita o código-fonte do construtor determinístico de árvores da versão 0.3.0, inclusive leitura e validação da matriz, política de empates, modelos e serialização. O algoritmo Neighbor Joining e o formato Newick são técnicas preexistentes, não reivindicadas como exclusivas.

O pedido busca individualizar a versão e o conjunto de arquivos-fonte a serem examinados pela USP e, quando pertinente, documentados para o INPI. A utilização de bibliotecas externas e métodos científicos conhecidos é reconhecida; o registro não implica reivindicação de exclusividade sobre esses métodos. A autoria, o financiamento e a titularidade devem ser confirmados junto aos criadores e à AUSPIN.
