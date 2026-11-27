"""Explicit research setup. Fetch pinned public candidates into a separate private cache."""
import argparse
import hashlib
import shutil
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

BGE = "https://huggingface.co/Xenova/bge-small-en-v1.5/resolve/ea104dacec62c0de699686887e3f920caeb4f3e3/"
FILES = {
 "bge/tokenizer.json": (BGE+"tokenizer.json",None),
 "bge/model_quantized.onnx": (BGE+"onnx/model_quantized.onnx","6c9c6101a956d62dfb5e7190c538226c0c5bb9cb27b651234b6df063ee7dbfe4"),
 "cpu.zip":("https://github.com/ggml-org/llama.cpp/releases/download/b12791/llama-b12791-bin-win-cpu-x64.zip","78fb7ba63434c06a176839311d8ee392c70747109d59e2aa45dd38bf569204d1"),
 "smol.gguf":("https://huggingface.co/bartowski/SmolLM2-360M-Instruct-GGUF/resolve/7be6f65f1db715fe5dc5a4634c0d459b4eed42ec/SmolLM2-360M-Instruct-Q4_K_M.gguf","2fa3f013dcdd7b99f9b237717fa0b12d75bbb89984cc1274be1471a465bac9c2"),
 "qwen.gguf":("https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf","74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db")
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def fetch(root):
    for name,(url,expected) in FILES.items():
        dest=root/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists() or (expected and digest(dest)!=expected):
            part=dest.with_suffix(".part")
            with urlopen(url,timeout=150) as response,part.open("wb") as f:
                shutil.copyfileobj(response,f,length=1024*1024)
            if expected and digest(part)!=expected:raise ValueError("Unexpected digest for "+name)
            part.replace(dest)
        print(name,digest(dest),flush=True)
        if name=="cpu.zip":
            with ZipFile(dest) as z:
                for item in z.infolist():
                    base=Path(item.filename).name
                    if base not in ("llama-completion.exe","llama-cli.exe") and not base.endswith(".dll"):continue
                    if item.file_size>250_000_000:raise ValueError("Oversized runtime member")
                    out=root/"cpu"/base
                    out.parent.mkdir(exist_ok=True)
                    if not out.exists():
                        with z.open(item) as src,out.open("wb") as f:shutil.copyfileobj(src,f)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    fetch(p.parse_args().directory)
