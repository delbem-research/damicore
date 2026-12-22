# Justificativa do Pedido de Registro — DAMICORE Clusterizer 0.3.0

## Aplicações

Identificação de grupos em conjuntos de objetos representados por árvores; análise exploratória de estrutura em dados; associação dos elementos finais a comunidades e interpretação de relações de similaridade. O programa pode ser empregado de forma autônoma ou em processamento integrado por outras ferramentas, sem que a comunicação deste módulo inclua o código-fonte dos demais componentes DAMICORE.

## Soluções comparáveis

A biblioteca python-igraph disponibiliza a rotina FastGreedy utilizada pelo próprio Clusterizer; ela é uma dependência tecnológica, não uma implementação concorrente independente do mesmo algoritmo. O diferencial do módulo é adaptar a saída de árvores DAMICORE, construir pesos, projetar comunidades sobre folhas e serializar os grupos. O scikit-learn oferece outros métodos de clustering com finalidade relacionada.

Referências públicas para conferência funcional:
- python-igraph — community_fastgreedy: https://python.igraph.org/en/latest/api/igraph.community.html
- AgglomerativeClustering: https://scikit-learn.org/stable/modules/generated/sklearn.cluster.AgglomerativeClustering.html

## Potencial de utilização ou comercialização

A utilização potencial inclui pesquisa exploratória, ferramentas de análise de dados e integração com produtos que já gerem árvores. O pacote é distribuído publicamente e não há comprovação disponível de demanda comercial, clientes ou receita.

O software é publicado como pacote Python sob licença Apache-2.0. O uso comercial e eventuais serviços de integração, manutenção ou suporte dependem de decisões dos responsáveis e da análise institucional; não há estimativa de faturamento ou participação de mercado sustentada pelo código-fonte.

## Fundamentação do pedido

O registro identifica a expressão em código da etapa de agrupamento da versão 0.3.0: contratos de árvore, pesos, uso do FastGreedy, projeção das comunidades para folhas e geração de resultados. O algoritmo FastGreedy é preexistente e executado pela biblioteca igraph; não se reivindica sua autoria.

O pedido busca individualizar a versão e o conjunto de arquivos-fonte a serem examinados pela USP e, quando pertinente, documentados para o INPI. A utilização de bibliotecas externas e métodos científicos conhecidos é reconhecida; o registro não implica reivindicação de exclusividade sobre esses métodos. A autoria, o financiamento e a titularidade devem ser confirmados junto aos criadores e à AUSPIN.
