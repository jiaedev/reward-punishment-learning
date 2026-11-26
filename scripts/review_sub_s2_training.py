"""Read-only, bounded review of the existing sub-s2 ICA training proposals."""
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
from scipy.signal import find_peaks, welch

ROOT = Path(__file__).resolve().parents[1]
PILOT = Path("results/stage7c-sub-s2-pilot")
BRANCH = Path("data/derivatives/sub-s2/stage7c_pilot_v1")
FS = 512
CENTER = 995484
ROI = ["Fz", "F1", "F2", "FCz", "FC1", "FC2"]


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def hash_small(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize_window(x, channels):
    """x is the archived ICA preparation in reader-scaled microvolt-equivalent."""
    ptp = np.ptp(x, axis=1)
    fp = x[channels.index("Fp2")]
    f, power = welch(fp, fs=FS, nperseg=2*FS, noverlap=FS)
    return dict(ptp_by_channel=ptp.tolist(), median_scalp_ptp=float(np.median(ptp[:64])),
                max_scalp_step=float(np.abs(np.diff(x[:64])).max()),
                fp2_ptp_1s=np.ptp(fp.reshape(8, FS), axis=1).tolist(),
                fp2_min_max_s=[int(np.argmin(fp))/FS, int(np.argmax(fp))/FS],
                fp2_power_fraction_below_4hz=float(power[f < 4].sum()/power.sum()),
                fp2_eog_r=np.corrcoef(np.vstack([fp, x[-2:]]))[0,1:].tolist())


def run(root, output):
    if output.exists():
        raise FileExistsError(output)
    source = root/PILOT
    local = root/BRANCH
    s = json.loads((source/"summary.json").read_text())
    channels = s["channels"]
    windows = table(source/"training_candidates.tsv")
    trials = table(source/"trial_coordinates.tsv")
    rawroot = Path(json.loads((root/"config.local.json").read_text())["data_root"])
    rawset = rawroot/s["provenance"]["source_relative"]["set"]
    raw = mne.io.read_raw_eeglab(rawset, preload=False, verbose="ERROR")
    assert raw.ch_names == channels and raw.info["sfreq"] == 1024
    ica = np.load(local/"ica_input.npy", mmap_mode="r")
    analysis = np.load(local/"analysis_input.npy", mmap_mode="r")
    assert len(windows) == 14 and len(trials) == 560
    assert ica.shape == analysis.shape == (66, sum(b["output_stop"]-b["output_start"] for b in s["blocks"]))
    af, fp = channels.index("AF7"), channels.index("Fp2")
    trial = next(r for r in trials if r["task"]=="PUN" and r["trial_number"]=="212")
    stop = int(trial["epoch_stop"])
    assert not any(int(r["epoch_start"]) <= CENTER < int(r["epoch_stop"]) for r in trials)

    # Inspect the original recording in its acquisition reference before comparing branches.
    t = np.arange(-1024,1025)
    native = raw.get_data(start=2*CENTER-1024, stop=2*CENTER+1025)*1e6
    native -= np.median(native[:, t < -512], axis=1, keepdims=True)
    common = np.median(native[:64], axis=0)
    active = t[np.abs(common) >= .05*np.max(np.abs(common))]
    peaks = t[find_peaks(common, height=.1*np.max(common), distance=12)[0]]
    near = np.abs(t) <= 85
    cors = np.corrcoef(np.vstack([native[:,near],common[near]]))[-1,:-1]
    native_stop = 2*(stop-1)  # time of last included output sample, on native grid
    u = np.arange(-FS, FS+1)
    trends = {}
    traces = {}
    for key, arr in [("ica", ica), ("analysis", analysis)]:
        x = arr[:, CENTER-FS:CENTER+FS+1]*1e6
        traces[key] = x
        v = x[af]
        spans = {}
        for pct in (5,10,50):
            hits = u[np.abs(v) >= pct/100*np.max(np.abs(v))]
            spans[str(pct)] = [int(hits.min()), int(hits.max()), len(hits)]
        step = x[:,FS] - x[:,FS-1]
        tail = arr[:,stop-51:stop]*1e6
        trends[key] = dict(af7_peak=float(v[FS]), peak_fraction_spans=spans,
                           step_at_center_by_channel=step.tolist(),
                           last_51_epoch_samples_absmax_af7=float(np.abs(tail[af]).max()),
                           last_51_epoch_samples_absmax_roi=float(np.abs(tail[[channels.index(c) for c in ROI]]).max()))
    records = []
    starts = [int(w["start"]) for w in windows]
    assert all(b-a == 4096 for a,b in zip(starts, [int(w["stop"]) for w in windows]))
    assert all(not (i <= CENTER < i+4096) for i in starts)
    proposed = [ica[:,i:i+4096]*1e6 for i in starts]
    mean = np.concatenate([x[:64] for x in proposed],axis=1).mean(axis=1,keepdims=True)
    def energy(x):
        return float(np.square(x[:64]-mean).sum())
    total = sum(map(energy, proposed))
    for w,x in zip(windows, proposed):
        rec = summarize_window(x, channels)
        assert np.isclose(max(rec["ptp_by_channel"][:64]), float(w["max_scalp_ptp_v"])*1e6)
        rec.update(block=int(w["block"]), task=w["task"], start=int(w["start"]),
                   stop=int(w["stop"]), energy_share=energy(x)/total)
        records.append(rec)
    high = ica[:,991744:995840]*1e6
    # One illustrative alternative centered on the union of the two short-block candidates.
    alt_start = (starts[0]+starts[1])//2
    alternate = ica[:,alt_start:alt_start+4096]*1e6
    alt = summarize_window(alternate, channels)
    ah = energy(alternate)
    alt.update(start=alt_start, stop=alt_start+4096, hypothetical_share=ah/(sum(map(energy,proposed[2:]))+ah))
    report = dict(participant="sub-s2", fs=FS, units="MNE reader-scaled microvolt-equivalent; acquisition calibration unresolved",
                  channels=channels, input_paths=[PILOT.as_posix(),BRANCH.as_posix(),s["provenance"]["source_relative"]["set"],s["provenance"]["source_relative"]["fdt"]],
                  pilot_sha256={n:hash_small(source/n) for n in ("summary.json","training_candidates.tsv","trial_coordinates.tsv")},
                  script_sha256=hash_small(Path(__file__)), center_output=CENTER, center_native=2*CENTER,
                  native_baseline="Per-channel median [-1,-0.5) s. Common trace is pointwise scalp64 median.",
                  native_common_5pct_offsets=[int(active.min()),int(active.max())], native_common_5pct_count=len(active),
                  native_common_5pct_samples_at_or_before_last_epoch_sample=int(np.sum(2*CENTER+active<=native_stop)),
                  native_common_positive_peaks_offsets=peaks.tolist(), native_local_correlations_scales="Pearson r with common median over +/-85 native samples",
                  min_scalp_common_r=float(cors[:64].min()), auxiliaries_common_r=cors[-2:].tolist(),
                  branches=trends, branch_span_definition="First/last output offset and count above fraction of max absolute AF7 within +/-1 s; gaps allowed.",
                  neighboring_trial=trial, qc_only=True, windows=records, illustrative_alternative=alt,
                  energy_definition="Scalp sum of squared samples about the original 14-window channel mean; common centering for all comparisons. No ICA leverage or weights estimated.",
                  extra_8s=[991744,995840], extra_8s_share_if_appended=energy(high)/(total+energy(high)),
                  window_psd="Fp2 Welch, 2 s Hann, 50% overlap, constant detrend. Fraction sums bins [0,4) Hz / all.",
                  window_eog="Whole-window zero-lag Pearson r, Fp2 against separately processed EOG1/EOG2.",
                  candidate_rank_from_pilot=s["training"]["ranks"]["pooled"]["rank"])

    # Separate scales expose both the widespread native signal and the average-referenced residual.
    fig, axs = plt.subplots(3,1,figsize=(10,7.4),sharex=True,layout="constrained")
    for name in ["AF7","F4","EOG1","EOG2"]:
        axs[0].plot(t/1.024,native[channels.index(name)]/1000,label=name, lw=1.2)
    axs[0].plot(t/1.024,common/1000,"k--",label="scalp median",lw=1)
    axs[0].set_title("Native recording | per-channel offset removed")
    for name in ["AF7","Fp2","Fp1","F7","Fz"]:
        axs[1].plot(u/0.512,traces["ica"][channels.index(name)]/1000,label=name,lw=1.2)
    axs[1].set_title("ICA preparation | scalp average reference")
    for key, color in [("ica","#3776a5"),("analysis","#cd6944")]:
        axs[2].plot(u/0.512,traces[key][af]/1000,label=key,lw=1.4,color=color)
    axs[2].set_title("AF7 | the two saved branches")
    for ax in axs:
        ax.axvline((stop-1-CENTER)/.512,ls=":",color=".35",lw=1.3,label="PUN 212 last sample")
        ax.set_xlim(-115,115)
        ax.set_ylabel("mV-equivalent")
        ax.legend(loc="upper right",fontsize=8,ncol=3)
        ax.grid(alpha=.18)
    axs[2].set_xlabel("Milliseconds from output sample 995484")
    fig.suptitle("sub-s2 | A shared oscillatory burst and its frontal residual",fontweight="bold")
    fig2, (a,b,c) = plt.subplots(3,1,figsize=(10,8),layout="constrained")
    z = ica[:,6*FS:22*FS]*1e6
    sec = 6+np.arange(z.shape[1])/FS
    for name in ["Fp2","AF8","Fz"]:
        a.plot(sec,z[channels.index(name)],lw=.8,label=name)
    for name in ["EOG1","EOG2"]:
        b.plot(sec,z[channels.index(name)],lw=.65,label=name)
    for ax in (a,b):
        ax.axvline(14,ls=":",color=".3")
        ax.legend(loc="upper center",ncol=3,fontsize=8)
        ax.set_xlim(6,22)
        ax.set_ylabel("µV-equivalent")
    a.set_title("PUN block 1 | two consecutive 8 s proposals, split at 14 s")
    b.set_title("Auxiliary traces on their own scale | polarity and montage unresolved")
    b.set_xlabel("Seconds from recording start")
    for j,(w,rec) in enumerate(zip(windows,records)):
        c.scatter(np.full(64,j+1),rec["ptp_by_channel"][:64],s=9,alpha=.45,color="#437ba5")
        c.scatter(j+1,rec["ptp_by_channel"][fp],s=19,marker="x",color="#a63925",label="Fp2" if j==0 else None)
    c.set_yscale("log"); c.set_xticks(range(1,15))
    c.set_title("All 14 proposals | peak-to-peak for each of 64 scalp channels")
    c.set_ylabel("µV-equivalent (log)");c.set_xlabel("Candidate in original table order")
    c.legend()
    fig2.suptitle("sub-s2 | Short-block training windows",fontweight="bold")
    output.mkdir()
    for f,n in [(fig,"transient.png"),(fig2,"training_windows.png")]:
        f.savefig(output/n,dpi=150)
        plt.close(f)
    with (output/"review.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project",type=Path,default=ROOT)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    run(args.project,args.output or args.project/"results/stage7c-sub-s2-training-review")

