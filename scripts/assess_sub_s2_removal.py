"""Temporary original-model subtraction on the sub-s2 analysis branch; diagnostic outputs only."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np
from scipy.signal import welch
from compute_fmtheta import FREQS, ROI, calculate
from fit_ica_trial import band, rows, sources, write_json, write_rows
from fit_sub_s2_ica import BASE, FS, PILOT, PUBLIC, sha
from check_sub_s2_ica_seed import IDS, OUT, original

LATERAL=["F8","FC5","T8","FC6","FT7","FT8","T7","TP7","TP8"]
TARGETS=["F8","FC5","T8","FC6"]
VARIANTS=["before","joint"]+[f"IC{i:02d}" for i in IDS]
TAPER=np.ones(2305)
RAMP=np.sin(np.linspace(0,np.pi/2,20))**2
TAPER[:20],TAPER[-20:]=RAMP,RAMP[::-1]


def fm(v):
    _,r=calculate(v,TAPER,slice(615,666),slice(896,1025))
    # Log-domain numerator and denominator reconstruct the original Stage 5 mean dB.
    lp=float(np.mean(10*np.log10(r["power_roi"])))
    lb=float(np.mean(10*np.log10(r["baseline"])))
    assert abs(lp-lb-r["value"])<1e-10
    return dict(fm_db=r["value"],roi_power=float(r["power_roi"].mean()),baseline_power=float(r["baseline"].mean()),
                mean_log_roi=lp,mean_log_baseline=lb)


def distribution(a):
    a=np.asarray(a)
    return dict(mean=float(a.mean()),median=float(np.median(a)),q05=float(np.quantile(a,.05)),
                q95=float(np.quantile(a,.95)),min=float(a.min()),max=float(a.max()))


def evaluate(*, output=OUT, prep=BASE, pilot=PILOT, fit=PUBLIC, model=None, ids=IDS,
             targets=TARGETS, historical_burst=True, individual=True):
    out=output/"temporary_effects"
    variants=["before","joint"]+([f"IC{i:02d}" for i in ids] if individual else [])
    if out.exists(): raise FileExistsError(out)
    model=original() if model is None else model
    pilot_dir=pilot
    pilot=json.loads((pilot_dir/"summary.json").read_text())
    assert model.ch_names==pilot["channels"][:64] and not model.exclude
    coords=rows(pilot_dir/"trial_coordinates.tsv")
    assert len(coords)==560 and len({(r["task"],r["trial_number"]) for r in coords})==560
    assert all({int(r["trial_number"]) for r in coords if r["task"]==task}==set(range(1,281)) for task in ["PUN","REW"])
    path=prep/"analysis_input.npy"
    stat=path.stat()
    data=np.load(path,mmap_mode="r")
    maps=(model.get_components()*model.pre_whitener_)[:,ids]
    roi=[model.ch_names.index(k) for k in ROI]
    lateral=[model.ch_names.index(k) for k in LATERAL]
    target=[model.ch_names.index(k) for k in targets]
    def joint(x):
        z=sources(model,x)[ids]
        return x-maps@z
    names=pilot["channels"]
    keep=np.setdiff1d(np.arange(model.n_components_),ids)
    probe=np.array(data[:64,5120:9216])
    test=joint(probe)
    expected=model.apply(mne.io.RawArray(probe.copy(),model.info.copy(),verbose="ERROR"),exclude=ids,n_pca_components=64,verbose="ERROR").get_data()
    api_error=float(np.max(abs(test-expected)))
    assert api_error<1e-12 and np.allclose(sources(model,probe)[keep],sources(model,test)[keep],atol=1e-8)
    assert np.max(np.abs(sources(model,test)[ids]))<1e-8
    out.mkdir()
    stats=[]
    psd_sums=np.zeros((len(variants),66,513))
    amps=[]
    sep=995484
    for row in coords:
        a,b,fb=[int(row[k]) for k in ["epoch_start","epoch_stop","output_feedback_sample"]]
        bounds=pilot["blocks"][int(row["block"])-1]
        assert a==fb-768 and b==fb+1537 and bounds["output_start"]<=a<b<=bounds["output_stop"]
        x=np.asarray(data[:,a:b])
        z=sources(model,x[:64])[ids]
        y=x.copy()
        y[:64]-=maps@z
        assert np.isfinite(y).all() and np.array_equal(x[-2:],y[-2:])
        amps.append([[np.ptp(v,axis=1),np.abs(np.diff(v)).max(axis=1)] for v in (x,y)])
        rec=dict(task=row["task"],trial=int(row["trial_number"]),feedback_output=fb,edge_flag=row["edge_review"],
                 pun212_tail=(historical_burst and row["task"]=="PUN" and row["trial_number"]=="212"))
        for j,name in enumerate(variants):
            if j<2:
                v=(x,y)[j]
            else:
                v=x.copy()
                v[:64]-=maps[:,j-2,None]*z[j-2]
            f,p=welch(v,fs=FS,nperseg=1024,noverlap=512,window="hann",detrend="constant")
            psd_sums[j]+=p
            metrics=fm(v[roi])
            for k,value in metrics.items():rec[name+"_"+k]=value
        rec["delta_db"]=rec["joint_fm_db"]-rec["before_fm_db"]
        stats.append(rec)
    write_rows(out/"paired_trials.tsv",stats)
    psd=psd_sums/len(coords)
    h=np.stack([band(f,p,30,45)+band(f,p,55,90) for p in psd])
    th=np.stack([band(f,p,4,8) for p in psd])
    amp=np.median(amps,axis=0)
    channels=[]
    for i,name in enumerate(names):
        r=dict(channel=name,before_median_ptp_v=amp[0,0,i],joint_median_ptp_v=amp[1,0,i],
               before_median_max_step_v=amp[0,1,i],joint_median_max_step_v=amp[1,1,i])
        for j,k in enumerate(variants):
            r[k+"_hf"]=h[j,i];r[k+"_theta"]=th[j,i]
        channels.append(r)
    write_rows(out/"channel_metrics.tsv",channels)
    effects={}
    def values(key):return np.array([r[key] for r in stats])
    for j,k in enumerate(variants[1:],1):
        delta=values(k+"_fm_db")-values("before_fm_db")
        idx=np.argsort(-abs(delta))[:5]
        effects[k]=dict(delta_db=distribution(delta),median_abs_delta_db=float(np.median(abs(delta))),
            p95_abs_delta_db=float(np.quantile(abs(delta),.95)),
            abs_delta_over_1db_descriptive=int(sum(abs(delta)>1)),
            roi_power_pct=distribution(100*(values(k+"_roi_power")/values("before_roi_power")-1)),
            baseline_power_pct=distribution(100*(values(k+"_baseline_power")/values("before_baseline_power")-1)),
            pooled_lateral_hf_pct=100*(h[j,lateral].sum()/h[0,lateral].sum()-1),
            target_channel_hf_pct={n:100*(h[j,i]/h[0,i]-1) for i,n in zip(target,targets)},
            roi_welch_theta_pct=100*(th[j,roi].sum()/th[0,roi].sum()-1),
            extreme_trials=[dict(task=stats[i]["task"],trial=stats[i]["trial"],delta_db=delta[i],
                   post_log_change=stats[i][k+"_mean_log_roi"]-stats[i]["before_mean_log_roi"],
                   base_log_change=stats[i][k+"_mean_log_baseline"]-stats[i]["before_mean_log_baseline"]) for i in idx])
    burst,tail,tail_probe={},{},{}
    if historical_burst:
        # Characterize the held event under identical scaling before/after subtraction.
        u=np.arange(-FS,FS+1)
        x=data[:64,sep-FS:sep+FS+1]
        yy=joint(x)
        af=names.index("AF7")
        tail=next(r for r in stats if r["pun212_tail"])
        last=tail["feedback_output"]+1536
        reference=np.max(abs(x[af]))
        burst={}
        for v,k in [(x,"before"),(yy,"joint")]:
            core=np.abs(u)<=77
            hits=u[np.abs(v[af])>=.05*reference]
            burst[k]=dict(af7_peak_mveq=float(np.abs(v[af]).max()*1e3),scalp_peak_mveq=float(np.abs(v[:,core]).max()*1e3),
                 scalp_peak_channel=names[int(np.unravel_index(np.argmax(abs(v[:,core])),v[:,core].shape)[0])],
                 core_scalp_rms_mveq=float(np.sqrt(np.mean(v[:,core]**2))*1e3),
                 af7_5pct_first_last_count=[int(hits[0]),int(hits[-1]),len(hits)] if len(hits) else [],
                 epoch_last_51_roi_peak_uveq=float(np.abs(v[roi][:,(u<=last-sep)&(u>last-sep-51)]).max()*1e6))
        tx=data[:64,tail["feedback_output"]-768:last+1]
        tail_probe={}
        for k,v in [("before",tx),("joint",joint(tx))]:
            modified=v[roi].copy()
            modified[:,-77:]=0
            tail_probe[k]=fm(modified)["fm_db"]-tail[k+"_fm_db"]
    # Select by absolute change for QC only; typical example is closest to median change.
    delta=values("delta_db")
    med=int(np.argmin(np.abs(delta-np.median(delta))))
    worst=int(np.argmax(abs(delta)))
    fig,ax=plt.subplots(2,2,figsize=(12,7),layout="constrained")
    for j,k in enumerate(["before","joint"]):
        ax[0,0].semilogy(f[2:241],psd[j,lateral][:,2:241].mean(axis=0)*1e12,label=k)
    ax[0,0].set(title="Lateral-channel mean Welch spectrum | 560 epochs",xlabel="Hz",ylabel="µV-equivalent²/Hz")
    ax[0,0].legend()
    ax[0,1].hist(delta,bins=40,color="#456e8a")
    ax[0,1].set(title="Paired trial FMtheta change",xlabel="Joint minus before (dB)",ylabel="Trials")
    for axis,idx in zip(ax[1],(med,worst)):
        r=stats[idx];fback=r["feedback_output"]
        v=data[:64,fback-768:fback+1537];clean=joint(v)
        for k,y in [("before",v),("joint",clean)]:
            axis.plot(np.arange(-768,1537)/FS,y[roi].mean(axis=0)*1e6,lw=.85,label=k)
        axis.axvspan(-.3,-.2,alpha=.12,color="gray");axis.axvspan(.25,.5,alpha=.12,color="green")
        axis.set(title=f"{r['task']} {r['trial']} | Δ {r['delta_db']:+.2f} dB",xlabel="Seconds from feedback",ylabel="ROI mean µV-equivalent")
        axis.legend()
    fig.savefig(out/"removal_comparison.png",dpi=150);plt.close(fig)
    if historical_burst:
        fig,ax=plt.subplots(1,2,figsize=(10,3.8),layout="constrained")
        for v,k in [(x,"before"),(yy,"joint")]:
            ax[0].plot(u/FS*1000,v[af]*1000,label=k,lw=.9)
            ax[1].plot(u/FS*1000,np.sqrt(np.mean(v**2,axis=0))*1000,label=k,lw=.9)
        for a,title in zip(ax,["AF7","Scalp RMS"]):
            a.set(xlim=(-120,120),title=title,xlabel="Milliseconds from held burst",ylabel="mV-equivalent")
            a.axvline((last-sep)/FS*1000,color="k",ls=":",label="PUN 212 last sample");a.legend()
        fig.savefig(out/"held_burst.png",dpi=135);plt.close(fig)
    assert (stat.st_size,stat.st_mtime_ns)==(path.stat().st_size,path.stat().st_mtime_ns)
    assert not model.exclude
    write_json(out/"assessment.json",dict(effects=effects,held_burst=burst,pun212=tail,late_77_samples_zero_probe_delta_db=tail_probe,
        api_max_abs_error_v=api_error,model_sha256=json.loads((fit/"fit_checks.json").read_text())["model_sha256"],
        removed_components=ids,script_sha256=sha(Path(__file__)),input_file_size_bytes=stat.st_size,input_mtime_ns=stat.st_mtime_ns,
        source_coordinates_sha256=sha(pilot_dir/"trial_coordinates.tsv"),wavelet_frequencies=FREQS.tolist(),roi=ROI,lateral=LATERAL,
        signal_units="reader-scaled; acquisition calibration unknown",welch="2 s Hann, 50% overlap, mean over all complete feedback epochs; fast = 30-45 plus 55-90 Hz",
        power_pct="Percent change in arithmetic mean Morlet power per trial; FMtheta uses mean log-ratio over channels, bins and ROI times.",
        taper="20 samples per edge; 52-sample time-domain baseline; 7 cycles; implicit zero extension",
        power_baseline_indices_inclusive=[615,665],roi_indices_inclusive=[896,1024],
        max_wavelet_half_samples=682,all_trials=560,persisted_cleaned_data=False,final_exclusions=[]))
    print("560 paired trial diagnostics saved",flush=True)


if __name__=="__main__":
    evaluate()

