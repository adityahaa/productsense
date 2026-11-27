"""Optional quantized sentence embeddings. Local files only; no model downloads at runtime."""
from functools import lru_cache
from hashlib import file_digest
from pathlib import Path
from threading import Lock

HASHES = {"model_quantized.onnx":"afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
          "tokenizer.json":"da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0"}
BGE = {"model_quantized.onnx":"6c9c6101a956d62dfb5e7190c538226c0c5bb9cb27b651234b6df063ee7dbfe4",
       "tokenizer.json":"d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"}
slot = Lock()


class SentenceEncoder:
    def __init__(self, folder, model='minilm'):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.model_name = model
        for name,digest in {'minilm': HASHES, 'bge': BGE}[model].items():
            with (Path(folder)/name).open("rb") as f:
                if file_digest(f,"sha256").hexdigest()!=digest:
                    raise ValueError("Encoder integrity check failed.")
        self.tokenizer = Tokenizer.from_file(str(Path(folder)/"tokenizer.json"))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()
        options=ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.model = ort.InferenceSession(str(Path(folder)/"model_quantized.onnx"),sess_options=options,
                                          providers=["CPUExecutionProvider"])

    def similarities(self, rows):
        import numpy as np
        encoded = self.tokenizer.encode_batch([r["text"] for r in rows])
        if any(len(seq.ids)>256 for seq in encoded):
            raise ValueError("At least one report exceeds the encoder input window.")
        vectors = []
        for i in range(0,len(rows),4):
            batch = encoded[i:i+4]
            n = max(len(seq.ids) for seq in batch)
            inputs = {}
            for key,attr in (("input_ids","ids"),("attention_mask","attention_mask"),("token_type_ids","type_ids")):
                values = [getattr(seq,attr) for seq in batch]
                inputs[key] = np.asarray([v+[0]*(n-len(v)) for v in values],dtype=np.int64)
            hidden = self.model.run(["last_hidden_state"],inputs)[0]
            mask = inputs["attention_mask"][:,:,None]
            pooled = hidden[:,0,:] if self.model_name=="bge" else (hidden*mask).sum(axis=1)/mask.sum(axis=1)
            vectors.extend(pooled / np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-12))
        return {frozenset((a["id"],b["id"])): float(np.dot(vectors[i],vectors[j]))
                for i,a in enumerate(rows) for j,b in enumerate(rows) if i<j}


@lru_cache(maxsize=1)
def load_encoder(folder):
    return SentenceEncoder(folder)
