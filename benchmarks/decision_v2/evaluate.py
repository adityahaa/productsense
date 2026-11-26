"""CPU inference development comparison. Written outputs contain no customer data."""
import argparse
import hashlib
import json
import statistics
import sys
import time
from pathlib import Path

from sklearn.metrics import classification_report, confusion_matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from app.local_evidence import NEGATION, LocalIndex, terms
from fetch_models import MODELS
from app.nli import LocalNLI

LABELS = ["entailment","contradiction","neutral"]


def lexical(premise, hypothesis):
    # Deliberately simple experimental baseline, never used to declare support in the app.
    index = LocalIndex([dict(id="S",text=premise)])
    sim = index.similarity(terms(premise),terms(hypothesis))
    if sim < .45:
        return "neutral"
    return "contradiction" if bool(NEGATION.search(premise)) != bool(NEGATION.search(hypothesis)) else "entailment"


def run(folder):
    fixture = HERE/"pilot.json"
    rows = json.loads(fixture.read_text())
    truth = [r[3] for r in rows]
    report = {"sample":"Constructed development examples, six premises with three related claims each.",
              "sha256":hashlib.sha256(fixture.read_bytes()).hexdigest(),"order":LABELS, "conditions":{}}
    for alias in ("lexical",*MODELS):
        start = time.perf_counter()
        fn = lexical if alias == "lexical" else LocalNLI(folder/alias,alias)
        setup = time.perf_counter()-start
        predictions,latencies = [],[]
        for _,premise,claim,_ in rows:
            start=time.perf_counter()
            predictions.append(fn(premise,claim))
            latencies.append((time.perf_counter()-start)*1000)
        report["conditions"][alias] = dict(setup_seconds=setup,median_pair_ms=statistics.median(latencies),
            max_pair_ms=max(latencies),predictions=predictions,abstentions=predictions.count("abstain"),
            metrics=classification_report(truth,predictions,labels=LABELS,output_dict=True,zero_division=0),
            confusion=confusion_matrix(truth,predictions,labels=LABELS+["abstain"]).tolist())
    return report


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("models",type=Path)
    args=p.parse_args()
    result=run(args.models)
    (HERE/"pilot_results.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    for name,r in result["conditions"].items():
        print(name, r["metrics"]["macro avg"]["f1-score"],r["median_pair_ms"])
