# Memorial Descritivo — DAMICORE Clusterizer 0.3.0

## Introdução

### Conceito

O DAMICORE Clusterizer é uma biblioteca Python que identifica grupos de objetos a partir de uma árvore de relacionamento previamente construída. Trata a árvore como um grafo ponderado, aplica a detecção de comunidades FastGreedy e projeta as comunidades encontradas sobre as folhas, que representam os objetos. A numeração dos grupos é reprodutível e depende apenas da árvore.

### Estrutura

O programa é a quarta das quatro etapas do método DAMICORE — materialização de objetos, matriz de Distância Normalizada por Compressão (NCD), árvore Neighbor Joining e agrupamento FastGreedy — e é distribuído como pacote independente (`damicore-clusterizer`). Não importa as demais etapas: lê o artefato versionado `tree.json` e produz as associações entre objetos e grupos. Suas dependências de execução são `igraph` e `pydantic`.

### Histórico

A metodologia DAMICORE foi introduzida por Sanches, Cardoso e Delbem (2011), que combinaram NCD, Neighbor Joining e detecção de comunidades para agrupar núcleos de software (ReConFig 2011, doi:10.1109/ReConFig.2011.51). O algoritmo FastGreedy de maximização gulosa de modularidade foi proposto por Clauset, Newman e Moore (2004) e é executado pela biblioteca igraph. A presente implementação reconstrói a sequência DAMICORE como bibliotecas Python independentes, publicadas nas versões 0.1.0 (agosto de 2026), 0.2.0 (agosto de 2026) e 0.3.0 (setembro de 2026). Neste módulo, a versão 0.1.0 introduziu o agrupamento FastGreedy das folhas; a 0.2.0 documentou a interface pública e removeu a dependência desnecessária de NumPy; a 0.3.0 tipou os atributos públicos dos erros, sem alteração algorítmica.

**Identificação técnica:** versão 0.3.0 (`v0.3.0`), commit `4980c1737ad458347aafb2d052d25518d0690bf2`. Fonte: repositório DAMICORE, diretório `packages/damicore_clusterizer`.

## Desenvolvimento

### Estrutura da implementação

| Arquivo | Responsabilidade |
|---|---|
| `api.py` | Função pública; coordena leitura, detecção de comunidades, projeção e escrita |
| `tree_graph.py` | Validação de `tree.json`, conversão em grafo não enraizado e cálculo dos pesos das arestas |
| `fastgreedy.py` | Chamada ao FastGreedy da biblioteca igraph e extração das comunidades e da modularidade |
| `artifacts.py` | Escrita e verificação de `membership.csv` e `clusters.json` |
| `models.py` | `ClusterResult`, resultado estruturado |
| `config.py` | `ClusterConfig`, número opcional de grupos |
| `errors.py` | `ClusterizerError`, com código estável por categoria de falha |

### Interfaces

A interface pública é exportada por `damicore_clusterizer`:

- `cluster_tree(tree_path, output_dir, *, config=None) -> ClusterResult`: lê a árvore produzida pelo DAMICORE Tree Builder e grava os grupos.
- Configuração: `ClusterConfig(num_clusters=None)`; sem valor, o corte do dendrograma maximiza a modularidade; com valor, impõe o número de comunidades.
- Resultado: `ClusterResult` (caminhos de `membership.csv` e `clusters.json`, número de comunidades, número de grupos com objetos, modularidade, tempo).
- Falhas: `ClusterizerError`, com código estável, mensagem e contexto limitado.

### Funções e processamento

- **Validação e grafo:** a árvore deve ter identificadores únicos, raiz interna com exatamente dois filhos, ao menos duas folhas rotuladas, comprimentos finitos e ser conexa com n − 1 arestas. A raiz é removida e seus dois ramos são unidos em uma única aresta, o que produz o grafo não enraizado.
- **Pesos das arestas:** ramos mais curtos unem objetos mais próximos, por isso o peso parte do inverso do comprimento. Os inversos são deslocados e escalados pelo desvio-padrão, de modo que o menor peso seja exatamente 1 e o resultado não mude com a escala dos comprimentos. Um ramo negativo torna-se a aresta mais fraca; comprimentos nulos ou cujo inverso não é finito são recusados, e não corrigidos.
- **Detecção de comunidades:** o FastGreedy opera sobre todos os nós, internos e folhas. Somente as folhas compõem a saída, de modo que uma comunidade formada apenas por nós internos não gera grupo.
- **Numeração reprodutível:** os grupos são numerados pela ordem dos identificadores de seus objetos, e não pela ordem interna da biblioteca de grafos. A gravação é verificada; em caso de falha, nenhum artefato parcial permanece.

### Saídas e integração

`membership.csv` (colunas `object_id`, `label`, `cluster`, uma linha por objeto) e `clusters.json` (esquema versionado com cada grupo, seus identificadores e rótulos). São o resultado final do método DAMICORE.

### Aplicações

O módulo particiona em grupos os objetos de qualquer árvore de relacionamento com comprimentos de ramo, por exemplo para descobrir famílias de documentos, programas ou registros semelhantes, ou para comparar os grupos encontrados com uma classificação conhecida. O número de grupos pode ser determinado pela modularidade ou fixado pelo usuário. Pode ser usado isoladamente, sobre qualquer árvore no esquema `tree.json` documentado.

### Trechos representativos do código-fonte

Conversão dos comprimentos de ramo em pesos positivos (`tree_graph.py`, corpo de `_edge_weights`):

```python
    reciprocals: list[float] = []
    for length in lengths:
        if length == 0.0:
            raise ClusterizerError(
                "Branch length is zero and has no reciprocal weight",
                code="tree_format_error",
            )
        value = 1.0 / length
        if not math.isfinite(value):
            raise ClusterizerError(
                "Branch length is too small to carry a finite weight",
                code="tree_format_error",
            )
        reciprocals.append(value)

    mean = sum(reciprocals) / len(reciprocals)
    deviation = math.sqrt(sum((value - mean) ** 2 for value in reciprocals) / len(reciprocals))
    if deviation == 0.0:
        # Every branch has the same length, so the reciprocals carry no ordering to spread.
        return [1.0] * len(reciprocals)
    lowest = min(reciprocals)
    return [1.0 + (value - lowest) / deviation for value in reciprocals]
```

Detecção de comunidades FastGreedy (`fastgreedy.py`):

```python
def fastgreedy_membership(
    graph: ig.Graph,
    num_clusters: int | None,
) -> tuple[list[int], int, float]:
    dendrogram = graph.community_fastgreedy(weights="weight")
    clustering: Any = (
        dendrogram.as_clustering()
        if num_clusters is None
        else dendrogram.as_clustering(n=num_clusters)
    )
    return (
        [int(value) for value in clustering.membership],
        len(clustering),
        float(clustering.modularity),
    )
```

## Conclusão

O DAMICORE Clusterizer implementa a detecção de comunidades e a atribuição reprodutível de grupos a objetos representados em árvores. Seus diferenciais são a regra explícita e invariante à escala de conversão de comprimentos em pesos, o tratamento declarado de ramos negativos, a validação estrita da árvore e a numeração de grupos independente da biblioteca de grafos. Pode ser utilizado de forma independente por interfaces Python. A versão descrita é distribuída sob licença Apache-2.0.
