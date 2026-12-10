"""Rebuild a portable notebook without private repository or dataset access."""
import base64
import hashlib
import io
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def build(paired=False):
    version = "v18" if paired else "v14"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        training_files = ["app/__init__.py", "app/tutor.py", "app/leak.py", "prompts/system.txt",
                          "data/train.csv", "training/prepare_data.py", "training/train_lora.py",
                          "training/merge.py", "training/paired_steps.py"]
        paths = (ROOT / name for name in training_files) if paired else ROOT.rglob("*")
        for path in sorted(paths):
            rel = path.relative_to(ROOT)
            if rel.parts[0] in {"docs", ".github", "base", "diagnostics", "BENCH_REPORT.md"}:
                continue
            if not path.is_file() or any(p in {".git", "__pycache__", "prepared", "artifacts", "audit", "kaggle", "models"} for p in rel.parts):
                continue
            if path.suffix in {".pyc", ".gguf", ".safetensors"}:
                continue
            info = zipfile.ZipInfo(rel.as_posix(), date_time=(2026, 12, 9, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    data = buffer.getvalue()
    encoded = base64.b64encode(data).decode()
    sha = hashlib.sha256(data).hexdigest()
    cells = []

    def md(source):
        cells.append({"cell_type": "markdown", "metadata": {}, "source": source.splitlines(True)})

    def code(source):
        compile(source, "notebook-cell", "exec")
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": None,
                      "outputs": [], "source": source.splitlines(True)})

    md(f"""# AI tutor {version} — Qwen3.5-0.8B LoRA
Kaggle: **Internet ON, GPU T4 x2**. Only one GPU is used. Run All from top to bottom.
The notebook contains the source and public training data; no private input dataset is needed.
Organizer template commit: `2068425a582d42f4bec772ca55476cdec0331250`.
One epoch, assistant-only LoRA r16, held-out validation from train.csv, GGUF Q8_0 converted to Q4_K_M.
This is an experimental training run, not an official quality or CPU-speed benchmark.
""")
    if paired:
        md("The training partition includes 192 computed bilingual examples. Each pair uses the same problem with either an intermediate value or the final value as the student answer. Validation uses the original held-out rows.")
    code('''import os, sys, subprocess, pathlib, importlib.metadata
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
PY = str(pathlib.Path("/kaggle/working/tutor-venv/bin/python"))
def run(*args, cwd=None):
    args = list(map(str, args))
    if args[0] == sys.executable:
        args[0] = PY
    print("RUN:", " ".join(map(str, args)), flush=True)
    subprocess.run(args, cwd=cwd, check=True)
run("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader")
torch_version = importlib.metadata.version("torch").split("+")[0]
pins = {"torch": torch_version, "transformers": "5.27.0", "peft": "0.22.0", "accelerate": "1.16.0"}
probe = ("import importlib.metadata as m; "
         f"assert all(m.version(k).split('+')[0] == v for k, v in {pins!r}.items()); "
         "import torch, peft, sentencepiece, google.protobuf, safetensors; "
         "from transformers import Trainer, Qwen3_5ForCausalLM")
if pathlib.Path(PY).is_file() and subprocess.run([PY, "-c", probe]).returncode == 0:
    print("Reusing installed training packages.", flush=True)
else:
    if not pathlib.Path(PY).is_file():
        subprocess.run([sys.executable, "-m", "pip", "install", "virtualenv"], check=True)
        subprocess.run([sys.executable, "-m", "virtualenv", "/kaggle/working/tutor-venv"], check=True)
    run(PY, "-m", "pip", "install", "--no-cache-dir", "--progress-bar", "off",
        *(name + "==" + version for name, version in pins.items()),
        "sentencepiece", "protobuf", "safetensors", "wrapt")
run(PY, "-m", "pip", "check")
run(PY, "-c", "import torch; from transformers import Trainer, Qwen3_5ForCausalLM; import peft; assert torch.cuda.is_available(); print('READY: training imports and CUDA OK', flush=True)")
''')
    code('''import base64, hashlib, io, zipfile
PAYLOAD = "''' + encoded + '''"
raw = base64.b64decode(PAYLOAD)
assert hashlib.sha256(raw).hexdigest() == "''' + sha + '''"
root = pathlib.Path("/kaggle/working/ai-tutor-''' + version + '''")
root.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    for name in archive.namelist():
        target = (root / name).resolve()
        assert target.is_relative_to(root.resolve()), "Unsafe archive path"
    archive.extractall(root)
(root / "models").mkdir(exist_ok=True)
run(sys.executable, "-m", "training.prepare_data", ''' + ('"--paired", ' if paired else '') + '''cwd=root)
with (root / "environment.txt").open("w") as out:
    subprocess.run([PY, "-m", "pip", "freeze"], stdout=out, check=True)
print("DATA READY. Next cell: Train.", flush=True)
''')
    md("## Train\nValidation loss is measured before and after training. It is not the hackathon score. Do not run the export cells if training fails.")
    code('''run(sys.executable, "-u", "-m", "training.train_lora", "--epochs", "1", cwd=root)
''')
    md("## Merge and convert\nA separate CPU process merges the adapter. The exporter version matches the organizer's base image.")
    code('''run(sys.executable, "-u", "-m", "training.merge", cwd=root)
llama = pathlib.Path("/kaggle/working/llama-b13075")
if not llama.exists():
    run("git", "clone", "--depth", "1", "--branch", "b13075",
        "https://github.com/ggml-org/llama.cpp", llama)
assert subprocess.check_output(["git", "-C", str(llama), "describe", "--tags", "--exact-match"], text=True).strip() == "b13075"
run(sys.executable, "-m", "pip", "install", "-q", "--no-deps", llama / "gguf-py")
run(sys.executable, "-u", llama / "convert_hf_to_gguf.py", root / "artifacts/merged",
    "--outtype", "q8_0", "--outfile", root / "artifacts/model-q8.gguf")
build = llama / "build-quant"
run("cmake", "-S", llama, "-B", build, "-DGGML_CUDA=OFF", "-DLLAMA_BUILD_TOOLS=ON", "-DLLAMA_BUILD_TESTS=OFF")
run("cmake", "--build", build, "--target", "llama-quantize", "-j2")
run(build / "bin/llama-quantize", "--allow-requantize", root / "artifacts/model-q8.gguf",
    "/kaggle/working/model.gguf", "Q4_K_M", "4")
''')
    code('''import json
model = pathlib.Path("/kaggle/working/model.gguf")
digest = hashlib.sha256()
with model.open("rb") as stream:
    assert stream.read(4) == b"GGUF"
    stream.seek(0)
    for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
        digest.update(block)
manifest = {"filename": model.name, "bytes": model.stat().st_size,
            "sha256": digest.hexdigest(), "source_zip_sha256": "''' + sha + '''",
            "llama_commit": subprocess.check_output(["git", "-C", str(llama), "rev-parse", "HEAD"], text=True).strip(),
            "official_cpu_benchmark_run": False}
(root / "artifacts/export.json").write_text(json.dumps(manifest, indent=2))
evidence = pathlib.Path("/kaggle/working/training-evidence.zip")
with zipfile.ZipFile(evidence, "w", zipfile.ZIP_DEFLATED) as archive:
    archive.writestr("source-snapshot.zip", raw)
    for path in [root / "environment.txt", root / "training/prepared/manifest.json",
                 *sorted((root / "artifacts").glob("*.json")),
                 *sorted((root / "artifacts/adapter").glob("*"))]:
        if path.is_file():
            archive.write(path, path.relative_to(root))
print(json.dumps(manifest, indent=2))
from IPython.display import display, FileLink
os.chdir("/kaggle/working")
display(FileLink(model.name), FileLink(evidence.name))
''')
    md("""## Next: official CPU benchmark
Download both files. Put `model.gguf` into `models/` in your solution folder.
Build and run the Docker image under the official CPU/RAM limits, then run the
complete check.csv benchmark. Publish the resulting unedited BENCH_REPORT.md.
The presence of a GGUF header above only verifies the file container, not inference quality.
Save a public Kaggle version with its outputs for reproducibility.
""")
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                 "language_info": {"name": "python", "version": "3.11"}}, "nbformat": 4, "nbformat_minor": 4}
    text = json.dumps(notebook, ensure_ascii=False, indent=1)
    assert len(text.encode()) < 950_000, "Keep safely below Kaggle's source size limit"
    path = ROOT / f"kaggle/train_{version}.ipynb"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(path, len(text.encode()), "bytes; snapshot", len(data), "bytes")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--paired", action="store_true")
    build(parser.parse_args().paired)
