"""Fetch only pinned CPU benchmark artifacts. No telemetry or remote Python code."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

MODELS = {
    "mobilebert": ("mobilebert-uncased-mnli", "8b0ea66ab7b190bba77418ba03b67d69cfc9a1ee",
                   "1dc36bc1f41b1d1da9e8f28f69f8dc6fa316410b2cde057756ddfb7083a48021"),
    "distilbert": ("distilbert-base-uncased-mnli", "fddd480db7392a87114a6813c6acb5ede13ff4ee",
                   "5b7e374d8d1e44149fafa498efe80166f740914b3e53bcfa6115fb3ecaca0945"),
}


ENCODER = ("all-MiniLM-L6-v2","751bff37182d3f1213fa05d7196b954e230abad9",
           "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1")


def fetch(root, selected):
    for alias in selected:
        repo, revision, digest = {**MODELS,"minilm":ENCODER}[alias]
        folder = root / alias
        folder.mkdir(parents=True, exist_ok=True)
        for name in ("config.json", "tokenizer.json", "onnx/model_quantized.onnx"):
            dest = folder / Path(name).name
            if dest.exists() and dest.suffix == ".onnx":
                with dest.open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() == digest:
                        continue
            with urlopen(f"https://huggingface.co/Xenova/{repo}/resolve/{revision}/{name}", timeout=120) as response:
                data = response.read()
            if dest.suffix == ".json":
                json.loads(data)
            elif hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Weight checksum mismatch for {alias}")
            temp = dest.with_suffix(".partial")
            temp.write_bytes(data)
            temp.replace(dest)
        print(alias, revision)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--models", nargs="+", choices=[*MODELS,"minilm"], default=list(MODELS))
    args = parser.parse_args()
    fetch(args.directory, args.models)
