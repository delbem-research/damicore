# Memorial Descritivo — DAMICORE Distance 0.3.0

## Introdução

### Conceito

O DAMICORE Distance é uma biblioteca Python que calcula uma matriz de dissimilaridades entre objetos digitais pela Distância Normalizada por Compressão (NCD). A NCD estima quão diferentes são dois objetos comparando o tamanho comprimido de cada um com o tamanho comprimido da concatenação de ambos; dispensa, portanto, a extração de atributos específicos do domínio. O cálculo é exato, sem amostragem nem aproximação, para todos os pares.

### Estrutura

O programa é a segunda das quatro etapas do método DAMICORE — materialização de objetos, matriz NCD, árvore Neighbor Joining e agrupamento FastGreedy — e é distribuído como pacote independente (`damicore-distance`). Não importa as demais etapas: lê o artefato versionado `manifest.json` e produz uma matriz NumPy e seus rótulos. Suas dependências de execução são `numpy` e `pydantic`.

### Histórico

A metodologia DAMICORE foi introduzida por Sanches, Cardoso e Delbem (2011), que combinaram NCD, Neighbor Joining e detecção de comunidades para agrupar núcleos de software (ReConFig 2011, doi:10.1109/ReConFig.2011.51). A presente implementação reconstrói essa sequência como bibliotecas Python independentes, publicadas nas versões 0.1.0 (agosto de 2026), 0.2.0 (agosto de 2026) e 0.3.0 (setembro de 2026). Neste módulo, a versão 0.1.0 introduziu o cálculo exato e retomável da NCD; a 0.2.0 documentou a interface pública e restringiu por tipo os compressores aceitos; a 0.3.0 passou a reportar no resultado o mínimo, o máximo e a quantidade de valores fora de [0, 1], medidos durante a validação da matriz.

**Identificação técnica:** versão 0.3.0 (`v0.3.0`), commit `4980c1737ad458347aafb2d052d25518d0690bf2`. Fonte: repositório DAMICORE, diretório `packages/damicore_distance`.

## Desenvolvimento

### Estrutura da implementação

| Arquivo | Responsabilidade |
|---|---|
| `api.py` | Função pública; validação do manifesto, compressão, execução paralela, checkpoints e escrita atômica |
| `ncd.py` | Expressão da NCD a partir dos três tamanhos comprimidos |
| `compressor.py` | Tamanho comprimido em fluxo, por zlib ou gzip, de um ou mais objetos concatenados |
| `shards.py` | Divisão determinística dos pares em lotes (shards) |
| `artifacts.py` | Contratos dos checkpoints e diagnósticos |
| `matrix.py` | `DistanceResult` e `DistanceMatrixView`, acesso à matriz por memória mapeada |
| `config.py` | `DistanceConfig`, parâmetros validados |
| `errors.py` | `DistanceError`, com código estável por categoria de falha |

### Interfaces

A interface pública é exportada por `damicore_distance`:

- `compute_distance_matrix(normalization_manifest, output_dir, *, config=None, progress=None) -> DistanceResult`: lê o manifesto produzido pelo DAMICORE Normalizer e grava a matriz; `progress` é um retorno de chamada opcional de progresso.
- Configuração: `DistanceConfig(compressor="zlib"|"gzip", compression_level=6, compression_chunk_bytes=4_194_304, workers="auto", pairs_per_shard=10_000, resume=True, save_diagnostics=False)`.
- Resultado: `DistanceResult` (caminhos da matriz e dos rótulos, quantidade de objetos e de pares, tempo, `ncd_min`, `ncd_max`, `ncd_out_of_range_count`).
- Leitura: `DistanceMatrixView`, que expõe `shape`, `dtype`, `head`, `to_pandas` e `close` sobre a matriz mapeada em memória, sem carregá-la inteira.
- Falhas: `DistanceError`, com código estável, mensagem e contexto limitado.

### Funções e processamento

- **Verificação da entrada:** antes da leitura, cada objeto listado no manifesto é conferido quanto à contenção do caminho, ao tamanho e ao SHA-256.
- **Expressão da distância:** para cada par (x, y), com C(·) o tamanho comprimido, NCD(x, y) = [C(xy) − min(C(x), C(y))] / max(C(x), C(y)). O valor float64 é preservado sem truncamento para [0, 1]; os valores fora do intervalo são contados e reportados.
- **Compressão em fluxo:** os objetos são lidos em blocos e comprimidos incrementalmente, sem materializar a concatenação em memória. Os tamanhos individuais C(x) são calculados uma única vez e reutilizados em todos os pares.
- **Paralelismo e lotes:** os pares i < j são divididos em shards em ordem fixa e processados por um conjunto de processos. Somente o processo coordenador grava a matriz, de modo que o resultado não depende do número de processos nem da ordem de término.
- **Retomada e integridade:** cada shard concluído gera um checkpoint associado à identidade da execução: hash do manifesto, objetos, configuração e versões de NumPy e zlib. Uma execução interrompida retoma apenas checkpoints compatíveis. A matriz é validada (simetria bit a bit, diagonal nula, valores finitos) antes do retorno, e os arquivos JSON são gravados de forma atômica.

### Saídas e integração

`distance.npy` (matriz float64 simétrica, formato NumPy, lido com `allow_pickle=False`) e `labels.json` (identificadores e rótulos dos objetos, na ordem das linhas); diretório `checkpoints/` (`compressed-sizes.json` e `distance-shards.json`) para retomada e, opcionalmente, `diagnostics/`. Esses artefatos são a entrada do DAMICORE Tree Builder.

### Aplicações

A matriz NCD mede a semelhança entre objetos de qualquer natureza — registros tabulares, textos, código-fonte, arquivos binários — sem definir atributos para cada domínio. Pode alimentar a etapa seguinte do DAMICORE ou qualquer método baseado em matriz de distâncias, como agrupamento hierárquico, escalonamento multidimensional ou busca de vizinhos mais próximos. Pode ser usada isoladamente, sobre qualquer manifesto de objetos no formato documentado.

### Trechos representativos do código-fonte

Expressão da NCD (`ncd.py`), com recusa explícita do denominador nulo:

```python
def normalized_compression_distance(cx: int, cy: int, cxy: int) -> float:
    denominator = max(cx, cy)
    if denominator == 0:
        raise DistanceError("NCD denominator is zero", code="distance_computation_error")
    return (cxy - min(cx, cy)) / denominator
```

Tamanho comprimido em fluxo de um objeto ou de uma concatenação (`compressor.py`):

```python
def compressed_size(
    paths: Iterable[Path],
    *,
    compressor: Literal["zlib", "gzip"],
    level: int,
    chunk_bytes: int,
) -> int:
    # The literal is what makes the else total rather than a fallback: every NCD value is a
    # function of this window, so a name outside the pair must fail to type-check, never
    # quietly compress as gzip.
    wbits = zlib.MAX_WBITS if compressor == "zlib" else 31
    stream = zlib.compressobj(level=level, wbits=wbits)
    total = 0
    try:
        for path in paths:
            with path.open("rb") as source:
                while chunk := source.read(chunk_bytes):
                    total += len(stream.compress(chunk))
        total += len(stream.flush())
    except OSError as exc:
        raise DistanceError(f"Could not compress object: {exc}", code="compression_error") from exc
    return total
```

Divisão determinística dos pares em lotes (`shards.py`):

```python
def iter_pair_shards(
    object_count: int,
    pairs_per_shard: int,
) -> Iterator[tuple[int, list[tuple[int, int]]]]:
    shard: list[tuple[int, int]] = []
    shard_index = 0
    for left in range(object_count):
        for right in range(left + 1, object_count):
            shard.append((left, right))
            if len(shard) == pairs_per_shard:
                yield shard_index, shard
                shard_index += 1
                shard = []
    if shard:
        yield shard_index, shard
```

## Conclusão

O DAMICORE Distance implementa o cálculo exato, paralelo e retomável de matrizes de Distância Normalizada por Compressão. Seus diferenciais são a compressão em fluxo com memória limitada, o resultado independente do paralelismo, a retomada por checkpoints verificados e a preservação dos valores numéricos sem truncamento silencioso. Pode ser utilizado de forma independente por interfaces Python. A versão descrita é distribuída sob licença Apache-2.0.
