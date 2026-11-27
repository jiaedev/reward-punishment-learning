"""Finish one reviewed EEG preparation from its participant-specific approval record."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np
import scipy
from scipy.signal import welch

from compute_fmtheta import FREQS, ROI, calculate, complex_tfr, reduce_power, robust
from create_feedback_epochs import FRONTAL, FS, OFFSETS, SCREEN_Z, measure, standardize
from fit_ica_trial import band, rows, sources, write_json, write_rows

ROOT = Path(__file__).resolve().parents[1]
SIGNAL_FLAGS = ("amplitude", "step", "hf", "anterior")
FLAGS = (*SIGNAL_FLAGS, "tail", "signal_review", "edge", "low_baseline", "fm_outlier", "any_review")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def allocate(path, shape):
    if path.exists():
        raise FileExistsError(path)
    return np.lib.format.open_memmap(path, mode="w+", dtype=np.float64, shape=shape)


def clean(branch, model, removed, dest):
    x = np.load(branch, mmap_mode="r")
    assert x.shape[0] == 66 and x.dtype == np.float64 and model.exclude == []
    keep = np.setdiff1d(np.arange(model.n_components_), removed)
    assert len(keep) + len(removed) == model.n_components_ and len(set(removed)) == len(removed)
    if not removed:
        with branch.open("rb") as source, dest.open("xb") as target:
            shutil.copyfileobj(source,target)
        file_hash=digest(dest)
        assert file_hash==digest(branch)
        saved=np.load(dest,mmap_mode="r")
        assert saved.shape==x.shape
        for start in range(0,x.shape[1],16384):
            assert np.isfinite(saved[:,start:start+16384]).all()
        return saved,dict(file_sha256=file_hash,auxiliary_exact=True,whole_file_identical=True)
    maps = (model.get_components()*model.pre_whitener_)[:, removed]
    y = allocate(dest, x.shape)
    payload = hashlib.sha256()
    errors = dict(kept_sources=0., removed_sources=0., scalp_mean_v=0.)
    # Chunk hashes follow the time slices in this loop, across all channels.
    for start in range(0, x.shape[1], 16384):
        sl = slice(start, min(start+16384, x.shape[1]))
        chunk = x[:, sl].copy()
        z = sources(model, chunk[:64])
        chunk[:64] -= maps @ z[removed]
        zz = sources(model, chunk[:64])
        errors["kept_sources"] = max(errors["kept_sources"], float(np.max(abs(z[keep]-zz[keep]))))
        errors["removed_sources"] = max(errors["removed_sources"], float(np.max(abs(zz[removed]))))
        errors["scalp_mean_v"] = max(errors["scalp_mean_v"], float(abs(chunk[:64].mean(axis=0)).max()))
        assert np.isfinite(chunk).all()
        payload.update(chunk.tobytes())
        y[:, sl] = chunk
    assert max(errors["kept_sources"],errors["removed_sources"]) < 1e-8 and errors["scalp_mean_v"] < 1e-12
    y.flush()
    del y
    saved = np.load(dest,mmap_mode="r")
    back = hashlib.sha256()
    for start in range(0, x.shape[1], 16384):
        sl=slice(start,start+16384)
        back.update(saved[:,sl].tobytes())
        assert np.array_equal(saved[64:,sl],x[64:,sl])
    assert back.digest() == payload.digest()
    return saved, dict(**errors,chunk_readback_sha256=back.hexdigest(),file_sha256=digest(dest),auxiliary_exact=True)


def verify_links(c, pilot, prep, coords, meta):
    assert len(coords)==560 and len({r["output_feedback_sample"] for r in coords})==560
    root=ROOT/read(ROOT/"config.local.json")["data_root"]
    native=rows(root/meta["provenance"]["source_relative"]["events"])
    events={int(r["source_tsv_line"]):r for r in rows(prep/"events.tsv")}
    for task in ("REW","PUN"):
        group=[r for r in coords if r["task"]==task]
        assert [int(r["trial_number"]) for r in group]==list(range(1,281))
        assert np.all(np.diff([int(r["native_feedback_sample"]) for r in group])>0)
    for r in coords:
        task=r["task"]
        assert r["participant_id"]==c["participant"] and r["positive_feedback"] in ("0","1")
        line=int(r["source_tsv_line"])
        source=native[line-2]
        event=events[line]
        f=int(r["output_feedback_sample"])
        assert source["sample"]==event["native_sample"]==r["native_feedback_sample"]
        assert source["value"]==event["value"] and int(event["value"][1:].replace("_","").strip())=={"REW":60,"PUN":80}[task]+int(r["positive_feedback"])
        assert event["block"]==r["block"] and not event["coordinate_issue"] and f==int(event["output_sample"])
        block=meta["blocks"][int(r["block"])-1]
        a,b=int(r["epoch_start"]),int(r["epoch_stop"])
        margin=min(a-block["output_start"],block["output_stop"]-b)
        assert (a,b)==(f-768,f+1537) and margin>=0 and margin==int(r["unused_edge_samples"])
        assert (margin<6*FS)==(r["edge_review"]=="True")
        assert r["epoch_in_block"]=="True" and int(r["urevent_1based"])>0


def qc_flags(records, metrics, baselines, channels):
    tasks=np.array([r["task"] for r in records])
    for name,source in [("amplitude","ptp"),("step","step"),("hf","hf"),("anterior","anterior_ptp")]:
        values=np.array([np.atleast_1d(m[source])[:64] for m in metrics])
        z,_,_=standardize(values,tasks,values)
        for i,r in enumerate(records):
            hit=np.flatnonzero(z[i]>SCREEN_Z)
            r[name]=bool(len(hit))
            r[name+"_max_z"]=float(z[i].max())
            if name!="anterior":
                r[name+"_channels"]=" ".join(channels[j] for j in hit)
            r[name+"_max_reader_units"]=float(values[i].max())
    for task in ("REW","PUN"):
        idx=np.flatnonzero(tasks==task)
        bz=robust(np.log10(baselines[idx]))
        fz=robust(np.array([records[i]["fmtheta_db"] for i in idx]))
        for j,i in enumerate(idx):
            r=records[i]
            ch,k=np.unravel_index(np.argmin(bz[j]),bz[j].shape)
            r.update(low_baseline=bool(bz[j,ch,k]<-5),min_logbaseline_z=float(bz[j,ch,k]),
                     min_z_baseline_channel=ROI[ch],min_z_baseline_hz=FREQS[k],fm_outlier=bool(abs(fz[j])>5),
                     fmtheta_z=float(fz[j]),signal_review=any(r[n] for n in SIGNAL_FLAGS) or r["tail"])
            r["any_review"]=any(r[n] for n in ("signal_review","edge","low_baseline","fm_outlier"))


def run(approval):
    c=read(approval)
    local,public,pilot,fit,prep=[ROOT/c[k] for k in ("derivative","public","pilot","fit","preparation")]
    assessment=ROOT/c["assessment"] if c["remove"] else None
    if local.exists() or any(p.name!=approval.name for p in public.iterdir()):
        raise FileExistsError("Use new output paths and preserve previous runs")
    meta=read(pilot/"summary.json")
    prepared_hashes=meta["provenance"].get("output_sha256",{})
    for filename in ("analysis_input.npy","events.tsv","trial_coordinates.tsv"):
        if filename in prepared_hashes:
            folder=pilot if filename=="trial_coordinates.tsv" else prep
            assert digest(folder/filename)==prepared_hashes[filename],filename
    setting=read(fit/"settings.json")
    if assessment and "assessment_sha256" in c:
        assert digest(assessment/"assessment.json")==c["assessment_sha256"]
    prev=read(assessment/"assessment.json") if assessment else None
    model_path=ROOT/c["model"]
    assert c["model_sha256"]==digest(model_path)==read(fit/"fit_checks.json")["model_sha256"]
    if prev:
        assert c["model_sha256"]==prev["model_sha256"]
        if "removed_components" in prev:
            assert prev["removed_components"]==c["remove"]
    assert c["seed"]==setting["seed"] and meta["participant"]==c["participant"]
    model=mne.preprocessing.read_ica(model_path,verbose="ERROR")
    channels=meta["channels"]
    assert model.ch_names==setting["channels"]==channels[:64] and channels[64:]==["EOG1","EOG2"]
    assert model.info["sfreq"]==FS==meta["output_rate"] and model.info["custom_ref_applied"]
    coord_path=pilot/"trial_coordinates.tsv"
    if prev:
        assert digest(coord_path)==prev["source_coordinates_sha256"]
    coords=rows(coord_path)
    verify_links(c,pilot,prep,coords,meta)
    paired=rows(assessment/"paired_trials.tsv") if assessment else [None]*len(coords)
    if assessment:
        assert [(r["task"],int(r["trial_number"]),r["output_feedback_sample"]) for r in coords]==[(r["task"],int(r["trial"]),r["feedback_output"]) for r in paired]
    branch=prep/"analysis_input.npy"
    if prev:
        assert branch.stat().st_size==prev["input_file_size_bytes"]
    assert shutil.disk_usage(local.parent).free > branch.stat().st_size+900_000_000
    local.mkdir(parents=True)
    y,checks=clean(branch,model,c["remove"],local/"analysis_cleaned.npy")
    print("Continuous cleaning and hash readback passed",flush=True)
    assert y.shape==(len(channels),meta["blocks"][-1]["output_stop"])
    nt=len(coords)
    epochs=allocate(local/"epochs.npy",(nt,66,len(OFFSETS)))
    roi=[channels.index(k) for k in ROI]
    front=[channels.index(k) for k in FRONTAL]
    times=OFFSETS/FS
    assert times[768]==0 and times[0]==-1.5 and times[-1]==3
    np.save(local/"epoch_times_s.npy",times)
    np.save(local/"roi_times_s.npy",times[896:1025])
    np.save(local/"frequencies_hz.npy",FREQS)
    assert np.allclose(FREQS,np.linspace(4.18,7.92,18),rtol=0,atol=2e-15)
    bsl=slice(615,666)
    rt=slice(896,1025)
    taper=np.ones(len(times))
    ramp=np.sin(np.linspace(0,np.pi/2,20))**2
    taper[:20],taper[-20:]=ramp,ramp[::-1]
    shape=(nt,len(ROI),len(FREQS),len(times[rt]))
    power=allocate(local/"roi_power.npy",shape)
    db=allocate(local/"roi_db.npy",shape)
    base=allocate(local/"baseline_power.npy",shape[:-1])
    metrics=[];records=[]
    residual=dict(fmtheta_db=0.,baseline_power_relative=0.,roi_power_relative=0.,hf_power_relative=0.)
    spec_sum=np.zeros((66,513))
    for i,(r,old) in enumerate(zip(coords,paired)):
        a,b=int(r["epoch_start"]),int(r["epoch_stop"])
        e=np.array(y[:,a:b])
        epochs[i]=e
        m=measure(e,front)
        assert all(np.isfinite(v).all() for v in m.values())
        metrics.append(m)
        z,v=calculate(e[roi],taper,bsl,rt)
        endpoint=reduce_power(abs(z)**2,slice(614,667),rt)["value"]
        db[i],power[i],base[i]=v["db_roi"],v["power_roi"],v["baseline"]
        if old:
            residual["fmtheta_db"]=max(residual["fmtheta_db"],abs(v["value"]-float(old["joint_fm_db"])))
            for k,s,field in [("baseline_power_relative","baseline","joint_baseline_power"),("roi_power_relative","power_roi","joint_roi_power")]:
                residual[k]=max(residual[k],abs(v[s].mean()/float(old[field])-1))
        hz,ps=welch(e,fs=FS,nperseg=1024,noverlap=512,axis=-1)
        spec_sum+=ps
        tail=any(f["trial"]==int(r["trial_number"]) and f["task"]==r["task"] for f in c["tail_review"])
        records.append(dict(**r,epoch_index=i,feedback_valence="positive" if r["positive_feedback"]=="1" else "negative",
                         baseline53_db=endpoint,**{f"six_bin_phase_{k}_db":float(v["db_roi"][:,k::3].mean()) for k in range(3)},
                         early_fmtheta_status="pending_review",late_tfr_status="pending_review",pe_eeg_status="pending_review",
                         tail=tail,edge=r["edge_review"]=="True",fmtheta_db=v["value"],
                         anterior_eog1_r=m["anterior_eog_r"][0],anterior_eog2_r=m["anterior_eog_r"][1],
                         final_analysis_status="undecided",trial_excluded=False))
    if assessment:
        ch_metrics=rows(assessment/"channel_metrics.tsv")
        assert [r["channel"] for r in ch_metrics]==channels
        hf=(band(hz,spec_sum,30,45)+band(hz,spec_sum,55,90))/nt
        residual["hf_power_relative"]=float(np.max(abs(hf/np.array([float(r["joint_hf"]) for r in ch_metrics])-1)))
        assert max(residual.values())<1e-9,residual
    for array in (epochs,power,db,base): array.flush()
    del epochs,power,db,base
    epochs,power,db,base=[np.load(local/n,mmap_mode="r") for n in ("epochs.npy","roi_power.npy","roi_db.npy","baseline_power.npy")]
    assert power.shape==db.shape==shape and base.shape==shape[:-1]
    for i,r in enumerate(records):
        assert np.array_equal(epochs[i],y[:,int(r["epoch_start"]):int(r["epoch_stop"])])
        assert np.array_equal(epochs[i,:,768],y[:,int(r["output_feedback_sample"])])
        assert np.isfinite(base[i]).all() and np.all(base[i]>0) and np.all(power[i]>0)
        assert np.isfinite(db[i]).all() and np.allclose(db[i],10*np.log10(power[i]/base[i,...,None]),rtol=1e-12,atol=1e-12)
        assert abs(float(db[i].mean())-r["fmtheta_db"])<1e-12
    # Independent time-domain convolution on selected saved channels/bins, with manual reductions.
    kernels=mne.time_frequency.morlet(FS,FREQS,n_cycles=7,zero_mean=True)
    manual_error=0.
    examples=[0]
    for keys in ([i for i,r in enumerate(records) if r["tail"]], [i for i,r in enumerate(records) if r["display_support_in_block"]=="False"]):
        if keys and keys[0] not in examples:
            examples.append(keys[0])
    for i in examples:
        for j,k in [(0,0),(5,17)]:
            x=epochs[i,roi[j]]
            z=np.convolve((x-x[:52].mean())*taper,kernels[k],mode="same")
            p=abs(z)**2
            manual=10*np.log10(p[rt]/p[bsl].mean())
            manual_error=max(manual_error,float(abs(manual-db[i,j,k]).max()))
    assert manual_error<1e-8
    qc_flags(records,metrics,base,channels)
    # Check available same-block context for the closest edge in each block,
    # known tails, and the lowest standardized baseline. Preserve primary dB.
    context_trials={r["epoch_index"] for r in records if r["tail"]}
    extra_context={(r["task"],r["trial"]) for r in c.get("context_review",[])}
    context_trials.update(r["epoch_index"] for r in records
                          if (r["task"],int(r["trial_number"])) in extra_context)
    for block in meta["blocks"]:
        edge_trials=[r for r in records if r["edge"] and int(r["block"])==block["block"]]
        if edge_trials:
            context_trials.add(min(edge_trials,key=lambda r:int(r["unused_edge_samples"]))["epoch_index"])
    context_trials.add(min(records,key=lambda r:r["min_logbaseline_z"])["epoch_index"])
    half=max(len(k)//2 for k in kernels)
    context=[]
    for index in sorted(context_trials):
        r=records[index]
        block=meta["blocks"][int(r["block"])-1]
        a,b=int(r["epoch_start"]),int(r["epoch_stop"])
        start=max(a-half,block["output_start"])
        stop=min(b+half,block["output_stop"])
        extended=y[roi,start:stop].copy()-epochs[index,roi,:52].mean(axis=1,keepdims=True)
        within=slice(a-start,b-start)
        extended[:,within]*=taper
        transform=complex_tfr(extended)[...,within]
        value=reduce_power(abs(transform)**2,bsl,rt)["value"]
        context.append(dict(task=r["task"],trial=r["trial_number"],left_context=a-start,
                            right_context=stop-b,context_minus_primary_db=value-r["fmtheta_db"]))
    write_rows(public/"context_sensitivity.tsv",context)
    write_rows(public/"trial_qc_fmtheta.tsv",records)
    np.savez_compressed(local/"epoch_channel_qc.npz",**{k:np.stack([m[k] for m in metrics]) for k in ("ptp","step","hf","sd","rms","hf_fraction")})
    counts=[]
    for task in ("REW","PUN"):
        for val in ("positive","negative"):
            g=[r for r in records if r["task"]==task and r["feedback_valence"]==val]
            counts.append(dict(task=task,valence=val,n=len(g),**{k:sum(r[k] for r in g) for k in FLAGS},excluded=0))
    write_rows(public/"condition_qc.tsv",counts)
    fig,axs=plt.subplots(2,1,figsize=(10,6),layout="constrained")
    vals=np.array([r["fmtheta_db"] for r in records])
    for flag,color in [(False,"#537b86"),(True,"#b65734")]:
        ids=[i for i,r in enumerate(records) if r["any_review"]==flag]
        axs[0].scatter(ids,vals[ids],s=10,color=color,label="review flag" if flag else "no review flag")
    axs[0].set(xlabel="Saved epoch index (REW then PUN)",ylabel="Trial FMtheta (dB)")
    axs[0].legend()
    tail=next((i for i,r in enumerate(records) if r["tail"]),0)
    peak=max(range(nt),key=lambda i:records[i]["amplitude_max_z"])
    for i in dict.fromkeys((tail,peak)):
        r=records[i]
        axs[1].plot(times,epochs[i,roi].mean(axis=0)*1e6,lw=.85,label=f"{r['task']} {r['trial_number']}")
    axs[1].axvspan(.25,.5,color="green",alpha=.12)
    axs[1].set(xlabel="Seconds from feedback",ylabel="ROI mean (쨉V-equivalent)")
    axs[1].legend()
    fig.suptitle(c["participant"]+" | All epochs retained; quality flags for review")
    fig.savefig(public/"epoch_qc.png",dpi=150);plt.close(fig)
    assert digest(model_path)==c["model_sha256"]
    sources_used=[approval,branch,model_path,fit/"settings.json",fit/"training_windows.tsv",pilot/"summary.json",coord_path,prep/"events.tsv",
                  Path(__file__),ROOT/"scripts/compute_fmtheta.py",ROOT/"scripts/create_feedback_epochs.py",ROOT/"scripts/fit_ica_trial.py",
                  ROOT/"scripts/validate_tfr_settings.py",ROOT/"uv.lock"]
    if assessment:
        sources_used.extend(assessment/name for name in ("assessment.json","paired_trials.tsv","channel_metrics.tsv"))
    manifest=dict(status="technical_validation_passed_final_trial_use_pending",participant=c["participant"],approval=c,
        source_hashes={p.resolve().relative_to(ROOT).as_posix():digest(p) for p in sources_used},
        files={p.name:dict(bytes=p.stat().st_size,sha256=digest(p)) for p in sorted(local.iterdir())},
        clean_validation=checks,prior_diagnostic_max_errors=residual if assessment else None,manual_convolution_max_pointwise_db=manual_error,
        manual_epoch_indices=examples,channels=channels,blocks=meta["blocks"],task_order=meta["task_order"],
        removed=c["remove"],retained_components=np.setdiff1d(np.arange(model.n_components_),c["remove"]).tolist(),
        shape_epochs=list(epochs.shape),shape_pointwise=list(shape),shape_baseline=list(base.shape),axes=["epoch_index","ROI_channel","frequency_Hz","ROI_time_s"],
        channels_roi=ROI,frequencies_hz=FREQS.tolist(),fs=FS,epoch_offsets_inclusive=[-768,1536],
        reference="Inherited 64-scalp average, reader-scaled volt units; physical calibration unresolved",
        transform="First 52 samples mean-subtracted per channel; 20-sample sin-squared taper on both edges; 7-cycle zero-mean complex Morlet, zero extension; power is squared magnitude; arithmetic power baseline per trial/channel/frequency, then 10*log10 ratio before averaging.",
        power_baseline_inclusive=[615,665],roi_inclusive=[896,1024],baseline_min=float(base.min()),baseline_max=float(base.max()),
        qc_method="Stage 5 within-task log robust z >5 for scalp channel PTP/step/fast power or anterior mean PTP, anterior EOG correlations descriptive; any log-baseline z < -5 or abs(scalar FMtheta z) >5 for review. Tail and 6 s edge flags are separate. None implies trial rejection.",
        wavelet_geometry=meta.get("wavelet_geometry",dict(half_support_samples=682,earliest_baseline_before_epoch_samples=67)),counts=counts,versions=[mne.__version__,np.__version__,scipy.__version__],excluded_trials=[])
    assert checks["file_sha256"]==manifest["files"]["analysis_cleaned.npy"]["sha256"]
    write_json(public/"validation.json",manifest)
    print(json.dumps(counts),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("approval",type=Path)
    run(parser.parse_args().approval.resolve())

