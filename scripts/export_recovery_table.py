"""Export existing recovery summaries as one public TSV; never fit or simulate."""
import argparse,csv,json
from pathlib import Path
def export(source,target):
    summaries=sorted(source.glob("G*/summary.json"))
    if len(summaries)!=1600:raise ValueError("Expected the completed 1600-history study")
    if target.exists():raise FileExistsError(target)
    with target.open("x",encoding="utf-8",newline="") as stream:
        writer=None
        for path in summaries:
            r=json.loads(path.read_text(encoding="utf-8"))
            for fit in r["fits"]:
                own=fit["model"]==r["model"]
                row=dict(sequence=r["id"],generator=r["model"],task="REW" if r["context"]==1 else "PUN",
                    point=r["point"],repeat=r["repeat"],true_parameters=json.dumps(r["active"]),
                    fitted_model=fit["model"],estimates=json.dumps(fit["estimated"]),nll=fit["nll"],
                    aic=fit["aic"],bic=fit["bic"],quality=fit["status"],
                    boundary=json.dumps(fit["boundary"]),restarts=fit["restarts"],successful_starts=fit["successes"],
                    comparison=r["comparison_status"],aic_winners=json.dumps(r["winners"]["aic"]),
                    bic_winners=json.dumps(r["winners"]["bic"]),
                    q_rmse=r["recovery"]["q_rmse"] if own and r["recovery"] else "",
                    pe_rmse=r["recovery"]["pe_rmse"] if own and r["recovery"] else "",
                    probability_rmse=r["recovery"]["probability_rmse"] if own and r["recovery"] else "")
                if writer is None:writer=csv.DictWriter(stream,fieldnames=list(row),delimiter="\t");writer.writeheader()
                writer.writerow(row)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input-dir",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();export(a.input_dir,a.output)
if __name__=="__main__":main()
