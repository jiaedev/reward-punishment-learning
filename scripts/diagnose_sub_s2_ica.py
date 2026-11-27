"""Component diagnostics from the saved sub-s2 ICA model, with no cleaning."""
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import mne
import numpy as np
from scipy.signal import find_peaks, welch

from fit_ica_trial import band, rows, sources, write_json, write_rows
from fit_sub_s2_ica import FS, LENGTH, LOCAL, PUBLIC, matrix, sha, signal_input

FRONT=["Fp1","Fpz","Fp2","AF7","AF3","AFz","AF4","AF8"]
TEMP=["FT7","FT8","T7","T8","TP7","TP8"]


def auxiliary_events(filtered, standardized, selection):
    """Screen for repeated auxiliary deflections without assigning a physiological label."""
    summaries=[]
    profiles=[]
    contrasts=[]
    events=[]
    for e in range(2):
        centers=filtered[:,-2+e,2*FS:6*FS].ravel()
        med=np.median(centers)
        mad=np.median(np.abs(centers-med))*1.4826
        threshold=3*mad
        segments=[]
        for i,w in enumerate(selection):
            x=filtered[i,-2+e]
            peaks=find_peaks(np.abs(x[2*FS:6*FS]-med),height=threshold,distance=int(.35*FS))[0]+2*FS
            for peak in peaks:
                if peak < 2*FS+128 or peak >= 6*FS-128:
                    continue
                events.append(dict(aux=e+1,window=i+1,task=w["task"],output_sample=int(w["output_start"])+int(peak)))
                segments.append(standardized[i,:,peak-128:peak+129])
        if not segments:
            raise ValueError("No repeated auxiliary events for the specified diagnostic")
        # Absolute source activity avoids cancellation from arbitrary sign or mixed polarities.
        profile=np.mean(np.abs(segments),axis=0)
        profiles.append(profile)
        contrasts.append(profile[:,103:154].mean(axis=1)-
                         .5*(profile[:,:26].mean(axis=1)+profile[:,-26:].mean(axis=1)))
        selected=[r for r in events if r["aux"]==e+1]
        summaries.append(dict(aux=e+1,median=float(med),threshold_above_median_abs_v=float(threshold),
                              count=len(selected),windows=len({r["window"] for r in selected}),
                              by_task={t:sum(r["task"]==t for r in selected) for t in ["PUN","REW"]}))
    return summaries,profiles,contrasts,events


def diagnostics(public=PUBLIC, model_path=LOCAL/"trial-ica.fif", signal_path=None, participant="sub-s2",
                held_windows=None):
    out=public/"components"
    if out.exists():
        raise FileExistsError(out)
    checks=json.loads((public/"fit_checks.json").read_text())
    assert checks["model_sha256"]==sha(model_path)
    selection=rows(public/"training_windows.tsv")
    settings=json.loads((public/"settings.json").read_text())
    ica=mne.preprocessing.read_ica(model_path,verbose="ERROR")
    x=signal_input() if signal_path is None else np.load(signal_path,mmap_mode="r")
    full=matrix(x,selection)
    assert hashlib.sha256(full[:64].tobytes()).hexdigest()==settings["training_sha256"]
    assert ica.exclude==[] and ica.ch_names==settings["channels"]
    z=sources(ica,full[:64])
    mu=z.mean(axis=1)
    sd=z.std(axis=1)
    assert np.all(sd>0) and np.isfinite(z).all()
    n=ica.n_components_
    maps=ica.get_components()
    map_power=maps**2
    def spatial(names):
        return map_power[[ica.ch_names.index(k) for k in names]].sum(axis=0)/map_power.sum(axis=0)
    front,temporal=spatial(FRONT),spatial(TEMP)
    windows=z.reshape(n,len(selection),LENGTH).transpose(1,0,2)
    standardized=(windows-mu[None,:,None])/sd[None,:,None]
    aux=full[-2:].reshape(2,len(selection),LENGTH).transpose(1,0,2)
    both=np.concatenate([windows,aux],axis=1)
    filt=np.stack([mne.filter.filter_data(w,FS,1.,10.,method="fir",l_trans_bandwidth=1.,
                h_trans_bandwidth=2.5,phase="zero",pad="reflect_limited",verbose="ERROR") for w in both])
    corr=np.corrcoef(filt[:,:,2*FS:6*FS].transpose(1,0,2).reshape(n+2,-1))[:n,-2:]
    f,p=welch(windows,fs=FS,nperseg=2*FS,noverlap=FS,axis=-1)
    psd=p.mean(axis=0)
    total=band(f,psd,1,100)
    hf=(band(f,psd,30,45)+band(f,psd,55,90))/total
    low,theta=band(f,psd,1,4)/total,band(f,psd,4,8)/total
    ev,profiles,delta,events=auxiliary_events(filt,standardized,selection)
    def held(a,b):
        assert not any(a<int(w["output_stop"]) and b>int(w["output_start"]) for w in selection)
        return np.abs((sources(ica,x[:64,a:b])-mu[:,None])/sd[:,None]).max(axis=1)
    if held_windows is None:
        held_windows = [(995484-77, 995484+78), (6*FS,10*FS), (18*FS,22*FS)]
    held_values = np.stack([held(a,b) for a,b in held_windows]) if held_windows else np.zeros((1,n))
    burst=held_values[0]
    short=held_values[1:].max(axis=0) if len(held_values)>1 else burst
    if participant!="sub-s2":
        write_json(public/"held_projections.json",dict(intervals=held_windows,peak_by_window_sd=held_values.tolist()))
    # For each component show a training window with typical RMS, with an absolute time label.
    rms=np.sqrt(np.mean(standardized**2,axis=2))
    representative=np.argmin(np.abs(rms-np.median(rms,axis=0)),axis=0)
    stats=[]
    for ic in range(n):
        strongest=int(np.argmax(map_power[:,ic]))
        idx=int(representative[ic])
        stats.append(dict(component=f"IC{ic:02d}",peak_channel=ica.ch_names[strongest],
                          peak_channel_map_share=float(map_power[strongest,ic]/map_power[:,ic].sum()),
                          frontal_share=float(front[ic]),temporal_share=float(temporal[ic]),
                          slow_fraction=float(low[ic]),theta_fraction=float(theta[ic]),hf_fraction=float(hf[ic]),
                          eog1_r=float(corr[ic,0]),eog2_r=float(corr[ic,1]),
                          eog1_event_delta_sd=float(delta[0][ic]),eog2_event_delta_sd=float(delta[1][ic]),
                          burst_peak_sd=float(burst[ic]),short_flank_peak_sd=float(short[ic]),
                          trace_output_start=int(selection[idx]["output_start"]),trace_task=selection[idx]["task"]))
    assert np.isfinite(np.array([[r[k] for k in r if isinstance(r[k],float)] for r in stats])).all()
    out.mkdir()
    write_rows(out/"components.tsv",stats)
    write_rows(out/"auxiliary_events.tsv",events)
    write_json(out/"diagnostics.json",dict(model_sha256=checks["model_sha256"],script_sha256=sha(Path(__file__)),
        n_components=n,training_windows=len(selection),auxiliary_events=ev,
        event_method="Separate 1-10 Hz filtered EOG1/2 absolute deflections relative to pooled median (>3 scaled MAD, >=0.35 s apart). Within each window use 2-6 s with an extra 0.25 s event guard. Events may coincide across auxiliaries. No blink or heartbeat labels.",
        event_delta="Unfiltered source absolute training-z excursion around events: mean over +/-25 samples less mean over both 26-sample flanks at +/-0.20-0.25 s. Diagnostic without independent validation.",
        eog_r="1-10 Hz, 2 s trimmed per edge, pooled, fitted scalp data vs auxiliaries outside ICA.",
        power="Window-wise 2 s Hann Welch, 50% overlap. Integrated fractions relative to 1-100 Hz; HF = 30-45 + 55-90 Hz.",
        frontal=FRONT,temporal=TEMP,held_output_intervals=held_windows,
        peak_scaling="Held interval max absolute source deviation from its training mean / training SD.",
        training_trace="Window with RMS closest to component median across windows.",
        component_exclusions=[],trial_exclusions=[]))
    # Give each map its own symmetric color range. Signs and scales are solution-specific.
    def draw_map(ax,ic):
        vmax=float(np.abs(maps[:,ic]).max())
        mne.viz.plot_topomap(maps[:,ic],ica.info,axes=ax,show=False,contours=0,vlim=(-vmax,vmax),sensors=False)
    fig,axes=plt.subplots(int(np.ceil(n/9)),9,figsize=(13,11),layout="constrained")
    for ic,ax in enumerate(axes.flat):
        if ic>=n:
            ax.set_axis_off()
            continue
        draw_map(ax,ic)
        ax.set_title(f"IC{ic:02d}  {stats[ic]['peak_channel']}",fontsize=9)
    fig.suptitle(f"{participant} | {n} Infomax spatial maps · template positions · independent color scales")
    fig.savefig(out/"topographies.png",dpi=145)
    plt.close(fig)
    with PdfPages(out/"component_atlas.pdf") as pdf:
        for start in range(0,n,7):
            fig,axes=plt.subplots(7,4,figsize=(12,15),width_ratios=[1,2.5,1.7,1.6],layout="constrained")
            for col,title in enumerate(["Scalp map","Typical 8 s trace (training SD)","Welch PSD (source units²/Hz)","Auxiliary peak alignment"]):
                axes[0,col].set_title(title,fontsize=9)
            for j,ic in enumerate(range(start,min(n,start+7))):
                a,b,c,d=axes[j]
                idx=representative[ic]
                draw_map(a,ic)
                a.text(0,.02,f"IC{ic:02d}",transform=a.transAxes,weight="bold")
                b.plot(np.arange(LENGTH)/FS,standardized[idx,ic],lw=.45)
                b.set_xlabel(f"Seconds from sample {stats[ic]['trace_output_start']}  ({selection[idx]['task']})",fontsize=8)
                c.semilogy(f[2:241],psd[ic,2:241],lw=.9)
                c.axvspan(4,8,alpha=.15,color="green")
                c.set_xlabel(f"Hz   |   theta {theta[ic]:.2f}   HF {hf[ic]:.2f}",fontsize=8)
                for e in range(2):
                    d.plot(np.arange(-128,129)/FS,profiles[e][ic],label=f"aux {e+1}",lw=1)
                d.axvline(0,color=".5",lw=.5)
                d.set_xlabel(f"Seconds  |  r {corr[ic,0]:+.2f}, {corr[ic,1]:+.2f}",fontsize=8)
                if j==0: d.legend(fontsize=7)
                for ax in (b,c,d): ax.tick_params(labelsize=7)
            fig.suptitle(f"{participant} | IC{start:02d}–IC{min(n-1,start+6):02d}   •   auxiliary-aligned mean |z|   •   no components removed")
            pdf.savefig(fig,dpi=110)
            plt.close(fig)
    fig,axs=plt.subplots(2,1,figsize=(10,6),layout="constrained")
    axs[0].bar(np.arange(n),burst,color="#35658c")
    axs[0].set(ylabel="Peak |training SD|",xlabel="Sub-s2 component",title="First held interval | source projection")
    axs[1].scatter(temporal,hf,c=front,cmap="viridis")
    for i in np.argsort(temporal*hf)[-5:]:
        axs[1].annotate(stats[i]["component"],(temporal[i],hf[i]),fontsize=8)
    axs[1].set(xlabel="Temporal fraction of squared map loadings",ylabel="High-frequency power fraction",title="Temporal / fast-activity review leads")
    fig.savefig(out/"held_and_spectral.png",dpi=140)
    plt.close(fig)


if __name__=="__main__":
    diagnostics()

