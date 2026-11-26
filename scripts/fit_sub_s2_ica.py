"""Select and inspect sub-s2 training windows, then run one authorized Infomax trial."""
import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import mne
import numpy as np
import scipy
from mne._fiff.constants import FIFF
from mne.preprocessing import ICA, read_ica
from fit_ica_trial import FS, SEED, IterationTrace, rows, sources, write_json, write_rows

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/derivatives/sub-s2/stage7c_pilot_v1"
LOCAL = BASE.parent / "stage7c_ica_v1"
PILOT = ROOT / "results/stage7c-sub-s2-pilot"
PUBLIC = ROOT / "results/stage7c-sub-s2-ica"
REVIEW = ROOT / "results/stage7c-sub-s2-training-review/review.json"
LENGTH = 8 * FS
GUARD = 6 * FS
FIELDS = ["max_scalp_ptp_v", "max_scalp_step_v", "max_hf_v2"]
BURST = (991744, 995840)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def signal_input():
    return np.load(BASE/"ica_input.npy", mmap_mode="r")


def choose(meta):
    screen = rows(BASE/"window_screen.tsv")
    prior = rows(PILOT/"training_candidates.tsv")
    review = json.loads(REVIEW.read_text())
    assert len(screen) == 590 and len(prior) == 14
    for name, digest in review["pilot_sha256"].items():
        assert sha(PILOT/name) == digest
    alt = review["illustrative_alternative"]
    assert [alt["start"], alt["stop"]] == [10*FS, 18*FS]
    selected = [(1, "PUN", alt["start"], "approved central window")]
    groups = []
    for block, target in [(2,15),(3,10),(4,6)]:
        group = [w for w in screen if int(w["block"]) == block]
        task, = {w["task"] for w in group}
        original = [int(w["start"]) for w in prior if int(w["block"]) == block]
        # Only added windows are screened. P95 is a conservative sampling preference,
        # with no implication for artifact classification or analysis-trial eligibility.
        limits = {k:float(np.quantile([float(w[k]) for w in group], .95)) for k in FIELDS}
        eligible = [int(w["start"]) for w in group if all(float(w[k]) <= limits[k] for k in FIELDS)
                    and (int(w["stop"]) <= BURST[0]-GUARD or int(w["start"]) >= BURST[1]+GUARD)]
        used = original.copy()
        while len(used) < target:
            remaining = sorted(set(eligible)-set(used))
            if not remaining:
                break
            used.append(max(remaining, key=lambda i:min(abs(i-j) for j in used)))
        selected.extend((block,task,i,"original candidate" if i in original else "added for temporal coverage") for i in used)
        groups.append(dict(block=block, screened=len(group), eligible_for_addition=len(eligible),
                           p95=limits, target=target, selected=len(used)))
    result=[]
    for n,(block,task,a,reason) in enumerate(sorted(selected)):
        b = a+LENGTH
        span = meta["task_native_spans"][task]
        bounds = meta["blocks"][block-1]
        clearance = min(a-bounds["output_start"],bounds["output_stop"]-b)
        assert clearance >= GUARD and span[0] <= 2*a < 2*b <= span[1]
        assert b <= BURST[0]-GUARD or a >= BURST[1]+GUARD
        assert not result or result[-1]["output_stop"] <= a
        result.append(dict(block=block,task=task,output_start=a,output_stop=b,training_start=n*LENGTH,
                           training_stop=(n+1)*LENGTH,clearance_s=clearance/FS,reason=reason))
    return result,groups


def matrix(x,selection):
    return np.concatenate([x[:,int(w["output_start"]):int(w["output_stop"])] for w in selection],axis=1)


def prepare():
    meta=json.loads((PILOT/"summary.json").read_text())
    selection,groups=choose(meta)
    x=signal_input()
    full=matrix(x,selection)
    data=full[:64]
    assert np.isfinite(full).all() and meta["channels"][-2:] == ["EOG1","EOG2"]
    assert x.shape == (66,meta["native_samples"]//2) and meta["output_rate"]==FS
    centered=data-data.mean(axis=1,keepdims=True)
    s=np.linalg.svd(centered,compute_uv=False)
    tol=s[0]*max(data.shape)*np.finfo(float).eps
    rank=int(np.sum(s>tol))
    mean_error=float(np.abs(data.mean(axis=0)).max())
    assert mean_error < 1e-12 and rank == 63, (mean_error,rank)
    energy=(centered**2).reshape(64,len(selection),LENGTH).sum(axis=(0,2))
    for w,e in zip(selection,energy/energy.sum()):
        a,b=w["training_start"],w["training_stop"]
        w.update(energy_share=float(e), max_scalp_ptp_v=float(np.ptp(data[:,a:b],axis=1).max()),
                 max_scalp_step_v=float(np.abs(np.diff(data[:,a:b])).max()))
    rawroot=Path(json.loads((ROOT/"config.local.json").read_text())["data_root"])
    with mne.io.read_raw_eeglab(rawroot/meta["provenance"]["source_relative"]["set"],preload=False,verbose="ERROR") as raw:
        assert raw.ch_names == meta["channels"]
        montage=raw.pick(meta["channels"][:64]).get_montage()
    info=mne.create_info(meta["channels"][:64],FS,"eeg")
    info.set_montage(montage)
    with info._unlock():
        info["highpass"]=1.
        info["lowpass"]=230.
        info["custom_ref_applied"]=FIFF.FIFFV_MNE_CUSTOM_REF_ON
    stats=dict(rank=rank,singular_values=s.tolist(),rank_tolerance=float(tol),condition=float(s[0]/s[rank-1]),
               n_samples=data.shape[1],samples_per_rank_squared=data.shape[1]/rank**2,
               max_abs_scalp_mean_v=mean_error, task_seconds={t:8*sum(w["task"]==t for w in selection) for t in ["REW","PUN"]},
               block_seconds=[8*sum(w["block"]==i for w in selection) for i in range(1,5)],
               max_window_energy_share=float(max(energy)/energy.sum()),groups=groups)
    return selection,data,info,stats


def run(fit):
    if fit and (LOCAL.exists() or PUBLIC.exists()):
        raise FileExistsError("Refusing to overwrite an existing sub-s2 ICA trial")
    selection,data,info,stats=prepare()
    print(json.dumps({k:v for k,v in stats.items() if k not in ("singular_values","groups")}),flush=True)
    if not fit:
        return
    LOCAL.mkdir()
    PUBLIC.mkdir()
    rank=stats["rank"]
    params=dict(extended=False,w_change=1e-12,n_small_angle=None,anneal_deg=60.,anneal_step=.9,
                l_rate=.01/math.log(rank**2),block=math.floor(math.sqrt(data.shape[1]/3)),
                blowup=1e4,blowup_fac=.5,use_bias=True,verbose=True)
    digest=hashlib.sha256(data.tobytes()).hexdigest()
    write_rows(PUBLIC/"training_windows.tsv",selection)
    write_json(PUBLIC/"settings.json",dict(**stats, channels=info.ch_names,seed=SEED,rng="PCG64",method="infomax",
               max_iter=500,params=params,versions=[mne.__version__,np.__version__,scipy.__version__],
               source="data/derivatives/sub-s2/stage7c_pilot_v1/ica_input.npy",training_sha256=digest,
               source_hashes={p.name:sha(p) for p in [Path(__file__),ROOT/"scripts/fit_ica_trial.py",
                   REVIEW,PILOT/"summary.json",PILOT/"training_candidates.tsv",BASE/"window_screen.tsv"]},
               policy="Keep 13 approved base windows. Target equal task durations and distribute REW additions by block duration. Greedily maximize distance to nearest selected start within block; earliest tie. Added windows use within-block P95 amplitude, step and HF ceilings; 6 s guard around known burst window and processing edges.",
               trial_exclusions=[],tracked_epoch_tail="PUN 212"))
    train=mne.io.RawArray(data,info,verbose="ERROR")
    trace=IterationTrace()
    mne.utils.logger.addFilter(trace)
    mne.set_log_file(LOCAL/"fit.log",overwrite=False)
    ica=ICA(n_components=rank,method="infomax",rng=np.random.default_rng(SEED),max_iter=500,fit_params=params)
    start=time.perf_counter()
    try:
        ica.fit(train,picks="eeg",decim=None,reject=None,reject_by_annotation=False,verbose="INFO")
    finally:
        mne.utils.logger.removeFilter(trace)
        mne.set_log_file(None)
    seconds=time.perf_counter()-start
    ica.save(LOCAL/"trial-ica.fif",overwrite=False,verbose="ERROR")
    write_json(LOCAL/"iteration_trace.json",dict(steps=trace.steps,restarts=trace.restarts))
    last=trace.steps[-1]
    loaded=read_ica(LOCAL/"trial-ica.fif",verbose="ERROR")
    assert not ica.exclude and not loaded.exclude and digest==hashlib.sha256(data.tobytes()).hexdigest()
    assert np.isfinite(ica.mixing_matrix_).all() and np.isfinite(ica.unmixing_matrix_).all()
    x=signal_input()
    probes={"training":data[:,:LENGTH],"held_burst":x[:64,BURST[0]:BURST[1]],"held_short":x[:64,6*FS:10*FS]}
    checks={}
    for name,v in probes.items():
        z=sources(ica,v)
        zm=ica.get_sources(mne.io.RawArray(v,info.copy(),verbose="ERROR")).get_data()
        recon=(ica.pca_components_[:rank].T @ (ica.mixing_matrix_ @ z)+ica.pca_mean_[:,None])*ica.pre_whitener_
        delta=float(np.max(abs(recon-v)))
        reload_error=float(np.max(abs(sources(loaded,v)-z))/np.max(abs(z)))
        assert np.allclose(z,zm,rtol=1e-10,atol=1e-9) and delta<1e-12 and reload_error<1e-5
        checks[name]=dict(reconstruction_max_abs_v=delta,reload_relative_max_error=reload_error)
    result=dict(last=last,weight_change_converged=bool(last["step"]>2 and last["weight_change"]<params["w_change"]),
                reported_n_iter=int(ica.n_iter_),restarts=len(trace.restarts),fit_seconds=seconds,probes=checks,
                model_sha256=sha(LOCAL/"trial-ica.fif"),component_exclusions=[],trial_exclusions=[])
    write_json(PUBLIC/"fit_checks.json",result)
    print(json.dumps(result),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit",action="store_true",help="Run the single authorized fit after preflight review.")
    run(parser.parse_args().fit)

