"""CPU-only local generation feasibility. Synthetic approved briefs; one fixed run per model/case."""
import argparse
import json
import re
import subprocess
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
CASES={
 "invoices":(["F1: The auditor wants to download invoices in CSV format.","F2: The analyst needs column headers in downloaded invoice records."],"CSV only. Exclude PDF; do not specify a latency target."),
 "drafts":(["F1: Travelers lose a draft when the connection drops.","F2: A draft should stay on this device until I choose to send it."],"Preserve the local draft. No automatic upload. No storage duration has been agreed.")
}
HEADINGS=["Problem","Users","Goals","Non-goals","Success metrics","Requirements","Stories","Acceptance criteria","Edge cases","Non-functional requirements","Dependencies","Risks","Assumptions","Open questions","MVP scope"]


def run(directory):
    outdir=HERE/"generation_captured"
    outdir.mkdir(exist_ok=True)
    report={}
    for model in ("smol","qwen"):
        for case,(evidence,scope) in CASES.items():
            key=model+"-"+case
            saved=outdir/(key+".json")
            if saved.exists():
                report[key]=json.loads(saved.read_text(encoding="utf-8"))["measurements"]
                continue
            instruction="Write a concise complete PRD for this approved test scope. Use one Markdown ## heading per section in this order: "+", ".join(HEADINGS)+". Link each numbered requirement R1, R2 to [F1] or [F2] or label Proposal. Write AC1 (R1) and AC2 (R2) with observable outcomes. Keep information gaps explicit. Do not invent numbers or present suggestions as facts."
            prompt="<|im_start|>system\n"+instruction+"<|im_end|>\n<|im_start|>user\nEvidence:\n"+"\n".join(evidence)+"\nApproved scope: "+scope+"<|im_end|>\n<|im_start|>assistant\n"
            cmd=[str(directory/"cpu/llama-completion.exe"),"-m",str(directory/(model+".gguf")),"-p",prompt,"-n","1200","-c","4096","-t","4","-ngl","0","--seed","27","--temp","0","--no-conversation","--no-display-prompt","--simple-io"]
            start=time.perf_counter()
            run=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,encoding="utf-8",errors="replace",timeout=600,check=True)
            elapsed=time.perf_counter()-start
            raw=run.stdout
            headings={m.strip().casefold() for m in re.findall(r"^##\s+(.+)$",raw,re.M)}
            ids=set(re.findall(r"\[(F\d+)\]",raw))
            metrics=dict(elapsed_seconds=round(elapsed,2),characters=len(raw),exact_headings=sum(h.lower() in headings for h in HEADINGS),
                         expected_headings=len(HEADINGS),cited_ids=sorted(ids),unknown_ids=sorted(ids-{"F1","F2"}),
                         ac_to_r_links=len(re.findall(r"\bAC\d+\s*\(R\d+\)",raw)),exit=run.returncode)
            saved.write_text(json.dumps(dict(model=model,case=case,prompt=prompt,output=raw,measurements=metrics),indent=2)+"\n",encoding="utf-8")
            report[key]=metrics
            print(key,metrics,flush=True)
    (HERE/"generation_captured_results.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    run(p.parse_args().directory.resolve())
