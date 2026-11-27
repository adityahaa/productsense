import sys,time,json
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]),str(HERE.parents[1]/"benchmarks/review_v2")]
from generation import CASES
from app.bound_draft import generate

if __name__=="__main__":
    folder=Path(sys.argv[1]).resolve()
    dest=HERE/"bound_results_reproduction.json"
    if dest.exists():raise SystemExit("Reproduction already saved.")
    samples=[]
    for model in ("smol","qwen"):
        for case,(evidence,scope) in CASES.items():
            for line in evidence:
                key,text=line.split(": ",1)
                start=time.monotonic()
                try: result=generate(folder,key,text,scope,model)
                except Exception as e:result={"error":type(e).__name__}
                samples.append(dict(model=model,case=case,seconds=round(time.monotonic()-start,2),result=result))
                print(model,case,key,result.get("source_id","failed"),flush=True)
    dest.write_text(json.dumps(samples,indent=2))
