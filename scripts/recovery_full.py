"""Frozen 1600-history recovery design with checkpointed, resumable batches.

Run batches serially through one orchestrator; workers own disjoint sequences.
Pilot point=0 repetitions 0..4 are referenced only after compatibility checks.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import hashlib
import os
from pathlib import Path
import time
import numpy as np
import scipy
from recovery_pilot import MODELS, generate, replay, fit_one, save, digest
from fit_q_learning import specification, full_parameters, OPTIONS
from q_learning import q_learning

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"results/stage6-recovery-full"
PILOT=ROOT/"results/stage6-recovery-pilot"
REUSE_PILOT=False

def configure(output,pilot,reuse):
    global OUT,PILOT,REUSE_PILOT
    OUT=Path(output).resolve();PILOT=Path(pilot).resolve();REUSE_PILOT=bool(reuse)


def design():
    anchors=json.loads((ROOT/"results/stage6-sub-s1-trial-v2/summary.json").read_text())["results"]
    points=[]
    for model in MODELS:
        for context,task in ((1,"REW"),(2,"PUN")):
            anchor=next(x for x in anchors if x["model"]==model and x["task"]==task)
            values=[anchor["selected_parameters"][n] for n in specification(model)[1]]
            points.append(dict(model=model,context=context,point=0,active=values,role="sub-s1 anchor"))
            for i,beta in enumerate((.5,4.,9.)):
                for j,alpha in enumerate((.1,.5,.9)):
                    values=[beta,alpha]
                    if model!=1:values.append((.05,.5,.95)[(i+j)%3])
                    points.append(dict(model=model,context=context,point=1+3*i+j,active=values,role="dispersed"))
    return points


def manifest():
    return dict(scope="1600 synthetic histories; no empirical expansion; M3 excluded",
        root_seed=20261111,repetitions=20,trials=280,models=list(MODELS),points=design(),
        schedules=dict(REW=[82,150,225],PUN=[86,160,223]),
        assumptions=["Anonymous A initially .7 / B .3; independent chosen-option Bernoulli outcomes",
                     "C2 actual updates; no reversal reset; no inferred physical shape identity"],
        optimizer_options=OPTIONS,workers_are_execution_only=True,
        seed_rule="[20261111,6,generating_model,context,point,repeat,stream,fitting_model]",
        pilot_inclusion="Reuse checked pilot records" if REUSE_PILOT else "Generate all histories; no private pilot dependency",
        hash_policy="LF-normalized Python source; other files raw SHA256",
        domain_change="Allowed actions 1/2 and raw outcomes 0/1; observed subsets accepted; numerical update body unchanged",
        software=dict(numpy=np.__version__,scipy=scipy.__version__),
        sources={p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest() if p.suffix==".py" else digest(p) for p in [
            Path(__file__),ROOT/"scripts/recovery_pilot.py",ROOT/"scripts/q_learning.py",
            ROOT/"scripts/fit_q_learning.py",ROOT/"scripts/fit_sub_s1_trial.py",
            ROOT/"scripts/validate_q_learning.py",ROOT/"results/stage6-sub-s1-trial-v2/summary.json",
            ROOT/"results/stage6-domain-regression/verification.json"]},
        pilot_manifest_sha256=digest(PILOT/"manifest.json") if REUSE_PILOT else None)


def identify(point,repeat):
    return f"G{point['model']}_C{point['context']}_P{point['point']}_R{repeat:02}"


def winners(fits):
    ok=all(f["status"]=="finite_diagnostics_passed" for f in fits)
    result={}
    for criterion in ("aic","bic"):
        if ok:
            minimum=min(f[criterion] for f in fits)
            eps=64*np.finfo(float).eps*max(1.,abs(minimum))
            result[criterion]=[f["model"] for f in fits if f[criterion]-minimum<=eps]
        else:result[criterion]=None
    return ok,result


def worker(point,repeat):
    folder=OUT/identify(point,repeat)
    folder.mkdir(exist_ok=True)
    if (folder/"summary.json").exists():
        return json.loads((folder/"summary.json").read_text())
    begin=time.perf_counter()
    p=full_parameters(point["active"],point["model"])
    seq=generate(p,point["model"],point["context"],repeat,point=point["point"])
    old=PILOT/f"G{point['model']}_C{point['context']}_R{repeat}"
    reused=REUSE_PILOT and point["point"]==0 and repeat<5
    if reused:
        assert seq==json.loads((old/"sequence.json").read_text())
    if (folder/"sequence.json").exists():
        existing=json.loads((folder/"sequence.json").read_text())
        assert existing==seq
    else:save(folder/"sequence.json",seq)
    a,f,true,check=replay(seq)
    assert check["status"]=="passed"
    if not (folder/"replay.json").exists():save(folder/"replay.json",check)
    seq["point"]=point["point"]  # seed routing metadata, not part of historical sequence payload
    fits=[]
    for model in MODELS:
        sub=folder/f"M{model}";sub.mkdir(exist_ok=True)
        if reused:
            fit=json.loads((old/f"M{model}/review.json").read_text())
            base=json.loads((old/f"M{model}/baseline.json").read_text())
            from recovery_pilot import rng
            r,key=rng(point["model"],point["context"],repeat,3,model,point=0)
            assert base["seed"]==int(r.integers(0,2**32)) and base["options"]==OPTIONS
            assert fit["seed_key"]==key
            selected=fit["selected"]
            observed=q_learning(full_parameters(selected["parameters_active"],model),model,a,f,point["context"])
            assert observed.negative_log_likelihood==selected["nll"]
            for run in base["runs"]:
                if run["parameters_full"] is not None and run["nll"] is not None:
                    nll=q_learning(run["parameters_full"],model,a,f,point["context"]).negative_log_likelihood
                    assert nll==run["nll"]
            reference=dict(pilot_path=str((old/f"M{model}").relative_to(ROOT)),
                           baseline_sha256=digest(old/f"M{model}/baseline.json"),
                           review_sha256=digest(old/f"M{model}/review.json"),exact_compatibility_checked=True)
            if not (sub/"pilot_reference.json").exists():save(sub/"pilot_reference.json",reference)
        elif (sub/"review.json").exists():
            fit=json.loads((sub/"review.json").read_text())
        else:
            fit=fit_one(seq,model,a,f,true.negative_log_likelihood,
                        fits[0].get("selected") if fits else None,sub)
            save(sub/"review.json",fit)
        fits.append(fit)
    own=next(x for x in fits if x["model"]==point["model"])
    recovered=None
    if own.get("selected"):
        active=own["selected"]["parameters_active"]
        trace=q_learning(full_parameters(active,point["model"]),point["model"],a,f,point["context"])
        recovered=dict(true_active=point["active"],estimated_active=active,
            error=(np.array(active)-point["active"]).tolist(),
            q_rmse=float(np.sqrt(np.mean((trace.q_before-true.q_before)**2))),
            pe_rmse=float(np.sqrt(np.mean((trace.prediction_error-true.prediction_error)**2))),
            probability_rmse=float(np.sqrt(np.mean((trace.probabilities-true.probabilities)**2))),
            own_fit_status=own["status"])
    comparable,win=winners(fits)
    item=dict(id=identify(point,repeat),**point,repeat=repeat,reused_pilot=reused,
        generation_replay=check,comparison_status="evaluable" if comparable else "pending",
        winners=win,recovery=recovered,elapsed_seconds=time.perf_counter()-begin,
        fits=[dict(model=x["model"],status=x["status"],successes=x.get("successes",0),
            boundary=x.get("boundary_parameters",[]),restarts=len(x.get("limited_restarts",[])),
            nll=x.get("selected",{}).get("nll"),aic=x.get("aic"),bic=x.get("bic"),
            estimated=x.get("selected",{}).get("parameters_active"),
            nll_spread=x.get("nll_spread"),baseline_elapsed_seconds=x.get("elapsed_seconds"),
            quality_reasons=[dict(descent=y["quality"]["resolvable_descent_observed"],
                true_gap=y["true_parameter_nll_gap"],nested_gap=y["nested_m1_nll_gap"])
                for y in x.get("checks",[])]) for x in fits])
    save(folder/"summary.json",item)
    return item


def summarize():
    rows=[json.loads(p.read_text()) for p in sorted(OUT.glob("G*/summary.json"))]
    assert len(rows)==1600
    assert len({r["id"] for r in rows})==1600
    expected={identify(p,r) for p in design() for r in range(20)}
    assert {r["id"] for r in rows}==expected
    def recovery_stats(sub):
        available=[r for r in sub if r["recovery"] is not None]
        accepted=[r for r in available if r["recovery"]["own_fit_status"]=="finite_diagnostics_passed"]
        def metrics(data):
            if not data:return None
            errors=np.array([r["recovery"]["error"] for r in data])
            estimated=np.array([r["recovery"]["estimated_active"] for r in data])
            true=np.array([r["recovery"]["true_active"] for r in data])
            # Remove point-specific means to describe within-point co-errors.
            centered=errors.copy()
            for point in sorted({r["point"] for r in data}):
                ix=[i for i,r in enumerate(data) if r["point"]==point]
                centered[ix]-=centered[ix].mean(axis=0)
            cov=np.atleast_2d(np.cov(centered,rowvar=False)) if len(data)>1 else np.zeros((errors.shape[1],errors.shape[1]))
            sd=np.sqrt(np.diag(cov));denom=np.outer(sd,sd)
            correlation=np.divide(cov,denom,out=np.zeros_like(cov),where=denom>0)
            return dict(n=len(data),bias=errors.mean(0).tolist(),mae=abs(errors).mean(0).tolist(),
                rmse=np.sqrt((errors**2).mean(0)).tolist(),
                error_quantiles=np.quantile(errors,[0,.05,.25,.5,.75,.95,1],axis=0).tolist(),
                estimate_quantiles=np.quantile(estimated,[0,.05,.25,.5,.75,.95,1],axis=0).tolist(),
                within_point_error_correlation=correlation.tolist(),
                q_rmse_mean=float(np.mean([r["recovery"]["q_rmse"] for r in data])),
                pe_rmse_mean=float(np.mean([r["recovery"]["pe_rmse"] for r in data])),
                probability_rmse_mean=float(np.mean([r["recovery"]["probability_rmse"] for r in data])))
        return dict(total=len(sub),available=metrics(available),quality_passed=metrics(accepted))
    def matrix(data,criterion):
        counts=[[0]*4 for _ in MODELS];pending=[0]*4;ties=[0]*4
        for r in data:
            i=MODELS.index(r["model"]);win=r["winners"][criterion]
            if win is None:pending[i]+=1
            elif len(win)!=1:ties[i]+=1
            else:counts[i][MODELS.index(win[0])]+=1
        totals=[sum(r["model"]==m for r in data) for m in MODELS]
        return dict(counts=counts,pending=pending,ties=ties,total_by_generator=totals,
                    rates_all_histories=[[v/totals[i] if totals[i] else None for v in row] for i,row in enumerate(counts)])
    groups=[];point_groups=[]
    for m in MODELS:
        for c in (1,2):
            sub=[r for r in rows if r["model"]==m and r["context"]==c]
            groups.append(dict(model=m,context=c,parameter_order=specification(m)[1],**recovery_stats(sub)))
            for p in range(10):
                selected=[r for r in sub if r["point"]==p]
                point_groups.append(dict(model=m,context=c,point=p,true_active=selected[0]["active"],
                    recovery=recovery_stats(selected),
                    model_comparison={k:matrix(selected,k) for k in ("aic","bic")},
                    boundary_own=sum(bool(next(f for f in r["fits"] if f["model"]==m)["boundary"]) for r in selected)))
    allfits=[f for r in rows for f in r["fits"]]
    from collections import Counter
    result=dict(scope="Limited synthetic recovery, not validation of participant traits or original task generator",
        sequences=len(rows),fits=len(allfits),reused_pilot=sum(r["reused_pilot"] for r in rows),
        fit_status=dict(Counter(f["status"] for f in allfits)),
        comparison_status=dict(Counter(r["comparison_status"] for r in rows)),
        baseline_successes=sum(f["successes"] for f in allfits),baseline_starts=64000,
        restarts=sum(f["restarts"] for f in allfits),boundary_fit_count=sum(bool(f["boundary"]) for f in allfits),
        boundary_parameter_counts=dict(Counter(f"M{f['model']}:{b}" for f in allfits for b in f["boundary"])),
        pending_ids=[r["id"] for r in rows if r["comparison_status"]=="pending"],
        model_order=list(MODELS),parameter_recovery=groups,point_results=point_groups,
        model_recovery={k:matrix(rows,k) for k in ("aic","bic")},
        by_context={str(c):{k:matrix([r for r in rows if r["context"]==c],k) for k in ("aic","bic")} for c in (1,2)},
        timing=dict(sequence_elapsed_sum=sum(r["elapsed_seconds"] for r in rows),
            batch_records=[json.loads(p.read_text()) for p in sorted(OUT.glob("batch_*.json"))]),
        unique_value_counts=dict(one_action=sum(len(set(t["action"] for t in json.loads((OUT/r["id"]/"sequence.json").read_text())["trials"]))==1 for r in rows)))
    save(OUT/"aggregate.json",result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("parameter_recovery","point_results","timing")},indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch",type=int,choices=range(8))
    parser.add_argument("--workers",type=int,default=12)
    parser.add_argument("--summarize",action="store_true")
    parser.add_argument("--output-dir",type=Path,default=ROOT/"data/derivatives/recovery-full-new")
    parser.add_argument("--pilot-dir",type=Path,help="Optional complete pilot details for verified reuse")
    args=parser.parse_args()
    configure(args.output_dir,args.pilot_dir or PILOT,args.pilot_dir is not None)
    if OUT == (ROOT/"results/stage6-recovery-full").resolve():
        raise ValueError("Historical published outputs are immutable; choose a new output directory")
    OUT.mkdir(parents=True,exist_ok=True)
    contract=manifest()
    if (OUT/"manifest.json").exists():
        assert json.loads((OUT/"manifest.json").read_text())==contract,"Frozen code/design changed; do not resume"
    else:save(OUT/"manifest.json",contract)
    if args.summarize:
        summarize();return
    assert args.batch is not None and 1<=args.workers<=24
    points=design()
    # One generator/context pair (10 points x 20 histories) per reproducible batch.
    batch_points=points[args.batch*10:(args.batch+1)*10]
    jobs=[(p,r) for p in batch_points for r in range(20)]
    pending=[(p,r) for p,r in jobs if not (OUT/identify(p,r)/"summary.json").exists()]
    if not pending:
        print("Batch already complete; no fit repeated");return
    start=time.perf_counter()
    # One orchestrator per output tree; disjoint worker directories, no shared writes.
    with ProcessPoolExecutor(max_workers=args.workers,initializer=configure,
                             initargs=(str(OUT),str(PILOT),REUSE_PILOT)) as pool:
        futures={pool.submit(worker,p,r):identify(p,r) for p,r in pending}
        for i,future in enumerate(as_completed(futures),1):
            try:result=future.result()
            except Exception as exc:
                for f in futures:f.cancel()
                raise RuntimeError(f"Stopped affected batch at {futures[future]}") from exc
            if i%10==0 or i==len(pending):
                print(f"batch {args.batch}: {i}/{len(pending)} newly completed; {result['comparison_status']}",flush=True)
    stamp=time.time_ns()
    save(OUT/f"batch_{args.batch}_{stamp}.json",dict(batch=args.batch,workers=args.workers,
        newly_completed=len(pending),previously_complete=200-len(pending),wall_seconds=time.perf_counter()-start))
    print("Batch complete",flush=True)


if __name__=="__main__":
    main()
