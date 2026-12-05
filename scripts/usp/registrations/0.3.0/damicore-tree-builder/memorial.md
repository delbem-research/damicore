# Memorial Descritivo — DAMICORE Tree Builder 0.3.0

## Introdução

### Conceito

O DAMICORE Tree Builder é uma biblioteca Python que constrói árvores de relacionamento a partir de matrizes de distâncias entre objetos. Implementa o algoritmo Neighbor Joining com regra determinística de desempate, de modo que a mesma matriz produz sempre a mesma árvore, em qualquer plataforma. As folhas representam os objetos, e os comprimentos dos ramos representam as distâncias relativas entre eles.

### Estrutura

O programa é a terceira das quatro etapas do método DAMICORE — materialização de objetos, matriz de Distância Normalizada por Compressão (NCD), árvore Neighbor Joining e agrupamento FastGreedy — e é distribuído como pacote independente (`damicore-tree-builder`). Não importa as demais etapas: lê uma matriz NumPy e seus rótulos e produz a árvore em formato JSON e Newick. Suas dependências de execução são `numpy` e `pydantic`.

### Histórico

A metodologia DAMICORE foi introduzida por Sanches, Cardoso e Delbem (2011), que combinaram NCD, Neighbor Joining e detecção de comunidades para agrupar núcleos de software (ReConFig 2011, doi:10.1109/ReConFig.2011.51). O algoritmo Neighbor Joining foi proposto por Saitou e Nei (1987), e sua redução de distâncias segue a formulação de Studier e Keppler (1988). A presente implementação reconstrói a sequência DAMICORE como bibliotecas Python independentes, publicadas nas versões 0.1.0 (agosto de 2026), 0.2.0 (agosto de 2026) e 0.3.0 (setembro de 2026). Neste módulo, a versão 0.1.0 introduziu o Neighbor Joining determinístico; a 0.2.0 documentou a interface pública e a 0.3.0 tipou os atributos públicos dos erros, ambas sem alteração algorítmica.

**Identificação técnica:** versão 0.3.0 (`v0.3.0`), commit `4980c1737ad458347aafb2d052d25518d0690bf2`. Fonte: repositório DAMICORE, diretório `packages/damicore_tree_builder`.

## Desenvolvimento

### Estrutura da implementação

| Arquivo | Responsabilidade |
|---|---|
| `api.py` | Funções públicas; leitura e validação de `distance.npy` e `labels.json`, cópia de trabalho e escrita |
| `neighbor_joining.py` | Validação da matriz e construção da topologia pelo critério Q, com desempate determinístico |
| `models.py` | Modelos `Tree`, `TreeNode`, `TreeEdge` e `TreeBuildResult` |
| `artifacts.py` | Escrita atômica e verificação de `tree.json` e `tree.nwk` |
| `newick.py` | Serialização iterativa da árvore no formato Newick |
| `config.py` | `TreeBuildConfig`, parâmetros validados |
| `errors.py` | `TreeBuilderError`, com código estável por categoria de falha |

### Interfaces

A interface pública é exportada por `damicore_tree_builder`:

- `build_tree(matrix_path, labels_path, output_dir, *, config=None) -> TreeBuildResult`: lê os artefatos do DAMICORE Distance e grava a árvore.
- `neighbor_joining(matrix, labels) -> Tree`: constrói a árvore diretamente de uma matriz NumPy em memória, sem alterar a matriz recebida.
- Configuração: `TreeBuildConfig(q_block_size=512)`, tamanho do bloco de varredura do critério Q.
- Modelos: `Tree` (versão de esquema, raiz, nós e arestas), `TreeNode` (identificador, tipo folha/interno, rótulo) e `TreeEdge` (origem, destino, comprimento).
- Resultado: `TreeBuildResult` (caminhos de `tree.json` e `tree.nwk`, número de folhas, número de ramos negativos, tempo).
- Falhas: `TreeBuilderError`, com código estável, mensagem e contexto limitado.

### Funções e processamento

- **Validação:** a matriz deve ser quadrada, float64, finita, de diagonal exatamente nula e bit a bit simétrica, com rótulos únicos em número igual às linhas. A verificação percorre a matriz em blocos.
- **Critério de junção:** em cada iteração, o par (i, j) que minimiza Q(i, j) = (r − 2)·d(i, j) − Sᵢ − Sⱼ é unido em um novo nó interno, sendo r o número de nós ativos e S a soma das distâncias de cada nó. As somas são recalculadas a cada rodada, sem acúmulo de erro.
- **Desempate determinístico:** valores de Q dentro de uma faixa relativa de 10⁻⁹ são tratados como empate e resolvidos pelo menor par de identificadores. Isso torna a topologia estável entre plataformas mesmo quando o arredondamento de ponto flutuante distingue valores algebricamente iguais.
- **Comprimentos e redução:** os ramos do par unido recebem comprimentos pela diferença das somas, e as distâncias ao novo nó são atualizadas por ½·(d(i, k) + d(j, k) − d(i, j)). Os dois últimos nós são ligados a uma raiz, cada um a metade da distância entre eles.
- **Preservação dos dados:** pela API de caminhos, a matriz de origem é aberta somente para leitura (`allow_pickle=False`), e o algoritmo opera numa cópia de trabalho em memória mapeada. Comprimentos negativos são preservados e contados, nunca corrigidos silenciosamente.

### Saídas e integração

`tree.json` (esquema versionado com nós, arestas e comprimentos) e `tree.nwk` (formato Newick, com rótulos entre aspas quando necessário para leitura correta por visualizadores). O `tree.json` é a entrada do DAMICORE Clusterizer.

### Aplicações

O módulo constrói árvores de relacionamento a partir de qualquer matriz de distâncias simétrica — entre outras, distâncias por compressão, distâncias evolutivas ou dissimilaridades entre documentos — com resultado reproduzível. O arquivo Newick pode ser aberto em visualizadores de árvores filogenéticas, e o `tree.json` serve de base para a detecção de grupos. Pode ser usado isoladamente, por arquivos ou diretamente sobre matrizes em memória.

### Trechos representativos do código-fonte

Faixa de empate relativa (`neighbor_joining.py`), que torna a escolha do par estável entre plataformas:

```python
_TIE_RELATIVE_TOLERANCE = 1e-9


def _tie_band(score: float) -> float:
    """Half-width of the tie band around `score`, scaled to its magnitude."""
    return _TIE_RELATIVE_TOLERANCE * max(1.0, abs(score))
```

Seleção do par pelo critério Q com desempate pelo menor par de identificadores (`neighbor_joining.py`, trecho de `build_neighbor_joining`):

```python
        best_score = math.inf
        best_pair: tuple[str, str] | None = None
        for block_start in range(0, count, q_block_size):
            block_stop = min(block_start + q_block_size, count)
            for left_index in range(block_start, block_stop):
                left = active[left_index]
                for right in active[left_index + 1 :]:
                    score = (
                        (count - 2) * float(work[slots[left], slots[right]])
                        - row_sums[left]
                        - row_sums[right]
                    )
                    if best_pair is None or score < best_score - _tie_band(best_score):
                        best_pair = (left, right)
                        best_score = score
                    elif score < best_score:
                        # Inside the band: keep the earlier pair, tighten the band's centre.
                        best_score = score
```

Interface em memória, que copia a matriz recebida antes de construir a árvore (`neighbor_joining.py`):

```python
def neighbor_joining(matrix: npt.NDArray[np.floating[Any]], labels: Sequence[str]) -> Tree:
    """Build a deterministic Neighbor Joining tree, copying the input matrix."""
    copied = np.array(matrix, dtype=np.float64, copy=True, order="C")
    validate_matrix(copied, labels)
    return build_neighbor_joining(copied, list(labels), q_block_size=512)
```

## Conclusão

O DAMICORE Tree Builder implementa a construção determinística de árvores Neighbor Joining a partir de matrizes de distâncias. Seus diferenciais são o desempate estável entre plataformas, a validação estrita da matriz de entrada, a preservação da matriz de origem e dos comprimentos negativos, e a saída simultânea em esquema JSON versionado e em Newick. Pode ser utilizado de forma independente por interfaces Python. A versão descrita é distribuída sob licença Apache-2.0.
