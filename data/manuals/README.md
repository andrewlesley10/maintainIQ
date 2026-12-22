# Local source manifest

Review [Grizzly’s terms](https://support.grizzly.com/hc/en-us/articles/4404772793495-Grizzly-Terms-Conditions) and the copyright notice in each manual before downloading. The terms restrict reproduction and distribution. The repository contains links and extraction logic. Keep manuals, passages, traces and indexes on a machine where you have rights to use them. Obtain permission before distributing excerpts or exposing this catalog publicly.

| Download and local filename | Machine | Revision | PDF pages | Specs | Maintenance | Faults |
|---|---|---|---:|---|---|---|
| [G0844.pdf](https://cdn0.grizzly.com/manuals/g0844_m.pdf) | Benchtop wood lathe | V2.12.19 with December 2022 update | 50 | 10–11 | 35 | 36–37 |
| [G0919.pdf](https://cdn0.grizzly.com/manuals/g0919_m.pdf) | Twin-head resaw bandsaw | V2.02.26 | 140 | 16–18 | 60 | 57, 71–79 |
| [G1029Z2.pdf](https://cdn0.grizzly.com/manuals/g1029z2_m.pdf) | Dust collector | V2.08.18 | 56 | 7–8 | 38 | 40–41 |

Citations use one-based PDF positions, including front matter. Printed page numbers can differ. Only G1029Z2 is in scope for the shared dust collector book. The DRO minus sign is the only populated error indicator. Most troubleshooting rows describe symptoms.

From the repo root, run `uv run --frozen python -m maintainiq.build --download` to fetch missing files and check all five digests. Alternatively put the PDFs here using the filenames above, then download the [tokenizer](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/tokenizer.json) to `.local/tokenizer.json` and [ONNX weights](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/onnx/model_quint8_avx2.onnx) to `.local/model.onnx`. Run the build without `--download` for a fully local rebuild.

A changed checksum stops ingestion. Review the new book's safety passages, table numbering, columns, parts updates and gold citations before changing the manifest in `maintainiq/catalog.py` or extraction rules in `maintainiq/ingest.py`. Restart the service after publishing a new index.
