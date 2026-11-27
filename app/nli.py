"""Optional local-only ONNX inference. No network, downloads, tracing or remote code."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from threading import Lock

FILES = {
    "mobilebert": {"model_quantized.onnx": "1dc36bc1f41b1d1da9e8f28f69f8dc6fa316410b2cde057756ddfb7083a48021",
                   "config.json":"93b1698798a8ff921b49c40d3afa7584342b94b06fde7851d342134eadaf61c7"},
    "distilbert": {"model_quantized.onnx":"5b7e374d8d1e44149fafa498efe80166f740914b3e53bcfa6115fb3ecaca0945",
                   "config.json":"7d897374b56613fb8579c623dd89bbc01ab9795612b3d1d546cd5658232a5c7a"},
}
TOKENIZER_HASH = "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"
inference_slot = Lock()


class LocalNLI:
    def __init__(self, folder, alias):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        for name,digest in {**FILES[alias],"tokenizer.json":TOKENIZER_HASH}.items():
            with (folder/name).open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                    raise ValueError("Model files failed integrity verification.")
        self.tokenizer = Tokenizer.from_file(str(folder/"tokenizer.json"))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()
        self.labels = json.loads((folder/"config.json").read_text())["id2label"]
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        self.model = ort.InferenceSession(str(folder/"model_quantized.onnx"), sess_options=opts,
                                          providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.model.get_inputs()}

    def predict(self, premise, hypothesis):
        import numpy as np
        e = self.tokenizer.encode(premise,hypothesis)
        if len(e.ids) > 512 or not premise.strip() or not hypothesis.strip():
            return "abstain", 0.0
        fields = dict(input_ids=e.ids,attention_mask=e.attention_mask,token_type_ids=e.type_ids)
        inputs = {k:np.asarray([v],dtype=np.int64) for k,v in fields.items() if k in self.inputs}
        scores = self.model.run(None,inputs)[0][0]
        if not np.isfinite(scores).all():return "abstain",0.0
        ranked=np.argsort(scores)
        return self.labels[str(int(ranked[-1]))].lower(),float(scores[ranked[-1]]-scores[ranked[-2]])

    def __call__(self,premise,hypothesis):
        return self.predict(premise,hypothesis)[0]


@lru_cache(maxsize=1)
def load_mobilebert(folder):
    return LocalNLI(Path(folder),"mobilebert")


def install_nli(app, get, folder):
    """Never registered in public mode. No client-controlled paths, prompts or models."""
    from fastapi import HTTPException
    from .evidence import inference_claim, references, requirements, without_server_register
    @app.post("/api/sessions/{sid}/requirements/{rid}/nli/{source_id}")
    def classify(sid: str, rid: str, source_id: str):
        current = get(sid)
        lines = [line for key,line in requirements(without_server_register(current.get("prd_markdown") or "")) if key==rid]
        if len(lines) != 1:
            raise HTTPException(409, "Select a unique requirement in the saved PRD.")
        line = lines[0]
        source = next((r for r in current["feedback"] if r["id"]==source_id),None)
        if not source or source_id not in {key for key,_ in references(line)}:
            raise HTTPException(404, "Select a source cited by this requirement.")
        claim = inference_claim(line, rid, {r["id"] for r in current["feedback"]})
        if not inference_slot.acquire(blocking=False):
            raise HTTPException(429,"A local inference is running. Try again when it finishes.")
        try:
            label = load_mobilebert(folder)(source.get("source_excerpt") or source["text"], claim)
        except (ImportError, OSError, ValueError, RuntimeError):
            raise HTTPException(503, "Local inference unavailable. Check the optional CPU dependencies and pinned model files. Wording checks still work.") from None
        finally:
            inference_slot.release()
        return {"label":label, "model":"MobileBERT MNLI · quantized CPU", "claim":claim}
