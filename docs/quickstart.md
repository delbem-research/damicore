# Quickstart

For a notebook — Jupyter or Colab. The cells below use `%pip` and `display`, which
only a notebook defines. In a `.py` script use `pip install damicore`, `print`, and
put the `run` call under `if __name__ == "__main__":`, because the default worker
count opens a process pool whose workers re-import the calling module.

```python
%pip install damicore
```

Upload a dataset (or mount storage) and set its local path:

```python
csv_path = "/content/dataset.csv"
```

```python
from damicore import estimate, run

preview = estimate(csv_path, split="columns")
display(preview.model_dump())

result = run(csv_path, split="columns", output_dir="/content/damicore-run")
display(result.membership)
display(result.clusters)
print(result.tree_newick)
display(result.distance_matrix.head(10))
```

Optionally copy only verified, completed artifacts to a final empty directory:

```python
result.save("/content/drive/MyDrive/damicore-result")
result.close()
```

A worksheet or a directory of files is the same call with a different source:

```python
run("/content/dataset.xlsx", source_kind="xlsx", output_dir="/content/xlsx-run")
run("/content/corpus", source_kind="files", output_dir="/content/corpus-run")
```

On Colab, keep active processing under `/content`; mounted Drive is better used
as the final destination. `save` writes one file per artifact, so many runs to a
mounted Drive can hit its rate limit. Save them under `/content` and copy one archive
instead. An unpacked run still verifies through `load_result`:

```python
import shutil

archive = shutil.make_archive("/content/damicore-results", "zip", "/content/results")
shutil.copy(archive, "/content/drive/MyDrive/")
```

No repository checkout, `apt`, or `sys.path` change is required.
