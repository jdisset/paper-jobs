# local/DOTv1_2 — file-based network + circuit + data plot

Ad-hoc plot of one circuit straight from a **parquet + JSON5 recipe** (no DB),
for the `DOTv1_2-r2` sample (xp `2026-06-03_DOT`, HEK293).

`plot.yaml` is a thin layer over `plot/jobs/dataset.yaml`: it only swaps the data
source. `FileSource` (parquet + recipe, no database) is a `DataSource`, injected
through dataset.yaml's documented inline-`dataset` extension point, so the whole
generic dataset machinery (`mode=data` → row `[diagram, circuit, ground_truth]`)
is reused unchanged.

```bash
# from paper-jobs/
jeanplot +local/DOTv1_2/plot.yaml -o local/DOTv1_2/out
jeanplot +local/DOTv1_2/plot.yaml ++network_index=1 -o local/DOTv1_2/out
jeanplot +local/DOTv1_2/plot.yaml ++input_order='[2,1,0]' -o local/DOTv1_2/out   # display-only axis swap
```

## Status / notes

- Renders fine (`out/DOTv1_2-r2_mNeonGreen.pdf`). The first export of this parquet was
  a corrupt download (damaged Parquet footer, unreadable by pyarrow/duckdb/polars); a
  re-export fixed it. If a download ever reads as `TProtocolException: Invalid data`,
  re-export and replace the file.
- **Added parts-db part** `L1.ST1-2_1xCsy4` (was missing): a mechanical sibling of
  `L1.ST1-2_5xCsy4`/`8xCsy4` with the `L0-5.2_1x-uORF` 5′UTR (1× uORF weight, `L0.G_Csy4`
  gene). Required to build network 0 of this recipe. Lives in `$BIOCOMP_PARTS_DB/L1/`.
