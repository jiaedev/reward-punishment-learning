"""Read-only recovery audit and figures from completed frozen full-study outputs."""
import json
import argparse
import math
from collections import Counter
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from recovery_pilot import save,digest,replay,generate
from fit_q_learning import full_parameters,specification
from q_learning import q_learning

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"results/stage6-recovery-full"
MODELS=(1,2,4,5)


def main():
    global OUT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir",type=Path,required=True)
    args=parser.parse_args();OUT=args.input_dir.resolve()
    if any((OUT/name).exists() for name in ("audit.json","parameter_recovery.png","model_recovery.png")):
        raise FileExistsError("Refusing to replace existing audit or figures")
    result=json.loads((OUT/"aggregate.json").read_text())
    rows=[json.loads(p.read_text()) for p in sorted(OUT.glob("G*/summary.json"))]
    assert len(rows)==1600
    audit=dict(baseline_failure_starts=[],pending_fits=[],max_selected_nll_error=0.,
               max_replay_error=0.,single_action=[],single_feedback=[],baseline_runs=0,
               descriptive_scope="No global optimum or scientific validity certification")
    per_model={}
    for row in rows:
        folder=OUT/row["id"]
        seq=json.loads((folder/"sequence.json").read_text())
        recreated=generate(seq["parameters"],seq["model"],seq["context"],seq["repeat"],point=row["point"])
        assert seq==recreated
        a,f,truth,check=replay(seq)
        assert check["status"]=="passed"
        audit["max_replay_error"]=max(audit["max_replay_error"],*check["max_errors"].values())
        if len(set(a))==1:audit["single_action"].append(row["id"])
        if len(set(f))==1:audit["single_feedback"].append(row["id"])
        for brief in row["fits"]:
            model=brief["model"]
            sub=folder/f"M{model}"
            if row["reused_pilot"]:
                reference=json.loads((sub/"pilot_reference.json").read_text())
                sub=ROOT/reference["pilot_path"]
                assert digest(sub/"baseline.json")==reference["baseline_sha256"]
                assert digest(sub/"review.json")==reference["review_sha256"]
            baseline=json.loads((sub/"baseline.json").read_text())
            review=json.loads((sub/"review.json").read_text())
            assert baseline["n_starts"]==10
            for run in baseline["runs"]:
                audit["baseline_runs"]+=1
                if not run["optimizer_success"]:
                    audit["baseline_failure_starts"].append(dict(sequence=row["id"],model=model,
                        start=run["start_index"],status=run["status"],message=run["message"]))
            if review.get("selected"):
                selected=review["selected"]
                p=full_parameters(selected["parameters_active"],model)
                observed=q_learning(p,model,a,f,row["context"]).negative_log_likelihood
                error=abs(observed-selected["nll"])
                audit["max_selected_nll_error"]=max(audit["max_selected_nll_error"],error)
                assert error<1e-9
                k=len(specification(model)[1])
                assert abs(review["aic"]-(2*observed+2*k))<1e-9
                assert abs(review["bic"]-(2*observed+k*np.log(280)))<1e-9
            if review["status"]!="finite_diagnostics_passed":
                last=review["checks"][-1] if review.get("checks") else None
                audit["pending_fits"].append(dict(sequence=row["id"],model=model,status=review["status"],
                    final_checks=None if last is None else dict(true_gap=last["true_parameter_nll_gap"],
                    nested_gap=last["nested_m1_nll_gap"],
                    best_probe_delta=last["quality"]["best_probe_delta"],
                    descent=last["quality"]["resolvable_descent_observed"]),
                    restarts=len(review.get("limited_restarts",[]))))
    audit["baseline_failure_count"]=len(audit["baseline_failure_starts"])
    audit["source_manifest_sha256"]=digest(OUT/"manifest.json")
    audit["audit_script_sha256"]=digest(Path(__file__))
    assert audit["baseline_runs"]==64000
    save(OUT/"audit.json",audit)

    fig,axes=plt.subplots(4,3,figsize=(12,13))
    for i,model in enumerate(MODELS):
        names=specification(model)[1]
        for j in range(3):
            ax=axes[i,j]
            if j>=len(names):ax.axis("off");continue
            for c,color,label in ((1,"#1767a6","REW"),(2,"#d2691e","PUN")):
                selected=[r for r in rows if r["model"]==model and r["context"]==c and r["recovery"]]
                good=[r for r in selected if r["recovery"]["own_fit_status"]=="finite_diagnostics_passed"]
                bad=[r for r in selected if r["recovery"]["own_fit_status"]!="finite_diagnostics_passed"]
                ax.scatter([r["recovery"]["true_active"][j] for r in good],
                           [r["recovery"]["estimated_active"][j] for r in good],s=9,alpha=.25,c=color,label=label)
                ax.scatter([r["recovery"]["true_active"][j] for r in bad],
                           [r["recovery"]["estimated_active"][j] for r in bad],s=15,alpha=.6,c=color,marker="x")
            bound=10 if j==0 else 1
            ax.plot([0,bound],[0,bound],"k--",lw=.8)
            ax.set(xlim=(-.03*bound,1.03*bound),ylim=(-.03*bound,1.03*bound),
                   xlabel="Generating value",ylabel="Estimated value",title=f"M{model}: {names[j]}")
            if i==0 and j==0:ax.legend()
    fig.suptitle("Limited synthetic recovery: 20 histories per point; x = optimizer quality pending")
    fig.tight_layout(rect=(0,0,1,.97))
    fig.savefig(OUT/"parameter_recovery.png",dpi=160);plt.close(fig)

    fig,axes=plt.subplots(2,3,figsize=(13,8))
    for i,k in enumerate(("aic","bic")):
        for j,c in enumerate((None,1,2)):
            data=result["model_recovery"][k] if c is None else result["by_context"][str(c)][k]
            counts=np.array(data["counts"])
            totals=np.array(data["total_by_generator"])
            rates=counts/totals[:,None]
            ax=axes[i,j];ax.imshow(rates,vmin=0,vmax=1,cmap="Blues")
            for x in range(4):
                for y in range(4):
                    ax.text(y,x,f"{counts[x,y]}\n{rates[x,y]:.1%}",ha="center",va="center",
                            color="white" if rates[x,y]>.55 else "black")
            ax.set(xticks=range(4),xticklabels=MODELS,yticks=range(4),yticklabels=MODELS,
                xlabel="Selected model",ylabel="Generating model",
                title=f"{k.upper()} / { {None:'Both tasks',1:'REW',2:'PUN'}[c]}\nPending by row: {data['pending']}")
    fig.suptitle("Model recovery; percentages use all generated histories, including pending")
    fig.tight_layout(rect=(0,0,1,.95))
    fig.savefig(OUT/"model_recovery.png",dpi=160);plt.close(fig)
    print(json.dumps({k:v for k,v in audit.items() if k not in ('baseline_failure_starts','pending_fits')},indent=2))


if __name__=="__main__":
    main()
