"""Merge on CPU in a fresh process, after training has released GPU memory."""
from pathlib import Path
import torch
from peft import PeftModel
from transformers import AutoTokenizer, Qwen3_5ForCausalLM
from training.train_lora import MODEL, REVISION, ROOT


def main():
    base = Qwen3_5ForCausalLM.from_pretrained(MODEL, revision=REVISION, dtype=torch.float32)
    model = PeftModel.from_pretrained(base, ROOT / "artifacts/adapter")
    model = model.merge_and_unload(safe_merge=True).to(torch.float16)
    model.config.use_cache = True
    path = ROOT / "artifacts/merged"
    model.save_pretrained(path, safe_serialization=True)
    AutoTokenizer.from_pretrained(ROOT / "artifacts/adapter").save_pretrained(path)
    print("Merged model:", path, flush=True)


if __name__ == "__main__":
    main()
