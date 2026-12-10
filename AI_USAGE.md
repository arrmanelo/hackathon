# AI assistance

OpenAI Codex assisted with source review, dataset checks, the hint delimiter fix,
training scripts and the Kaggle notebook. Training targets come from the organizer's
public train.csv; this version adds no synthetic examples. Two rows (1257, 1733)
are excluded from derived training data because their hints/checks are questionable.
The original CSV files remain unchanged. Generated code still requires a real GPU
training run and the official CPU benchmark before submission.
