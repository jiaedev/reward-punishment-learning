"""Validate proposed TFR axes/support on synthetic signals and saved QC metadata only.

No EEG samples are loaded, no trial eligibility is decided, and no scientific
TFR is produced. Candidate conventions remain subject to researcher approval.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np
from mne.time_frequency import morlet, tfr_array_morlet

FS = 512
FREQS = np.arange(19, 37) * 0.22
ROI = ["Fz", "F1", "F2", "FCz", "FC1", "FC2"]
FLAGS = ["amplitude_candidate", "abrupt_change_candidate", "high_frequency_candidate",
         "anterior_excursion_candidate", "known_transient", "block_edge_review_6s",
         "any_signal_candidate", "any_review_flag"]


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def dump(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False)


def table(path, values):
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(values[0]), delimiter="\t")
        w.writeheader(); w.writerows(values)


def transform(x, frequencies=FREQS, fft=True, zero_mean=True):
    return tfr_array_morlet(x[None, None], FS, frequencies, n_cycles=7,
                           zero_mean=zero_mean, use_fft=fft, decim=1,
                           output="complex", n_jobs=1, verbose="ERROR")[0, 0]


def mask(t, lo, hi):
    return (t >= lo) & (t <= hi)


def db(power, baseline):
    denominator = power[:, baseline].mean(axis=-1, keepdims=True)
    assert np.isfinite(power).all() and np.all(denominator > 0)
    assert np.all(power > 0)
    return 10 * np.log10(power / denominator)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", required=True)
    parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    base = root / "data/derivatives/sub-s1/feedback_epochs_v1"
    out = base.parent / "tfr_settings_validation_v1"
    if out.exists():
        raise FileExistsError("Refusing to overwrite TFR settings validation")
    protected = {str(p): [p.stat().st_size, p.stat().st_mtime_ns]
                 for p in base.iterdir() if p.is_file()}
    manifest = json.loads((base / "manifest.json").read_text())
    metadata = rows(base / "epoch_metadata.tsv")
    qc = rows(base / "epoch_qc.tsv")
    times = np.load(base / "times.npy")
    assert np.array_equal(times, np.arange(-768, 1537) / FS)
    assert len(metadata) == len(qc) == 560
    assert all(c in manifest["channels"][:64] for c in ROI)
    assert all(r["trial_excluded"] == "False" for r in qc)
    time_masks = {"time_domain_baseline": mask(times, -1.5, -1.4),
                  "power_baseline": mask(times, -.3, -.2),
                  "theta_roi": mask(times, .25, .5), "display_crop": mask(times, -.3, 2)}
    axes = {k: dict(first_s=float(times[v][0]), last_s=float(times[v][-1]),
                    samples=int(v.sum()), first_epoch_index=int(np.flatnonzero(v)[0]),
                    last_epoch_index=int(np.flatnonzero(v)[-1])) for k,v in time_masks.items()}
    cropped = times[time_masks["display_crop"]]
    nearest_start = int(np.argmin(abs(times + .3)))
    nearest_crop = times[nearest_start:]
    axes["matlab_indices_on_physical_crop"] = dict(baseline_1_53=cropped[[0,52]].tolist(),
        roi_283_411=cropped[[282,410]].tolist())
    axes["matlab_indices_on_nearest_start_crop"] = dict(baseline_1_53=nearest_crop[[0,52]].tolist(),
        roi_283_411=nearest_crop[[282,410]].tolist())
    literal = np.arange(1,228)*.22
    axes["frequency"] = dict(literal_count=len(literal), literal_last_hz=float(literal[-1]),
        matlab_indices_7_12_literal_hz=literal[6:12].tolist(), theta_candidate_hz=FREQS.tolist(),
        theta_bins=len(FREQS), original_axis_recovered=False)
    waves = morlet(FS, FREQS, n_cycles=7, zero_mean=True)
    half = max((len(w)-1)//2 for w in waves)
    support=[]
    for f in [.22, 2.42, 2.64, 4., *FREQS, 8., 50.]:
        w=morlet(FS, [f], n_cycles=7, zero_mean=True)[0];h=(len(w)-1)//2
        sigma=7/(2*np.pi*f)
        support.append(dict(frequency_hz=float(f), sigma_t_s=float(sigma),
            half_samples=h, half_s=h/FS, kernel_samples=len(w), fits_epoch=len(w)<=len(times),
            baseline_missing_left_samples=max(0,h-axes["power_baseline"]["first_epoch_index"]),
            full_crop_missing_right_samples=max(0,axes["display_crop"]["last_epoch_index"]+h-len(times)+1),
            amplitude_FWHM_s=float(2*np.sqrt(2*np.log(2))*sigma)))
    geometry=[]
    for r in metadata:
        f=int(r["output_feedback_sample"]);b=manifest["blocks"][int(r["block"])-1]
        item=dict(task=r["task"],trial=int(r["trial_number"]),block=int(r["block"]),
            existing_edge_flag=r["block_edge_review_6s"]=="True")
        for k,v in time_masks.items():
            if k=="time_domain_baseline":continue
            first=f+int(round(times[v][0]*FS))-half
            last=f+int(round(times[v][-1]*FS))+half
            item[k+"_kernel_crosses_block"] = first<b["output_start"] or last>=b["output_stop"]
            item[k+"_first_relative_s"]=(first-f)/FS
            item[k+"_last_relative_s"]=(last-f)/FS
        geometry.append(item)
    counts=[]
    for task in ["REW","PUN"]:
        for valence in ["all","positive","negative"]:
            group=[r for r in qc if r["task"]==task and (valence=="all" or r["feedback_valence"]==valence)]
            counts.append(dict(task=task,valence=valence,epochs=len(group),
                **{flag:sum(r[flag]=="True" for r in group) for flag in FLAGS}))
    # Test-only explicit edge taper; original edge allocation/formula is unavailable.
    taper=np.ones(len(times));ramp=np.sin(np.linspace(0,np.pi/2,20))**2
    taper[:20]=ramp;taper[-20:]=ramp[::-1]
    synth=np.sin(2*np.pi*6*times)*(1+np.exp(-((times-.375)/.15)**2))+.2*np.cos(2*np.pi*10*times)
    centered=synth-synth[time_masks["time_domain_baseline"]].mean()
    tapered=centered*taper
    z=transform(tapered);direct=transform(tapered,fft=False)
    assert np.allclose(z,direct,rtol=1e-10,atol=1e-12)
    zfalse=transform(tapered,zero_mean=False)
    # Positive gain must cancel within-trial frequency-wise dB normalization.
    power=abs(z)**2;scaled=abs(transform(tapered*3))**2
    normalized=db(power,time_masks["power_baseline"])
    assert np.allclose(db(scaled,time_masks["power_baseline"]),normalized,rtol=1e-9,atol=1e-9)
    assert np.allclose((power/power[:,time_masks["power_baseline"]].mean(axis=-1,keepdims=True))[:,time_masks["power_baseline"]].mean(axis=-1),1)
    mean_db_baseline=normalized[:,time_masks["power_baseline"]].mean(axis=-1)
    # Padded and extended synthetic references are alternatives, not recovered data.
    reflected=transform(np.pad(tapered,(half,half),mode="reflect"))[:,half:-half]
    extended_t=np.arange(-1536,2561)/FS
    extended=np.sin(2*np.pi*6*extended_t)*(1+np.exp(-((extended_t-.375)/.15)**2))+.2*np.cos(2*np.pi*10*extended_t)
    extended-=synth[time_masks["time_domain_baseline"]].mean()
    full=transform(extended);start=int(round((times[0]-extended_t[0])*FS))
    continuation=full[:,start:start+len(times)]
    pad_comparison={}
    for name,c in [("zero_padded_epoch",z),("reflected_tapered_epoch",reflected)]:
        p=abs(c)**2;ref=abs(continuation)**2
        pad_comparison[name]={k:float(np.max(abs(p[:,v]-ref[:,v]))/np.max(ref[:,v])) for k,v in time_masks.items() if k!="time_domain_baseline"}
        pad_comparison[name]["mean_roi_db_minus_continuation_db"]=float((db(p,time_masks["power_baseline"])-db(ref,time_masks["power_baseline"]))[:,time_masks["theta_roi"]].mean())
    impulse=np.zeros(len(times));impulse_index=768+1353;impulse[impulse_index]=1
    iz=transform(impulse);response=abs(iz)**2
    baseline=time_masks["power_baseline"];roi=time_masks["theta_roi"]
    assert np.max(abs(iz[:,roi]))<1e-12 and np.max(abs(iz[:,baseline]))<1e-12
    peak=response.max(axis=1,keepdims=True)
    impulse_results=dict(relative_s=float(times[impulse_index]),max_roi_complex=float(np.max(abs(iz[:,roi]))),
        max_baseline_complex=float(np.max(abs(iz[:,baseline]))),
        relative_power_at_2s=(response[:,np.flatnonzero(times==2)[0]]/peak[:,0]).tolist(),
        caution="Isolated impulse after preprocessing; not a bound on previously filtered real artifact spread")
    rejected_low=False
    try:transform(tapered,frequencies=[.22])
    except ValueError as error:
        rejected_low=True;low_error=str(error)
    assert rejected_low
    # A 6 Hz sine should peak near 6 Hz; no actual EEG or FMtheta is computed.
    pure=transform(np.sin(2*np.pi*6*times));central=mask(times,0,.5)
    peak_f=float(FREQS[np.argmax((abs(pure)**2)[:,central].mean(axis=-1))])
    assert abs(peak_f-6)<=.22
    # Pointwise logarithm then averaging differs from logarithm of averaged ratios.
    ratios=np.array([1.,4.]);order_test=dict(mean_db=float(np.mean(10*np.log10(ratios))),db_mean_ratio=float(10*np.log10(ratios.mean())))
    summary=dict(status="settings_validation_only_no_scientific_TFR",versions=dict(mne=mne.__version__,numpy=np.__version__),
        axes=axes,maximum_theta_half_support_samples=half,maximum_theta_half_support_s=half/FS,
        block_crossing_counts={k:sum(r[k] for r in geometry) for k in geometry[0] if k.endswith("crosses_block")},
        signal_candidates=sum(r["any_signal_candidate"]=="True" for r in qc),edge_candidates=sum(r["block_edge_review_6s"]=="True" for r in qc),
        synthetic_checks=dict(fft_direct_max_abs=float(np.max(abs(z-direct))),zero_mean_difference_relative=float(np.max(abs(z-zfalse))/np.max(abs(z))),
            gain_cancellation_passed=True,baseline_ratio_mean_one=True,baseline_mean_db_range=[float(mean_db_baseline.min()),float(mean_db_baseline.max())],
            six_hz_peak_hz=peak_f,log_order=order_test,low_frequency_rejected=low_error,padding=pad_comparison,isolated_transient=impulse_results),
        candidate=dict(cycles=7,zero_mean=True,support="MNE +/-5 sigma",frequencies=FREQS.tolist(),decim=1,
            taper="20 samples at each edge; sin(linspace(0,pi/2,20))**2 and reversed; assumption",
            baseline="per trial/channel/frequency arithmetic power mean then 10 log10 ratio; helper not recovered",
            adopted=False),actual_EEG_loaded=False,trial_exclusions=0)
    assert all([Path(p).stat().st_size,Path(p).stat().st_mtime_ns]==v for p,v in protected.items())
    out.mkdir()
    dump(out/"validation.json",summary);table(out/"kernel_support.tsv",support)
    table(out/"trial_support_geometry.tsv",geometry);table(out/"artifact_flag_counts.tsv",counts)
    dump(out/"provenance.json",dict(script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        input_file_stats=protected,date="2026-11-10",existing_inputs_unchanged=True))
    fig,axs=plt.subplots(1,2,figsize=(13,5))
    for f in [4.,4.18,6.,8.]:
        w=morlet(FS,[f],n_cycles=7,zero_mean=True)[0];tt=(np.arange(len(w))-(len(w)-1)/2)/FS
        axs[0].plot(tt,abs(w)/max(abs(w)),label=f"{f:g} Hz")
    axs[0].legend();axs[0].set(title="7-cycle MNE envelopes; +/-5 sigma",xlabel="Seconds from kernel center",ylabel="Relative amplitude")
    for j in [0,8,-1]:axs[1].semilogy(times,np.maximum(response[j]/peak[j],1e-30),label=f"{FREQS[j]:g} Hz")
    axs[1].axvspan(-.3,-.2,color="blue",alpha=.15,label="Power baseline")
    axs[1].axvspan(.25,.5,color="green",alpha=.15,label="Theta ROI")
    axs[1].axvline(times[impulse_index],color="red",ls="--")
    axs[1].set(title="Synthetic late impulse only; no real EEG",xlabel="Seconds from feedback",ylabel="Power / impulse response peak",ylim=(1e-18,2))
    axs[1].legend(fontsize=8);fig.tight_layout();fig.savefig(out/"kernel_and_transient_support.png",dpi=160);plt.close(fig)
    print(json.dumps(summary,indent=2))


if __name__=="__main__":main()
