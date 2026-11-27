from functools import lru_cache
import hashlib
import json
from pathlib import Path
from .local_evidence import LocalIndex

class PairModel:
    def __init__(self,path):
        from tokenizers import Tokenizer
        import onnxruntime as ort
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=2
        opts.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(path/"model_quantized.onnx"),sess_options=opts,providers=["CPUExecutionProvider"])
        self.tokenizer=Tokenizer.from_file(str(path/"tokenizer.json"))
        self.labels=json.loads((path/"config.json").read_text())["id2label"]
    def scores(self,a,b):
        import numpy as np
        e=self.tokenizer.encode(a,b)
        if len(e.ids)>512:return None
        fields=dict(input_ids=e.ids,attention_mask=e.attention_mask,token_type_ids=e.type_ids)
        return self.session.run(None,{i.name:np.asarray([fields[i.name]],dtype=np.int64) for i in self.session.get_inputs()})[0][0]


@lru_cache(maxsize=1)
def load_ranker(folder):
    path=Path(folder)
    with (path/"model_quantized.onnx").open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!="e9d8ebf845c413e981c175bfe49a3bfa9b3dcce2a3ba54875ee5df5a58639fbe":
            raise ValueError("Unexpected model weights")
    return PairModel(path)


def related_reports(rows,key,encoder,ranker):
    index=LocalIndex(rows)
    texts={r["id"]:r["text"] for r in rows}
    cos=encoder.similarities(rows)
    others=sorted(k for k in texts if k!=key)
    pool=sorted(others,key=lambda j:.8*cos[frozenset((key,j))]+.2*index.similarity(index.words[key],index.words[j]),reverse=True)[:5]
    scored=[]
    for j in pool:
        scores=ranker.scores(texts[key],texts[j])
        if scores is not None:scored.append((float(scores[0]),j))
    return [{"id":j,"text":texts[j]} for score,j in sorted(scored,key=lambda pair:-pair[0])[:3]]
