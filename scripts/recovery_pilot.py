"""Approved 40-sequence C2 recovery pilot; no full recovery or empirical fits.

Anonymous A/B and independent Bernoulli outcomes are simulation assumptions.
The unchanged kernel's observed-domain restrictions are retained explicitly.
"""
import argparse
import csv
import hashlib
import json
import time
import os
import uuid
from pathlib import Path

import numpy as np
import scipy

from q_learning import q_learning
from fit_q_learning import fit_multistart, full_parameters, specification, OPTIONS
from fit_sub_s1_trial import quality, restart, source_nll

MODELS = (1, 2, 4, 5)
ROOT_SEED = 20261111


def save(path, value):
    if path.exists():
        raise FileExistsError(path)
    temporary = path.with_name(path.name+"."+uuid.uuid4().hex+".partial")
    with temporary.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.rename(temporary, path)  # Windows refuses replacement of an existing target.


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rng(model, context, repeat, stream, fit_model=0, point=0):
    key = [ROOT_SEED, 6, model, context, point, repeat, stream, fit_model]
    return np.random.default_rng(np.random.SeedSequence(key)), key


def generate(parameters, model, context, repeat, point=0):
    """Use independent choice/outcome uniforms and C2 pre-choice/update order."""
    choice_rng, choice_key = rng(model, context, repeat, 1, point=point)
    outcome_rng, outcome_key = rng(model, context, repeat, 2, point=point)
    uc, uf = choice_rng.random(280), outcome_rng.random(280)
    beta, alpha, gamma, kappa, _ = parameters
    q = np.full(2, float(1-context))
    reversals = [82, 150, 225] if context == 1 else [86, 160, 223]
    records = []
    for i in range(280):
        phase = sum(i >= boundary for boundary in reversals)
        pa = 0.7 if phase % 2 == 0 else 0.3
        logits = beta*(q-q.max())
        lp = logits-np.logaddexp(logits[0], logits[1])
        probability = np.exp(lp)
        option = 0 if uc[i] < probability[0] else 1
        chance = pa if option == 0 else 1-pa
        raw = int(uf[i] < chance)
        reward = raw-(context-1)
        before = q.copy()
        pe = reward-q[option]
        q[option] += alpha*pe
        other = 1-option
        if model == 2:
            opposite = 1-reward if context == 1 else -1-reward
            q[other] += kappa*alpha*(opposite-q[other])
        elif model == 5 or (model == 4 and raw == 1):
            q[other] = ((1-gamma)*q[other] if context == 1
                        else (1-gamma)*(1+q[other])-1)
        records.append(dict(trial=i+1, action=option+1, feedback=raw,
                            reinforcement=reward, p_positive_A=pa,
                            p_positive_chosen=chance, choice_uniform=float(uc[i]),
                            feedback_uniform=float(uf[i]), q_before=before.tolist(),
                            q_after=q.tolist(), prediction_error=float(pe),
                            probabilities=probability.tolist(), log_probabilities=lp.tolist()))
    return dict(model=model, context=context, repeat=repeat,
                parameters=list(parameters), choice_seed=choice_key, feedback_seed=outcome_key,
                reversals_after=reversals, trials=records)


def replay(sequence):
    a = np.array([r["action"] for r in sequence["trials"]], dtype=int)
    f = np.array([r["feedback"] for r in sequence["trials"]], dtype=int)
    try:
        trace = q_learning(sequence["parameters"], sequence["model"], a, f, sequence["context"])
    except ValueError as error:
        return a, f, None, dict(status="unsupported_kernel_domain", reason=str(error))
    errors = {}
    for field in ("q_before", "q_after", "prediction_error", "probabilities", "log_probabilities", "reinforcement"):
        generated = np.array([r[field] for r in sequence["trials"]])
        actual = getattr(trace, field)
        errors[field] = float(np.max(abs(generated-actual)))
        assert np.allclose(generated, actual, atol=1e-12, rtol=1e-12)
    generated_nll = -sum(r["log_probabilities"][r["action"]-1] for r in sequence["trials"])
    errors["nll"] = abs(generated_nll-trace.negative_log_likelihood)
    assert errors["nll"] < 1e-10
    return a, f, trace, dict(status="passed", max_errors=errors)


def diagnostic(x, model, a, f, context):
    result = quality(x, model, a, f, context)
    # The already observed zero/zero corner needs a joint, feasible probe.
    if x[0] == 0 and x[1] == 0:
        for step in (0.001, 0.01):
            candidate = list(x)
            candidate[0] += step
            candidate[1] += step
            delta = source_nll(candidate, model, a, f, context)-result["independent_scalar_nll"]
            result["probes"].append(dict(kind="joint_beta_alpha", step=step, delta=delta,
                                         parameters=candidate))
            if delta < -result["comparison_resolution"]:
                result["resolvable_descent_observed"] = True
    return result


def fit_one(sequence, model, a, f, true_nll, m1, out):
    context = sequence["context"]
    generator, key = rng(sequence["model"], context, sequence["repeat"], 3, model, point=sequence.get("point", 0))
    seed = int(generator.integers(0, 2**32))
    begin = time.perf_counter()
    checkpoint = out/"baseline.json"
    try:
        if checkpoint.exists():
            fit = json.loads(checkpoint.read_text())
            assert fit["seed"] == seed and fit["options"] == OPTIONS
        else:
            fit = fit_multistart(model, a, f, context, seed=seed)
    except ValueError as error:
        return dict(model=model, status="unsupported_kernel_domain", reason=str(error),
                    optimizer_seed=seed, seed_key=key, elapsed_seconds=time.perf_counter()-begin)
    if not checkpoint.exists():
        save(checkpoint, fit)
    for run in fit["runs"]:
        if run["parameters_active"] is not None and run["nll"] is not None:
            independent = source_nll(run["parameters_active"], model, a, f, context)
            assert np.isclose(independent, run["nll"], atol=1e-9, rtol=1e-11)
    successful = [r for r in fit["runs"] if r["eligible"]]
    if not successful:
        return dict(model=model, status="no_successful_start", optimizer_seed=seed, seed_key=key,
                    elapsed_seconds=time.perf_counter()-begin)
    best = min(successful, key=lambda r:r["nll"])
    selected = dict(parameters_active=best["parameters_active"], nll=best["nll"],
                    origin="baseline", source_start=best["start_index"])
    checks, refinements = [], []
    for attempt in range(3):
        q = diagnostic(selected["parameters_active"], model, a, f, context)
        resolution = q["comparison_resolution"]
        true_gap = selected["nll"]-true_nll if model == sequence["model"] and true_nll is not None else None
        nested_gap = selected["nll"]-m1["nll"] if model != 1 and m1 is not None else None
        needs = q["resolvable_descent_observed"] or (true_gap is not None and true_gap > resolution) or (nested_gap is not None and nested_gap > resolution)
        checks.append(dict(quality=q, true_parameter_nll_gap=true_gap, nested_m1_nll_gap=nested_gap))
        if not needs or attempt == 2:
            break
        # Start from a diagnosed returned point, never the generating parameters.
        start = selected["parameters_active"]
        if nested_gap is not None and nested_gap > resolution:
            start = [m1["parameters_active"][0], m1["parameters_active"][1], 0.]
        elif start[0] == 0 and start[1] == 0:
            start = [*start]
            start[0] = start[1] = 0.01
        checkpoint_restart = out/f"restart_{attempt+1}.json"
        if checkpoint_restart.exists():
            refined = json.loads(checkpoint_restart.read_text())
            assert refined["start_active"] == list(start)
        else:
            refined = restart(start, model, a, f, context, selected["source_start"])
            save(checkpoint_restart, refined)
        refinements.append(refined)
        if refined["software_success"] and refined["nll"] < selected["nll"]:
            selected = dict(parameters_active=refined["parameters_active"], nll=refined["nll"],
                            origin="limited_restart", source_start=selected["source_start"])
    result = dict(model=model, status="quality_pending" if needs else "finite_diagnostics_passed",
                  selected=selected, optimizer_seed=seed, seed_key=key,
                  checks=checks, limited_restarts=refinements,
                  successes=len(successful), nll_spread=max(r["nll"] for r in successful)-min(r["nll"] for r in successful),
                  elapsed_seconds=time.perf_counter()-begin)
    _, names, bounds = specification(model)
    result["boundary_parameters"] = [name for name,v,(lo,hi) in zip(names,selected["parameters_active"],bounds)
                                      if abs(v-lo)<=1e-7 or (hi is not None and abs(v-hi)<=1e-7)]
    k = len(names)
    result.update(aic=2*selected["nll"]+2*k, bic=2*selected["nll"]+k*np.log(280))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", required=True)
    parser.add_argument("--output-dir",type=Path,help="New local output; historical publication is protected")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    out = root/"results/stage6-recovery-pilot"
    if out.exists():
        raise FileExistsError("Refusing to overwrite pilot outputs")
    anchors_path = root/"results/stage6-sub-s1-trial-v2/summary.json"
    anchors = json.loads(anchors_path.read_text())["results"]
    preserved = {p:(p.stat().st_size,p.stat().st_mtime_ns) for p in (root/"results").rglob("*") if p.is_file()}
    out.mkdir(parents=True)
    manifest = dict(scope="40 synthetic sequences only; four-model cross-fitting, no empirical expansion",
                    root_seed=ROOT_SEED, seed_rule="[root,6,generating_model,context,point=0,repeat,stream,fitting_model]",
                    streams=dict(choice=1, feedback=2, optimizer=3), repetitions=5, trials=280,
                    assumptions=["Anonymous A/B; independent Bernoulli feedback; REW first schedule/PUN second schedule",
                                 "C2 decay, not resolved paper equivalence; no reversal Q reset"],
                    optimizer_options=OPTIONS, anchors_sha256=digest(anchors_path),
                    code_sha256={p.name:digest(p) for p in [Path(__file__),root/"scripts/q_learning.py",
                        root/"scripts/fit_q_learning.py",root/"scripts/fit_sub_s1_trial.py",root/"scripts/validate_q_learning.py"]},
                    numpy=np.__version__, scipy=scipy.__version__,
                    quality_policy="Finite feasible/Decimal checks plus true-NLL and nested-M1 inequalities; at most two observed-stall restarts. Numerical resolution is not a scientific threshold.",
                    kernel_domain_policy="Preserve unsupported sequences without redraw; no kernel modification.")
    save(out/"manifest.json",manifest)
    sequences=[]
    for model in MODELS:
        for context, task in ((1,"REW"),(2,"PUN")):
            anchor=next(r for r in anchors if r["model"]==model and r["task"]==task)
            names=specification(model)[1]
            p=full_parameters([anchor["selected_parameters"][name] for name in names],model)
            for repeat in range(5):
                sequences.append(generate(p,model,context,repeat))
    # Reverse execution order has no effect on any generated draw or trajectory.
    for seq in reversed(sequences):
        assert seq == generate(seq["parameters"],seq["model"],seq["context"],seq["repeat"])
    save(out/"generation_order_check.json",dict(sequences=40, exact_reverse_order_replay=True))
    summaries=[]
    begin=time.perf_counter()
    for number, seq in enumerate(sequences):
        name=f"G{seq['model']}_C{seq['context']}_R{seq['repeat']}"
        folder=out/name
        folder.mkdir()
        save(folder/"sequence.json",seq)
        a,f,true,replay_check=replay(seq)
        save(folder/"replay.json",replay_check)
        fits=[]
        for model in MODELS:
            sub=folder/f"M{model}"
            sub.mkdir()
            result=fit_one(seq,model,a,f,None if true is None else true.negative_log_likelihood,
                           fits[0].get("selected") if fits else None,sub)
            save(sub/"review.json",result)
            fits.append(result)
        own=next(r for r in fits if r["model"]==seq["model"])
        recovery=None
        if own.get("selected") is not None and true is not None:
            estimated=q_learning(full_parameters(own["selected"]["parameters_active"],seq["model"]),
                                  seq["model"],a,f,seq["context"])
            true_active=[seq["parameters"][j] for j in specification(seq["model"])[0]]
            recovery=dict(true_active=true_active, estimated_active=own["selected"]["parameters_active"],
                          parameter_error=(np.array(own["selected"]["parameters_active"])-true_active).tolist(),
                          q_rmse=float(np.sqrt(np.mean((estimated.q_before-true.q_before)**2))),
                          pe_rmse=float(np.sqrt(np.mean((estimated.prediction_error-true.prediction_error)**2))),
                          probability_rmse=float(np.sqrt(np.mean((estimated.probabilities-true.probabilities)**2))))
        comparable=all(r["status"]=="finite_diagnostics_passed" for r in fits)
        winners={}
        for criterion in ("aic","bic"):
            if comparable:
                minimum=min(r[criterion] for r in fits)
                tolerance=64*np.finfo(float).eps*max(1,abs(minimum))
                winners[criterion]=[r["model"] for r in fits if r[criterion]-minimum<=tolerance]
            else:
                winners[criterion]=None
        item=dict(sequence=name,generating_model=seq["model"],context=seq["context"],
                  replay_status=replay_check["status"],fits=[dict(model=r["model"],status=r["status"],
                      elapsed_seconds=r["elapsed_seconds"],boundary_parameters=r.get("boundary_parameters",[]),
                      restarts=len(r.get("limited_restarts",[])),nll=r.get("selected",{}).get("nll"),
                      aic=r.get("aic"),bic=r.get("bic")) for r in fits],
                  recovery=recovery, comparison_status="evaluable" if comparable else "pending",winners=winners)
        summaries.append(item)
        save(folder/"summary.json",item)
        print(f"{number+1}/40 {name}: {item['comparison_status']}",flush=True)
    # Reexecute one complete baseline fit with its recorded seed, no saved overwrite.
    first=sequences[0]; a,f,_,_=replay(first)
    original=json.loads((out/"G1_C1_R0/M1/baseline.json").read_text())
    repeat=fit_multistart(1,a,f,1,seed=original["seed"])
    assert original==repeat
    save(out/"fit_reexecution.json",dict(sequence="G1_C1_R0",model=1,exact_baseline_equal=True,
                                        scope="One ten-start fit reexecuted, not all 160 fits"))
    assert all((p.stat().st_size,p.stat().st_mtime_ns)==v for p,v in preserved.items())
    save(out/"summary.json",dict(sequences=summaries,elapsed_seconds=time.perf_counter()-begin,
         previous_results_preserved_by_size_mtime=True,full_recovery_executed=False))
    print("Pilot complete",flush=True)


if __name__ == "__main__":
    main()
