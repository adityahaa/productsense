import json
import hashlib
import shutil
import sys
from pathlib import Path
from urllib.request import urlopen

MODELS = {
    "rerank": ("ms-marco-MiniLM-L-6-v2","a09144355adeed5f58c8ed011d209bf8ee5a1fec","e9d8ebf845c413e981c175bfe49a3bfa9b3dcce2a3ba54875ee5df5a58639fbe"),
    "nli": ("nli-deberta-v3-xsmall","2a4f614a701367a02d51389039afc998faeda637","3fac2500c45c75af42c7711de0d1b93d59577456100208be0dc1f9e8811946b6")
}

def fetch(root):
    for key,(repo,revision,digest) in MODELS.items():
        dest=root/key
        dest.mkdir(parents=True,exist_ok=True)
        for name in ("tokenizer.json","config.json","onnx/model_quantized.onnx"):
            file=dest/Path(name).name
            if not file.exists():
                with urlopen(f"https://huggingface.co/Xenova/{repo}/resolve/{revision}/{name}",timeout=150) as src,file.with_suffix(".part").open("wb") as out:
                    shutil.copyfileobj(src,out)
                file.with_suffix(".part").replace(file)
            if file.suffix==".onnx":
                with file.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==digest
        print(key,revision,flush=True)

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from app.report_search import PairModel

if __name__=="__main__":fetch(Path(sys.argv[1]))
