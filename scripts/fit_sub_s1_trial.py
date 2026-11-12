"""Restricted sub-s1 C2 trial fits and bounded optimizer-quality diagnostics.

Use only researcher-approved anonymous supplied actions and complete task order.
M3 is deliberately unavailable. No EEG or original saved fit is consumed.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import scipy
from scipy.io import loadmat
from scipy.optimize import minimize

from fit_q_learning import OPTIONS, fit_multistart, full_parameters, objective, specification
from q_learning import q_learning
from validate_q_learning import decimal_reference


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def dump(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")


def write_rows(path, values):
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(values[0]), delimiter="\t")
        w.writeheader()
        w.writerows(values)


def source_nll(active, model, a, feedback, context):
    """Independent scalar C2 transcription for bounded non-Time parameters."""
    p = full_parameters(active, model)
    beta, alpha, decay, coupling, _ = p
    q = [float(1-context), float(1-context)]
    terms = []
    for action, raw in zip(a, feedback):
        chosen = int(action)-1
        reward = float(raw)-(context-1)
        weights = [math.exp(beta*x) for x in q]
        terms.append(-math.log(weights[chosen]/sum(weights)))
        error = reward-q[chosen]
        q[chosen] += alpha*error
        other = 1-chosen
        if model == 2:
            opposite = 1-reward if context == 1 else -1-reward
            q[other] += coupling*alpha*(opposite-q[other])
        elif model == 5 or (model == 4 and raw == 1):
            q[other] = ((1-decay)*q[other] if context == 1
                        else (1-decay)*(1+q[other])-1)
    return math.fsum(terms)


def quality(active, model, a, f, context):
    """Finite feasible probes are diagnostics, not universal quality cutoffs."""
    x = np.asarray(active, dtype=float)
    _, names, bounds = specification(model)
    value = objective(x, model, a, f, context)
    independent = source_nll(x, model, a, f, context)
    decimal = decimal_reference(full_parameters(x, model), model, a, f, context, None)["negative_log_likelihood"]
    assert np.isclose(value, decimal, atol=1e-9, rtol=1e-11)
    assert np.isclose(independent, decimal, atol=1e-9, rtol=1e-11)
    # A floating-point comparison resolution, NOT a statistical acceptance rule.
    resolution = 64*np.finfo(float).eps*max(1., abs(value), abs(independent), abs(decimal))
    gradients = []
    probes = []
    for scale in [1e-5, 1e-6]:
        g = []
        for j, (lo, hi) in enumerate(bounds):
            h = scale*max(1., abs(x[j]))
            left, right = x.copy(), x.copy()
            left[j] = max(lo, x[j]-h)
            right[j] = min(hi, x[j]+h) if hi is not None else x[j]+h
            l, r = source_nll(left, model, a, f, context), source_nll(right, model, a, f, context)
            g.append((r-l)/(right[j]-left[j]))
            for candidate, evaluated, sign in [(left,l,"minus"), (right,r,"plus")]:
                if not np.array_equal(candidate,x):
                    probes.append(dict(kind="coordinate",parameter=names[j],scale=scale,direction=sign,
                                       parameters=candidate.tolist(),nll=evaluated,delta=evaluated-independent))
        gradients.append(dict(scale=scale, gradient=g))
        g = np.array(g)
        direction = -g / max(1., float(np.max(abs(g))))
        candidate = x + scale*direction
        for j, (lo, hi) in enumerate(bounds):
            candidate[j] = max(lo, candidate[j]) if hi is None else np.clip(candidate[j],lo,hi)
        if not np.array_equal(candidate,x):
            v = source_nll(candidate,model,a,f,context)
            probes.append(dict(kind="projected_gradient_direction",scale=scale,
                               parameters=candidate.tolist(),nll=v,delta=v-independent))
    projected = []
    for item in gradients:
        g = np.array(item["gradient"])
        # Unit-step projected-gradient mapping handles exact/near-bound points
        # without treating an outward raw gradient as a feasible descent.
        mapped = x-g
        for j,(lo,hi) in enumerate(bounds):
            mapped[j] = max(lo,mapped[j]) if hi is None else np.clip(mapped[j],lo,hi)
        projected.append(dict(scale=item["scale"],mapping=(x-mapped).tolist(),
                              max_abs=float(np.max(abs(x-mapped)))))
    improving = [p for p in probes if p["delta"] < -resolution]
    return dict(nll=value,independent_scalar_nll=independent,decimal_nll=decimal,
                independent_gradients=gradients,projected_gradient_mappings=projected,
                comparison_resolution=resolution,
                resolution_rule="64*float64_eps*max(1,abs(NLL representations)); numerical resolution only",
                probes=probes,resolvable_descent_observed=bool(improving),
                best_probe_delta=min((p["delta"] for p in probes),default=0),
                interpretation="Finite probes do not prove global optimality or parameter identifiability; no-descent is limited to these steps.")


def restart(active, model, a, f, context, source_start):
    config = dict(OPTIONS, ftol=1e-13, gtol=1e-7)
    result = minimize(lambda x: objective(x,model,a,f,context),np.array(active),
                      method="L-BFGS-B",jac=None,bounds=specification(model)[2],options=config)
    checked = objective(result.x,model,a,f,context)
    assert np.isclose(checked,result.fun,atol=1e-9,rtol=1e-11)
    return dict(source_start=source_start,start_active=list(active),options=config,
                parameters_active=result.x.tolist(),nll=checked,software_success=bool(result.success),
                status=int(result.status),nit=int(result.nit),nfev=int(result.nfev),
                message=str(result.message),gradient=np.asarray(result.jac).tolist(),
                quality=quality(result.x,model,a,f,context),
                role="Limited restart of observed descent only; separate from baseline ten-start result")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",action="store_true",required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parent.parent
    out=root/"results/stage6-sub-s1-trial-v2"
    if out.exists():
        raise FileExistsError("Refusing to overwrite existing sub-s1 trial fits")
    config=json.loads((root/"config.local.json").read_text())
    data=Path(config["data_root"]);data=data if data.is_absolute() else root/data
    matpath=data/"code/Data/RevEx1_behavioralData.mat"
    trialpath=root/"data/derivatives/sub-s1/trials.tsv"
    linkpath=root/"data/derivatives/sub-s1/linked_trials.tsv"
    previous={p:(p.stat().st_size,p.stat().st_mtime_ns) for folder in [root/"data/derivatives/sub-s1",root/"results"] for p in folder.rglob("*") if p.is_file()}
    rawstat=(matpath.stat().st_size,matpath.stat().st_mtime_ns)
    trials=rows(trialpath);linked=rows(linkpath)
    assert len(trials)==len(linked)==560
    key=lambda r:(r["participant_id"],r["task"],r["trial_number"])
    assert [key(r) for r in trials]==[key(r) for r in linked]
    variables=["REW_action","PUN_action","REW_feedback","PUN_feedback"]
    mat=loadmat(matpath,variable_names=variables)
    inputs={}
    freeze=[]
    for task,context in [("REW",1),("PUN",2)]:
        selected=[r for r in trials if r["task"]==task]
        assert len(selected)==280 and [int(r["trial_number"]) for r in selected]==list(range(1,281))
        assert all(r["participant_id"]=="sub-s1" and r["mat_cell_number_1based"]=="1" for r in selected)
        a=np.array([float(r["mat_action"]) for r in selected])
        f=np.array([float(r["mat_feedback"]) for r in selected])
        assert np.array_equal(a,np.asarray(mat[task+"_action"][0,0]).ravel())
        assert np.array_equal(f,np.asarray(mat[task+"_feedback"][0,0]).ravel())
        assert np.array_equal(f,[int(r["feedback_event_binary"]) for r in selected])
        assert np.array_equal(np.unique(a),[1,2]) and np.array_equal(np.unique(f),[0,1])
        inputs[task]=(a.astype(np.int64),f.astype(np.int64),context)
        for r,l in zip(selected,[r for r in linked if r["task"]==task]):
            freeze.append(dict(participant_id="sub-s1",task=task,trial=int(r["trial_number"]),
                               mat_cell_1based=1,anonymous_action=int(r["mat_action"]),raw_feedback=int(r["mat_feedback"]),
                               preselection_extra_present=l["preselection_extra_present"],
                               source="code/Data/RevEx1_behavioralData.mat",feedback_sample=r["feedback_sample"]))
    out.mkdir()
    write_rows(out/"input_trials.tsv",freeze)
    manifest=dict(scope="Researcher-authorized restricted sub-s1 C2 reproduction; not final scientific adoption",
                  assumptions=["Actions 1/2 are supplied anonymous option indices, not independently validated shape identities",
                               "All 280 trials per task kept in supplied order; no practice/missing-response/trial exclusion",
                               "C2 decay equation; O3 retained; no original saved fit used as ground truth",
                               "M3 actual fitting withheld; no intervals supplied to any fit"],
                  versions=dict(python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__),
                  seeds="20261111 + 10*model + context; same policy as synthetic validation",
                  baseline_options=OPTIONS,
                  quality_policy="Describe software success, independently checked NLL, bounds, gradients and finite feasible probes separately. Resolution is numeric, not a research standard. At most two limited restarts per model/context with observed descent.",
                  input_sha256={"trials.tsv":sha(trialpath),"linked_trials.tsv":sha(linkpath),
                                "code/Data/RevEx1_behavioralData.mat":sha(matpath),
                                "code/Q_learning.m":sha(data/"code/Q_learning.m"),
                                "code/RevEx1_modelfit.m":sha(data/"code/RevEx1_modelfit.m")},
                  code_sha256_lf={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                  for p in [Path(__file__),root/"scripts/fit_q_learning.py",root/"scripts/q_learning.py",root/"scripts/validate_q_learning.py"]})
    prior=root/"results/stage6-sub-s1-trial"
    prior_manifest=json.loads((prior/"manifest.json").read_text()) if (prior/"manifest.json").exists() else None
    manifest["prior_partial_run"] = dict(path="results/stage6-sub-s1-trial",failure="Independent Decimal helper required integer indices; action representation corrected without value changes",baseline_reuse="Only matching input and kernel/optimizer hashes; all old files preserved") if prior_manifest else None
    dump(out/"manifest.json",manifest)
    summary=[];halted=None
    for model in [1,5,2,4]:
        for task in ["REW","PUN"]:
            a,f,context=inputs[task];before=(a.copy(),f.copy())
            print(f"Fitting M{model} {task} with ten starts",flush=True)
            previous_fit=prior/f"M{model}_{task}_baseline.json"
            if previous_fit.exists() and prior_manifest:
                assert prior_manifest["input_sha256"]==manifest["input_sha256"]
                for name in ["scripts/q_learning.py","scripts/fit_q_learning.py"]:
                    assert prior_manifest["code_sha256_lf"][name]==manifest["code_sha256_lf"][name]
                fit=json.loads(previous_fit.read_text())
                assert fit["model"]==model and fit["context"]==context and fit["seed"]==20261111+10*model+context
                print("  Reusing preserved baseline after exact input/kernel checks",flush=True)
            else:
                fit=fit_multistart(model,a,f,context,seed=20261111+10*model+context)
            dump(out/f"M{model}_{task}_baseline.json",fit)
            diagnosed=[]
            for run in fit["runs"]:
                q=None if run["parameters_active"] is None else quality(run["parameters_active"],model,a,f,context)
                diagnosed.append(dict(start_index=run["start_index"],quality=q))
            dump(out/f"M{model}_{task}_diagnostics.json",diagnosed)
            if fit["best_start_index"] is None:
                halted=f"M{model} {task}: all baseline starts failed"
                break
            chosen=next(r for r in fit["runs"] if r["start_index"]==fit["best_start_index"])
            selected=dict(origin="baseline",start_index=chosen["start_index"],
                          active=chosen["parameters_active"],nll=chosen["nll"],
                          quality=diagnosed[chosen["start_index"]]["quality"],
                          software_success=chosen["optimizer_success"],message=chosen["message"])
            # Refine only diagnosed stalls; prioritize the baseline-selected run,
            # then one other stalled run with the lowest NLL. No new random starts.
            stalled=[r for r in fit["runs"] if r["parameters_active"] is not None
                     and diagnosed[r["start_index"]]["quality"]["resolvable_descent_observed"]]
            stalled.sort(key=lambda r:(r["start_index"]!=fit["best_start_index"],r["nll"]))
            refinements=[]
            for run in stalled[:2]:
                print(f"  Limited restart of observed descent: start {run['start_index']}",flush=True)
                extra=restart(run["parameters_active"],model,a,f,context,run["start_index"])
                refinements.append(extra)
                if extra["software_success"] and extra["nll"]<selected["nll"]:
                    selected=dict(origin="limited_restart",start_index=run["start_index"],
                                  active=extra["parameters_active"],nll=extra["nll"],quality=extra["quality"],
                                  software_success=True,message=extra["message"])
            dump(out/f"M{model}_{task}_review.json",dict(selected=selected,limited_restarts=refinements,
                   baseline_best_nll=fit["best_nll"],
                   scientific_adoption="undecided; no recovery/psychological interpretation established"))
            assert np.array_equal(a,before[0]) and np.array_equal(f,before[1])
            computed=q_learning(full_parameters(selected["active"],model),model,a,f,context)
            values=[]
            for i in range(280):
                values.append(dict(participant_id="sub-s1",task=task,trial=i+1,
                    anonymous_action=int(a[i]),raw_feedback=int(f[i]),reinforcement=computed.reinforcement[i],
                    q_before_A=computed.q_before[i,0],q_before_B=computed.q_before[i,1],
                    q_after_A=computed.q_after[i,0],q_after_B=computed.q_after[i,1],
                    chosen_q=computed.chosen_q[i],prediction_error=computed.prediction_error[i],
                    probability_A=computed.probabilities[i,0],probability_B=computed.probabilities[i,1],
                    chosen_log_probability=computed.log_probabilities[i,int(a[i])-1],
                    scientific_adoption="undecided"))
            assert np.isclose(-sum(x["chosen_log_probability"] for x in values),selected["nll"],atol=1e-9,rtol=1e-11)
            write_rows(out/f"M{model}_{task}_trials.tsv",values)
            good=[r["nll"] for r in fit["runs"] if r["eligible"]]
            names=fit["active_parameter_order"];bounds=specification(model)[2]
            summary.append(dict(model=model,task=task,baseline_successes=fit["success_count"],
                 baseline_nll_min=min(good),baseline_nll_max=max(good),baseline_nll_spread=max(good)-min(good),
                 baseline_descent_candidates=len(stalled),limited_restarts=len(refinements),
                 selected_origin=selected["origin"],selected_parameters=dict(zip(names,selected["active"])),
                 selected_nll=selected["nll"],selected_message=selected["message"],
                 selected_descent_detected=selected["quality"]["resolvable_descent_observed"],
                 selected_best_probe_delta=selected["quality"]["best_probe_delta"],
                 selected_numeric_resolution=selected["quality"]["comparison_resolution"],
                 selected_boundary_parameters=[name for name,x,(lo,hi) in zip(names,selected["active"],bounds)
                    if abs(x-lo)<=1e-7 or (hi is not None and abs(x-hi)<=1e-7)],
                 status="restricted_trial_result_pending_scientific_adoption"))
            print(json.dumps(summary[-1]),flush=True)
            if selected["quality"]["resolvable_descent_observed"]:
                halted=f"M{model} {task}: selected result retains resolvable descent after bounded review; subsequent fits held"
                break
        if halted:
            break
    assert all((p.stat().st_size,p.stat().st_mtime_ns)==s for p,s in previous.items())
    assert (matpath.stat().st_size,matpath.stat().st_mtime_ns)==rawstat
    dump(out/"summary.json",dict(results=summary,halted=halted,m3_fitted=False,
         previous_inputs_unchanged_by_size_mtime=True,trial_exclusions=0,
         scope="Restricted technical fits, not model selection or recovered traits"))
    print("Completed bounded trial fitting; halt:",halted,flush=True)


if __name__=="__main__":
    main()
