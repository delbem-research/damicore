# Memorial Descritivo — DAMICORE Normalizer 0.3.0

## Introdução

### Conceito

O DAMICORE Normalizer é uma biblioteca Python que transforma tabelas e corpora de arquivos em objetos digitais padronizados, identificados e verificáveis. Cada objeto é uma sequência de bytes com representação canônica, tamanho e resumo SHA-256 registrados, de modo que qualquer comparação posterior possa ser atribuída exatamente aos bytes que a originaram. O módulo também particiona uma tabela em subconjuntos superiores e inferiores segundo uma coluna numérica.

### Estrutura

O programa é a primeira das quatro etapas do método DAMICORE — materialização de objetos, matriz de Distância Normalizada por Compressão (NCD), árvore Neighbor Joining e agrupamento FastGreedy — e é distribuído como pacote independente (`damicore-normalizer`). Não depende das demais etapas: comunica-se com elas apenas pelo artefato versionado `manifest.json`. Suas dependências de execução são `pydantic`, `pandas` e `openpyxl`.

### Histórico

A metodologia DAMICORE foi introduzida por Sanches, Cardoso e Delbem (2011), que combinaram NCD, Neighbor Joining e detecção de comunidades para agrupar núcleos de software (ReConFig 2011, doi:10.1109/ReConFig.2011.51). A presente implementação reconstrói essa sequência como bibliotecas Python independentes, publicadas nas versões 0.1.0 (agosto de 2026), 0.2.0 (agosto de 2026) e 0.3.0 (setembro de 2026). Neste módulo, a versão 0.1.0 introduziu a normalização canônica de CSV; a 0.2.0 generalizou a entrada para um eixo de fontes (texto delimitado, planilhas XLSX/XLSM e corpus de arquivos), com a regra versionada `cell_text_rule` e o campo `object_encoding` no manifesto; a 0.3.0 acrescentou o particionamento de conjuntos de dados (`partition_dataset`).

**Identificação técnica:** versão 0.3.0 (`v0.3.0`), commit `4980c1737ad458347aafb2d052d25518d0690bf2`. Fonte: repositório DAMICORE, diretório `packages/damicore_normalizer`.

## Desenvolvimento

### Estrutura da implementação

| Arquivo | Responsabilidade |
|---|---|
| `api.py` | Funções públicas; varredura, materialização atômica, hashes e particionamento |
| `config.py` | Modelos validados de fonte (`DelimitedSource`, `SpreadsheetSource`, `FileCorpusSource`) e `NormalizationConfig` |
| `delimited_reader.py` | Leitura incremental de texto delimitado (`.csv`, `.tsv`, `.txt`) com qualquer delimitador de um caractere |
| `spreadsheet_reader.py` | Leitura de `.xlsx`/`.xlsm` por iterador somente-leitura, sem avaliar fórmulas |
| `file_corpus.py` | Descoberta, ordenação e validação de um corpus de arquivos |
| `table_split.py`, `serializer.py` | Divisão de tabelas por linha ou coluna e serialização canônica em JSON Lines |
| `scan.py`, `manifest.py` | Varredura prévia e esquema do `manifest.json` e do `partition.json` |
| `numeric_column.py`, `natural_breaks.py`, `partition.py` | Leitura exata da coluna numérica, quebras naturais de Fisher–Jenks e escrita das partições |
| `errors.py` | `NormalizerError`, com código estável por categoria de falha |

### Interfaces

A interface pública é exportada por `damicore_normalizer`:

- `materialize_objects(source, output_dir, *, config=None) -> NormalizationResult`: ponto de entrada para qualquer fonte; `source` é um caminho ou uma sequência de caminhos.
- `normalize_csv(csv_path, output_dir, *, config=None) -> NormalizationResult`: atalho para conjuntos de dados delimitados.
- `partition_dataset(source, output_dir, *, column, quantiles=(2, 4, 8, 16, 32), percentiles=(5, 10, 20), jenks_classes=(2, 3, 4, 5), decimal=None, source_kind="delimited", delimiter=",", encoding="utf-8", sheet=None, chunk_rows=50_000) -> PartitionResult`.
- Configuração: `NormalizationConfig(source, chunk_rows=50_000, max_open_files=64)`; `DelimitedSource(split="columns"|"rows", delimiter, encoding)`; `SpreadsheetSource(split, sheet)`; `FileCorpusSource(recursive=True, include_hidden=False)`.
- Resultados e esquemas: `NormalizationResult` (caminho do manifesto, quantidade de objetos, total de bytes, descritores), `NormalizationManifest`, `ObjectDescriptor`, `PartitionResult`, `PartitionManifest`, `PartitionFile`.
- Falhas: `NormalizerError`, com código estável, mensagem e contexto limitado, que nunca inclui conteúdo de células.

### Funções e processamento

- **Divisão em objetos:** uma tabela é dividida em objetos por coluna ou por linha; num corpus, cada arquivo já é um objeto. As tabelas são percorridas em blocos (`chunk_rows`), com memória limitada.
- **Representação canônica:** cada objeto de tabela é serializado em JSON Lines UTF-8 (`json-lines/1`); arquivos de corpus preservam seus bytes (`raw-bytes/1`). Células de planilha são convertidas em texto pela regra `cell_text_rule` v1, de modo que um `.csv` e um `.xlsx` com a mesma tabela lógica produzem bytes idênticos.
- **Rastreabilidade:** o manifesto registra a fonte, a codificação adotada, o tamanho e o SHA-256 de cada objeto. O manifesto é gravado de forma atômica, e a fonte é verificada contra alterações durante a leitura.
- **Particionamento:** a coluna numérica é lida com aritmética exata, e o separador decimal é detectado ou declarado. As linhas são então separadas em subconjuntos superiores e inferiores por quantis, percentis ou quebras naturais exatas de Fisher–Jenks. Cada arquivo emitido preserva a ordem original das linhas, e `partition.json` registra a regra `partition_rule` v1, os intervalos de posto, tamanhos e hashes.

### Saídas e integração

Diretório `objects/` com os objetos normalizados e `manifest.json`; no particionamento, arquivos `<método>_<parâmetro>_<high|low>.csv` e `partition.json`. O `manifest.json` é a entrada do DAMICORE Distance.

### Aplicações

O módulo prepara para comparação por compressão dados tabulares (por exemplo, atributos em colunas ou registros em linhas) e coleções de arquivos de qualquer natureza, inclusive binários, como código-fonte ou documentos. O particionamento seleciona os extremos superior e inferior de uma variável numérica (por exemplo, um indicador de desempenho) para análise comparativa de cada subconjunto. Pode ser usado isoladamente, sempre que se precise de objetos com codificação estável e verificável por hash.

### Trechos representativos do código-fonte

Serialização canônica de células e linhas (`serializer.py`), que define os bytes comparados nas etapas seguintes:

```python
def serialize_cell(value: str) -> bytes:
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def serialize_row(values: Sequence[str]) -> bytes:
    return (json.dumps(list(values), ensure_ascii=False, separators=(",", ":")) + "\n").encode(
        "utf-8"
    )
```

Custo exato de uma classe nas quebras naturais de Fisher–Jenks (`natural_breaks.py`, trecho), calculado com números racionais para que o resultado seja idêntico em qualquer plataforma:

```python
    def cost(start: int, stop: int) -> Fraction:
        # SDCM of the class values[start:stop] from its weighted mean, as an exact rational.
        mass = total[stop] - total[start]
        linear = first[stop] - first[start]
        quadratic = second[stop] - second[start]
        return Fraction(mass * quadratic - linear * linear, mass)
```

Resumo SHA-256 em fluxo, que registra a identidade de cada objeto e de cada partição (`api.py`):

```python
def _sha256(path: Path, chunk_size: int = 4_194_304) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()
```

## Conclusão

O DAMICORE Normalizer implementa a materialização reprodutível de objetos digitais a partir de tabelas e corpora de arquivos e o particionamento exato de conjuntos de dados. Seus diferenciais são a representação canônica independente do formato de origem, as regras versionadas registradas no manifesto, a verificação por SHA-256 e o processamento com memória limitada. Pode ser utilizado de forma independente por interfaces Python. A versão descrita é distribuída sob licença Apache-2.0.
