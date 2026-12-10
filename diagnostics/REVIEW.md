# First GGUF diagnostic

Model SHA256: `151febbde3089e52d27b8c06844ae250a2108b4dd2c30fe3052fcafd9ee8f516`.
The downloaded model matches the Kaggle export exactly (811841152 bytes).

Training completed: 1246.81 seconds, validation loss 2.05111 -> 0.34806.
This loss is teacher-forced validation on a split of train.csv, not a tutoring score.

Native Windows CPU smoke test: llama.cpp b13075, four threads, CPU only,
one record per subject/language pair from public check.csv (8 records).
Mean latency 3.3266 seconds; maximum 4.5302 seconds. JSON parsed in 8/8 cases.
The organizer's simple language heuristic passed 8/8; its numeric leak check
flagged none. These checks do NOT prove correct language or semantic quality.
Memory was not constrained to 8 GB. Docker is not installed. This is NOT the
official full Docker benchmark and must not be submitted as BENCH_REPORT.md.

Manual inspection found substantive errors:

- Record 1: claims the progression's common ratio equals its number of terms.
- Record 5: incorrect derivative formula and Chinese characters inside Kazakh.
- Record 8: invents a law name and incorrectly diagnoses the Celsius error.
- Record 11: invents extra bits for reserved symbols instead of ceiling(log2 N).

Do not treat this model as submission-ready. Next isolate whether degradation
comes from training or export: compare the merged HF and GGUF outputs on the
same held-out TRAIN-validation prompts (no extra training on check.csv), then
compare base and adapter. Only after this comparison choose training changes.
Do not assume that more epochs or lower validation loss will fix generation.
