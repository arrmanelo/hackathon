"""Single-GPU, assistant-only SFT. Run as python -m training.train_lora."""
import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("WANDB_DISABLED", "true")

MODEL = "Qwen/Qwen3.5-0.8B"
REVISION = "2fc06364715b967f1860aea9cf38778875588b17"
ROOT = Path(__file__).resolve().parents[1]


def encode_record(tokenizer, record, max_length):
    messages = record["messages"]
    prompt = tokenizer.apply_chat_template(messages[:-1], tokenize=False,
                                           add_generation_prompt=True, enable_thinking=False)
    complete = tokenizer.apply_chat_template(messages, tokenize=False,
                                             add_generation_prompt=False, enable_thinking=False)
    prefix = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    ids = tokenizer(complete, add_special_tokens=False)["input_ids"]
    if ids[:len(prefix)] != prefix:
        raise ValueError(f"Chat-template prefix mismatch for {record['id']}")
    if len(ids) > max_length:
        raise ValueError(f"Record {record['id']} has {len(ids)} tokens; increase --max-length. No silent truncation.")
    labels = [-100] * len(prefix) + ids[len(prefix):]
    if not any(x != -100 for x in labels):
        raise ValueError("Empty assistant target")
    return {"input_ids": ids, "attention_mask": [1] * len(ids), "labels": labels}


def main():
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import (AutoTokenizer, Qwen3_5ForCausalLM, Trainer,
                              TrainingArguments, DataCollatorForSeq2Seq, set_seed)

    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-length", type=int, default=1536)
    parser.add_argument("--max-steps", type=int, default=-1)
    args = parser.parse_args()
    assert torch.cuda.is_available(), "Use a Kaggle GPU session"
    set_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    datasets = {}
    for split in ("train", "validation"):
        records = [json.loads(line) for line in
                   (ROOT / f"training/prepared/{split}.jsonl").read_text(encoding="utf-8").splitlines()]
        datasets[split] = [encode_record(tokenizer, r, args.max_length) for r in records]
        print(split, len(records), "max tokens", max(len(x["input_ids"]) for x in datasets[split]), flush=True)
    # Explicit text-only architecture; the unused vision tower is not trained.
    model, loading = Qwen3_5ForCausalLM.from_pretrained(
        MODEL, revision=REVISION, dtype=torch.float16, attn_implementation="sdpa",
        output_loading_info=True)
    if loading.get("missing_keys") or loading.get("mismatched_keys"):
        raise RuntimeError(f"Base weights did not load completely: {loading}")
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(
        task_type="CAUSAL_LM", r=16, lora_alpha=32, lora_dropout=0.05,
        target_modules="all-linear", bias="none"))
    model.enable_input_require_grads()
    model.print_trainable_parameters()
    output = ROOT / "artifacts"
    output.mkdir(exist_ok=True)
    trainer = Trainer(
        model=model,
        args=TrainingArguments(
            output_dir=str(output / "checkpoints"), num_train_epochs=args.epochs,
            max_steps=args.max_steps, per_device_train_batch_size=1,
            per_device_eval_batch_size=1, gradient_accumulation_steps=16,
            learning_rate=1e-4, warmup_steps=0.05, lr_scheduler_type="cosine",
            weight_decay=0.01, fp16=True, bf16=False,
            gradient_checkpointing=True,
            gradient_checkpointing_kwargs={"use_reentrant": False},
            logging_steps=5, save_strategy="epoch", save_total_limit=1,
            eval_strategy="no", prediction_loss_only=True,
            optim="adamw_torch", report_to="none", seed=42,
            dataloader_num_workers=0),
        train_dataset=datasets["train"], eval_dataset=datasets["validation"],
        data_collator=DataCollatorForSeq2Seq(tokenizer, padding=True, pad_to_multiple_of=8),
    )
    before = trainer.evaluate()
    result = trainer.train()
    after = trainer.evaluate()
    adapter = output / "adapter"
    model.save_pretrained(adapter)
    tokenizer.save_pretrained(adapter)
    report = {"model": MODEL, "revision": REVISION, "arguments": vars(args),
              "torch": torch.__version__, "gpu": torch.cuda.get_device_name(0),
              "validation_before": before, "validation_after": after,
              "training": result.metrics, "official_benchmark_run": False}
    (output / "training-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
