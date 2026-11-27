"""Run participant-scoped cohort EEG preparation and the authorized initial ICA."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import time

import mne
import numpy as np
from mne._fiff.constants import FIFF
from mne.preprocessing import ICA, read_ica

from backup_project import data_root, sha
from fit_ica_trial import IterationTrace, SEED, rows, sources, write_json, write_rows
from fit_sub_s2_ica import matrix
from run_sub_s2_eeg_pilot import (FS, GUARD, PROJECT, RESAMPLER, SPECS, WINDOW,
    distribution, file_stat, open_raw, participant_inputs, preflight, process_block,
    require, singular_summary, training_screen)


def prepare(pid, base, out, crosswalk):
    root = data_root(PROJECT)
    preflight()
    inputs = participant_inputs(root, pid, crosswalk)
    require(all(t["epoch_in_block"] for t in inputs["trials"]), "An epoch crosses a processing edge")
    native_stats = {k:file_stat(p) for k,p in inputs["files"].items()}
    shape = (66, inputs["size"]//2)
    local, public = base/"prepare", out/"prepare"
    require(shutil.disk_usage(PROJECT).free > 2*np.prod(shape)*8 + 1024**3, "Insufficient space")
    local.mkdir(parents=True)
    public.mkdir(parents=True)
    arrays = {k:np.lib.format.open_memmap(local/f"{k}_input.npy", mode="w+", dtype=np.float64, shape=shape)
              for k in ("ica","analysis")}
    with open_raw(inputs) as raw:
        for block in inputs["blocks"]:
            print(pid, "preparing", block["block"], block["duration_s"], flush=True)
            process_block(raw, block, arrays)
    for array in arrays.values():
        array.flush()
    del array
    arrays = {k:np.load(local/f"{k}_input.npy", mmap_mode="r") for k in arrays}
    assert all(a.shape==shape for a in arrays.values())
    branches = {k:distribution(a,inputs["blocks"],inputs["channels"]) for k,a in arrays.items()}
    require(not np.array_equal(arrays["ica"][:,:4096],arrays["analysis"][:,:4096]), "Branches unexpectedly identical")
    windows, _, _, extremes, groups = training_screen(arrays["ica"],inputs)
    write_rows(local/"window_screen.tsv",windows)
    write_rows(local/"events.tsv",inputs["events"])
    write_rows(public/"trial_coordinates.tsv",inputs["trials"])
    require(all(file_stat(p)==native_stats[k] for k,p in inputs["files"].items()),"Source size or mtime changed")
    summary = dict(status="complete", participant=pid, channels=inputs["channels"], native_rate=inputs["native_rate"],
        output_rate=FS, native_samples=inputs["size"], task_order=inputs["order"], task_native_spans=inputs["spans"],
        blocks=inputs["blocks"], branches=branches, window_count=len(windows), review_extremes=extremes,
        unresolved_events=[r for r in inputs["events"] if r["coordinate_issue"]],
        trial_counts=dict(Counter(t["task"] for t in inputs["trials"])),
        edge_count=sum(t["edge_review"] for t in inputs["trials"]),
        support_outside_block={k:sum(not t[k] for t in inputs["trials"]) for k in
            ("epoch_in_block","baseline_support_in_block","roi_support_in_block","display_support_in_block")},
        provenance=dict(source_relative={k:p.relative_to(root).as_posix() for k,p in inputs["files"].items()},
            source_stats=native_stats, source_small_sha256={k:sha(p) for k,p in inputs["files"].items() if k!="fdt"},
            crosswalk_sha256=hashlib.sha256(json.dumps(crosswalk,sort_keys=True).encode()).hexdigest(),
            output_sha256={p.name:sha(p) for p in [*local.iterdir(),public/"trial_coordinates.tsv"]},
            code_sha256={n:sha(PROJECT/"scripts"/n) for n in (Path(__file__).name,"run_sub_s2_eeg_pilot.py","prepare_eeg_branches.py","inventory_cohort.py")},
            uv_lock_sha256=sha(PROJECT/"uv.lock"), mne=mne.__version__, numpy=np.__version__,
            filters=SPECS, filter_pad="reflect_limited", resampler_taps=RESAMPLER.tolist(),
            source_units="reader-scaled V; physical calibration and acquisition reference unresolved"))
    write_json(public/"summary.json",summary)


def select(x, screen, blocks):
    # The audited sub-s2 within-block P95 screen limits additions. A relative
    # outlier guard also protects short groups whose quantiles are poorly resolved.
    selected, held, groups = [], [], []
    keys=("max_scalp_ptp_v","max_scalp_step_v","max_hf_v2")
    for task in ("REW","PUN"):
        eligible=[]
        for block in blocks:
            group=[w for w in screen if w["task"]==task and w["block"]==block["block"]]
            if not group:
                continue
            metrics=np.array([[w[k] for k in keys] for w in group])
            limits=np.quantile(metrics,.95,axis=0)
            severe=np.any(metrics>10*np.median(metrics,axis=0),axis=1)
            extreme=[w for w,hit in zip(group,severe) if hit]
            safe=[w for w,v in zip(group,metrics) if np.all(v<=limits) and
                  not any(w["start"]<e["stop"]+GUARD and w["stop"]>e["start"]-GUARD for e in extreme)]
            groups.append(dict(task=task, block=block["block"], candidates=len(group), eligible=len(safe),
                               p95=limits.tolist(), severe_screen_count=len(extreme)))
            if extreme:
                held.append(dict(max(extreme,key=lambda w:w["max_scalp_step_v"]),reason="relative extreme in training screen"))
            if safe:
                mid=(group[0]["start"]+group[-1]["start"])/2
                selected.append(min(safe,key=lambda w:abs(w["start"]-mid)))
            eligible.extend(safe)
        for _ in range(max(0,16-sum(w["task"]==task for w in selected))):
            possible=[w for w in eligible if w not in selected]
            if not possible:
                break
            selected.append(max(possible,key=lambda w:min(abs(w["start"]-v["start"]) for v in selected if v["task"]==task)))
    selected.sort(key=lambda w:w["start"])
    assert all(a["stop"]<=b["start"] for a,b in zip(selected,selected[1:]))
    if not held:
        remaining=[w for w in screen if w not in selected]
        if remaining: held.append(dict(max(remaining,key=lambda w:w["max_scalp_step_v"]),reason="highest held-out scalp step"))
    selection=[dict(block=w["block"],task=w["task"],output_start=w["start"],output_stop=w["stop"],
                    training_start=i*WINDOW,training_stop=(i+1)*WINDOW) for i,w in enumerate(selected)]
    return selection,held,groups


def fit(pid, base, out, stage="ica"):
    prep,pub=base/"prepare",out/"prepare"
    meta=json.loads((pub/"summary.json").read_text())
    assert meta["status"]=="complete" and meta["participant"]==pid
    local,public=base/stage,out/stage
    local.mkdir()
    public.mkdir()
    for name in ("ica_input.npy","window_screen.tsv"):
        assert sha(prep/name)==meta["provenance"]["output_sha256"][name]
    x=np.load(prep/"ica_input.npy",mmap_mode="r")
    numeric=("block","start","stop","max_scalp_ptp_v","max_scalp_step_v","max_hf_v2")
    screen=[dict(w,**{k:(int if k in numeric[:3] else float)(w[k]) for k in numeric}) for w in rows(prep/"window_screen.tsv")]
    selection,held,groups=select(x,screen,meta["blocks"])
    require(bool(selection), "No eligible training intervals")
    full=matrix(x,selection)
    data=full[:64]
    rank_summary=singular_summary(data)
    rank=rank_summary["rank"]
    task_seconds={t:8*sum(w["task"]==t for w in selection) for t in ("PUN","REW")}
    block_seconds={b["block"]:8*sum(w["block"]==b["block"] for w in selection) for b in meta["blocks"]}
    error=float(np.abs(data.mean(axis=0)).max())
    energy=np.square(data-data.mean(axis=1,keepdims=True)).reshape(64,len(selection),WINDOW).sum(axis=(0,2))
    for w,share in zip(selection,energy/energy.sum()):
        w["energy_share"]=float(share)
    params=dict(extended=False,w_change=1e-12,n_small_angle=None,anneal_deg=60.,anneal_step=.9,
                l_rate=.01/math.log(max(rank,2)**2),block=math.floor(math.sqrt(data.shape[1]/3)),
                blowup=1e4,blowup_fac=.5,use_bias=True,verbose=True)
    settings=dict(**rank_summary,channels=meta["channels"][:64],seed=SEED,method="infomax",max_iter=500,params=params,
        samples_per_rank_squared=data.shape[1]/max(1,rank)**2,scalp_mean_residual_v=error,
        task_seconds=task_seconds,block_seconds=block_seconds,groups=groups,held=held,
        training_sha256=hashlib.sha256(data.tobytes()).hexdigest(), prep_summary_sha256=sha(pub/"summary.json"),
        local_source_sha256=meta["provenance"]["output_sha256"]["ica_input.npy"],
        selection_rule="8 s; 6 s edge/major transient guard; block/task P95 screen; relative 10x median for severe leads; one central window per available group, then farthest same-task starts up to 16 per task")
    write_rows(public/"training_windows.tsv",selection)
    write_json(public/"settings.json",settings)
    require(rank==63 and error<1e-12 and np.isfinite(full).all(), "Unexpected training rank/reference/nonfinite")
    require(min(task_seconds.values())>0, "One task absent from training")
    require(rank_summary["retained_condition_number"]<1000 and max(energy)/energy.sum()<.35,
            "Training conditioning or window concentration requires review")
    with mne.io.read_raw_eeglab(data_root(PROJECT)/meta["provenance"]["source_relative"]["set"],preload=False,verbose="ERROR") as raw:
        require(raw.ch_names==meta["channels"], "Montage source channel order changed")
        montage=raw.pick(meta["channels"][:64]).get_montage()
    info=mne.create_info(meta["channels"][:64],FS,"eeg")
    info.set_montage(montage)
    with info._unlock():
        info.update(highpass=1.,lowpass=230.,custom_ref_applied=FIFF.FIFFV_MNE_CUSTOM_REF_ON)
    train=mne.io.RawArray(data,info,verbose="ERROR")
    model=ICA(n_components=rank,method="infomax",rng=np.random.default_rng(SEED),max_iter=500,fit_params=params)
    trace=IterationTrace()
    start=time.perf_counter()
    mne.utils.logger.addFilter(trace)
    mne.set_log_file(local/"fit.log",overwrite=False)
    try:
        model.fit(train,picks="eeg",decim=None,reject=None,reject_by_annotation=False,verbose="INFO")
    finally:
        mne.utils.logger.removeFilter(trace)
        mne.set_log_file(None)
        write_json(local/"iteration_trace.json",dict(steps=trace.steps,restarts=trace.restarts))
    elapsed=time.perf_counter()-start
    path=local/"trial-ica.fif"
    model.save(path,overwrite=False,verbose="ERROR")
    loaded=read_ica(path,verbose="ERROR")
    assert not model.exclude and not loaded.exclude and all(np.isfinite(m).all() for m in (model.mixing_matrix_,model.unmixing_matrix_))
    assert settings["training_sha256"]==hashlib.sha256(data.tobytes()).hexdigest()
    probes=[("training",data[:,:WINDOW])]+[(f"held_{i}",x[:64,w["start"]:w["stop"]]) for i,w in enumerate(held)]
    checks={}
    for label,v in probes:
        z=sources(model,v)
        ref=model.get_sources(mne.io.RawArray(v,info.copy(),verbose="ERROR")).get_data()
        recon=(model.pca_components_[:rank].T@(model.mixing_matrix_@z)+model.pca_mean_[:,None])*model.pre_whitener_
        err=float(np.max(abs(recon-v)))
        reloaded=float(np.max(abs(sources(loaded,v)-z))/max(np.max(abs(z)),np.finfo(float).tiny))
        assert np.allclose(z,ref,rtol=1e-10,atol=1e-9) and err<1e-12 and reloaded<1e-5
        checks[label]=dict(reconstruction_max_abs_v=err,reload_relative_max_error=reloaded)
    last=trace.steps[-1]
    converged=last["step"]>2 and last["weight_change"]<params["w_change"]
    write_json(public/"fit_checks.json",dict(status="complete" if converged else "hold",last=last,
        weight_change_converged=converged, fit_seconds=elapsed,restarts=len(trace.restarts),reported_n_iter=int(model.n_iter_),
        probes=checks,model_sha256=sha(path), exclusions=[]))
    require(converged,"Weight-change criterion not verified")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=["prepare","ica"])
    parser.add_argument("spec",type=Path)
    parser.add_argument("participant")
    args=parser.parse_args()
    spec=json.loads(args.spec.read_text(encoding="utf-8-sig"))[args.participant]
    base,out=(PROJECT/spec[k] for k in ("derivative","public"))
    stage=spec.get("ica_stage","ica") if args.phase=="ica" else "prepare"
    require(Path(stage).name==stage and (stage=="ica" or stage.startswith("ica-") or stage=="prepare"), "Invalid phase output name")
    local,public=base/stage,out/stage
    if local.exists() or public.exists():
        raise FileExistsError("Phase has existing outputs. Preserve them and use a fresh attempt path if incomplete.")
    try:
        if args.phase=="prepare":
            links=[r for r in csv.DictReader(sys.stdin,delimiter="\t") if r["participant_id"]==args.participant]
            prepare(args.participant,base,out,links)
        else:
            fit(args.participant,base,out,stage)
    except Exception as exc:
        out.mkdir(parents=True,exist_ok=True)
        write_json(out/f"{stage}_exception.json",dict(status="hold" if isinstance(exc,ValueError) else "failed",
            phase=args.phase,participant=args.participant,reason=str(exc),resume="Preserve this attempt; resume from the last verified stage at a fresh output path."))
        raise


if __name__=="__main__":
    main()

