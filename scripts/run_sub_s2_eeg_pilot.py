"""Run the authorized sub-s2 pre-ICA pilot with the Stage 5 signal operators."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys

import mne
import numpy as np
import scipy
from scipy.io import loadmat

from prepare_eeg_branches import (
    FS, RESAMPLER, SPECS, coordinate, file_stat, filtered, power, preflight,
    psd, read_rows, reference, resample, write_rows,
)


PROJECT = Path(__file__).resolve().parents[1]
LOCAL = PROJECT / "data/derivatives/sub-s2/stage7c_pilot_v1"
PUBLIC = PROJECT / "results/stage7c-sub-s2-pilot"
STAGE5 = PROJECT / "data/derivatives/sub-s1/preprocessing_trial_v1"
TASK_CODES = {"REW": (100, 101, 60), "PUN": (200, 201, 80)}
DOWNSAMPLE = 2
WINDOW = 8 * FS
GUARD = 6 * FS
# Match the approved Stage 5 theta axis without importing the plotting driver.
MIN_THETA_HZ = 4.18
ROI = ('Fz', 'F1', 'F2', 'FCz', 'FC1', 'FC2')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def marker(row):
    return int(row["value"][1:].replace("_", "").strip())


def participant_inputs(root, participant, crosswalk):
    """Read participant geometry and map every event and verified feedback."""
    base = root / participant / "eeg"
    stem = participant + "_task-task"
    files = {kind: base / (stem + suffix) for kind, suffix in
             {"set": "_eeg.set", "fdt": "_eeg.fdt", "events": "_events.tsv",
              "channels": "_channels.tsv", "sidecar": "_eeg.json"}.items()}
    header = loadmat(files["set"], variable_names=["pnts", "srate", "urevent", "event",
                                                  "chanlocs", "nbchan", "datfile"],
                     simplify_cells=True)
    events = read_rows(files["events"])
    channels = [c["labels"] for c in header["chanlocs"]]
    sidecar = json.loads(files["sidecar"].read_text(encoding="utf-8"))
    native_rate, size = int(header["srate"]), int(header["pnts"])
    require(native_rate == sidecar["SamplingFrequency"] == FS * DOWNSAMPLE,
            f"{participant}: expected 1024 Hz for the Stage 5 2:1 filter")
    require(channels == [r["name"] for r in read_rows(files["channels"])]
            and len(channels) == len(set(channels)) == header["nbchan"] == sidecar["EEGChannelCount"] == 66
            and channels[-2:] == ["EOG1", "EOG2"]
            and set(channels[:64]) == set(mne.channels.make_standard_montage("biosemi64").ch_names),
            f"{participant}: channel geometry differs")
    require(header["datfile"] == files["fdt"].name and files["fdt"].stat().st_size == size * 66 * 4,
            f"{participant}: invalid FDT dimensions")
    starts = [e["latency"] - 1 for e in header["urevent"] if e["type"] == "Start Epoch"]
    require(starts and starts[0] == 0 and all(a % 2 == b % 2 == 0 and b > a
            for a, b in zip(starts, starts[1:] + [size])), f"{participant}: invalid even block bounds")
    blocks = [dict(block=i, native_start=int(a), native_stop=int(b), output_start=int(a)//2,
                   output_stop=int(b)//2, duration_s=float((b-a)/native_rate))
              for i, (a, b) in enumerate(zip(starts, starts[1:] + [size]), 1)]
    require(len(events) == len(header["event"]), f"{participant}: TSV/SET event count differs")
    mapped = []
    for index, (row, event) in enumerate(zip(events, header["event"])):
        sample = int(row["sample"])
        require(event["type"] == row["value"] and event["latency"] == sample + 1,
                f"{participant}: TSV/SET event {index + 2} differs")
        entry = dict(row, source_tsv_line=index + 2, native_sample=sample,
                     output_sample=None, block=None, residual_s=None, coordinate_issue="")
        try:
            output, block, error = coordinate(sample, blocks)
            entry.update(output_sample=output, block=block, residual_s=error)
        except ValueError as exc:
            entry["coordinate_issue"] = str(exc)
            entry["block"] = next((b["block"] for b in blocks
                                   if b["native_start"] <= sample < b["native_stop"]), None)
        mapped.append(entry)
    valid = [e["output_sample"] for e in mapped if not e["coordinate_issue"]]
    require(np.all(np.diff(valid) > 0), f"{participant}: mapped events collide or reverse")
    spans = {}
    for task, (start, stop, _) in TASK_CODES.items():
        lo, = [e for e in mapped if marker(e) == start]
        hi, = [e for e in mapped if marker(e) == stop]
        require(lo["native_sample"] < hi["native_sample"], "Task markers reversed")
        spans[task] = (lo["native_sample"], hi["native_sample"])
    task_order = sorted(spans, key=lambda task: spans[task][0])
    require(spans[task_order[0]][1] < spans[task_order[1]][0], "Task spans overlap")
    trials = []
    half_kernel = max(len(w)//2 for w in mne.time_frequency.morlet(FS, [MIN_THETA_HZ], n_cycles=7, zero_mean=True))
    require(half_kernel == 682, "Stage 5 wavelet support differs")
    for link in crosswalk:
        task = link["task"]
        trial = int(link["trial_1based"])
        line = int(link["events_tsv_line"])
        e = mapped[line-2]
        native = int(link["native_sample_0based"])
        feedback = int(link["positive_feedback"])
        event = header["event"][line-2]
        require(link["participant_id"] == participant and e["native_sample"] == native
                and spans[task][0] < native < spans[task][1]
                and event["urevent"] == int(link["urevent_1based"])
                and feedback in (0, 1) and marker(e) == TASK_CODES[task][2] + feedback
                and not e["coordinate_issue"], f"{participant}: invalid feedback link at {line}")
        output, block = e["output_sample"], e["block"]
        b = blocks[block-1]
        left, right = b["output_start"], b["output_stop"]
        margin = min(output-768-left, right-1-(output+1536))
        trials.append(dict(participant_id=participant, task=task, trial_number=trial,
                           native_feedback_sample=native, output_feedback_sample=output, block=block,
                           residual_s=e["residual_s"], source_tsv_line=line,
                           urevent_1based=int(link["urevent_1based"]), positive_feedback=feedback,
                           epoch_start=output-768, epoch_stop=output+1537, unused_edge_samples=margin,
                           edge_review=margin < GUARD, epoch_in_block=margin >= 0,
                           baseline_support_in_block=left <= output-153-half_kernel and output-103+half_kernel < right,
                           roi_support_in_block=left <= output+128-half_kernel and output+256+half_kernel < right,
                           display_support_in_block=left <= output-153-half_kernel and output+1024+half_kernel < right))
    require(len(trials) == 560 and {(t["task"], t["trial_number"]) for t in trials}
            == {(task, i) for task in spans for i in range(1, 281)}
            and len({t["output_feedback_sample"] for t in trials}) == 560,
            f"{participant}: invalid or duplicate feedback coordinates")
    return dict(files=files, blocks=blocks, channels=channels, events=mapped, trials=trials,
                native_rate=native_rate, size=size, spans=spans, order=task_order)


def open_raw(inputs):
    raw = mne.io.read_raw_eeglab(inputs["files"]["set"], preload=False, verbose="ERROR")
    require(raw.info["sfreq"] == inputs["native_rate"] and raw.n_times == inputs["size"]
            and raw.ch_names == inputs["channels"], "MNE signal geometry differs")
    require(np.array_equal(np.rint(raw.annotations.onset * inputs["native_rate"]),
                           [e["native_sample"] for e in inputs["events"]])
            and raw.annotations.description.tolist() == [e["value"] for e in inputs["events"]],
            "MNE imported event identity differs")
    require(np.isfinite([ch["loc"][:3] for ch in raw.info["chs"][:64]]).all(),
            "Nonfinite scalp coordinates")
    return raw


def process_block(raw, block, arrays):
    """Keep the full block as temporal context for every channel batch."""
    a, b, c, d = (block[k] for k in ("native_start", "native_stop", "output_start", "output_stop"))
    raw_min, raw_max = np.empty(66), np.empty(66)
    for start in range(0, 66, 8):
        stop = min(66, start + 8)
        native = raw.get_data(picks=list(range(start, stop)), start=a, stop=b)
        require(np.isfinite(native).all(), f"Block {block['block']}: nonfinite source")
        raw_min[start:stop], raw_max[start:stop] = native.min(axis=1), native.max(axis=1)
        shared = resample(native, up=1, down=2, method="polyphase", window=RESAMPLER,
                          pad="reflect", verbose="ERROR")
        require(shared.shape == (stop-start, d-c), "Resampling shape differs")
        for branch, target in arrays.items():
            target[start:stop, c:d] = filtered(shared, branch)

    for target in arrays.values():
        before = hashlib.sha256(target[64:, c:d].tobytes()).digest()
        for start in range(c, d, 10 * FS):
            end = min(start+10*FS, d)
            target[:, start:end] = reference(target[:, start:end])
        require(hashlib.sha256(target[64:, c:d].tobytes()).digest() == before,
                "Scalp reference altered auxiliary channels")
    return raw_min, raw_max


def distribution(data, blocks, channels):
    """Get exact range and a reproducible sample of amplitude/step distributions."""
    lo, hi = np.full(66, np.inf), np.full(66, -np.inf)
    peak = (-1.0, "", 0, 0)
    step = (-1.0, "", 0, 0)
    mean_error = 0.
    sampled = []
    sampled_steps = []
    for b in blocks:
        start, stop = b["output_start"], b["output_stop"]
        sampled.append(np.array(data[:64, start:stop:64]))
        sampled_steps.append(data[:64, start+1:stop:64] - data[:64, start:stop-1:64])
        for cursor in range(start, stop, 10*FS):
            end = min(cursor+10*FS, stop)
            x = data[:, cursor:end]
            require(np.isfinite(x).all(), "Nonfinite branch output")
            lo, hi = np.minimum(lo, x.min(axis=1)), np.maximum(hi, x.max(axis=1))
            mean_error = max(mean_error, float(abs(x[:64].mean(axis=0)).max()))
            amp = abs(x[:64])
            i, j = np.unravel_index(amp.argmax(), amp.shape)
            peak = max(peak, (float(amp[i, j]), channels[i], int(cursor+j), b["block"]))
            delta = abs(np.diff(data[:64, max(start, cursor-1):end], axis=1))
            if delta.size:
                i, j = np.unravel_index(delta.argmax(), delta.shape)
                step = max(step, (float(delta[i, j]), channels[i],
                                  int(max(start, cursor-1)+j+1), b["block"]))
    require(mean_error < 1e-12, "Scalp mean is not numerically zero")
    return dict(shape=list(data.shape), dtype=str(data.dtype), all_finite=True,
                auxiliary_preserved_by_reference=True, max_scalp_mean_abs_v=mean_error,
                min_v=lo.tolist(), max_v=hi.tolist(), peak_and_step_units="reader-scaled V",
                peak_scalp=dict(zip(("value","channel","output_sample","block"), peak)),
                largest_within_block_scalp_step=dict(zip(("value","channel","output_sample","block"), step)),
                absolute_scalp_quantiles_v=np.quantile(abs(np.concatenate(sampled, axis=1)),
                                                       [.5, .95, .99, .999]).tolist(),
                absolute_step_quantiles_v=np.quantile(abs(np.concatenate(sampled_steps, axis=1)),
                                                      [.5, .95, .99, .999]).tolist())


def singular_summary(x):
    require(x.shape[1] > x.shape[0] and np.isfinite(x).all(), "Invalid training matrix")
    s = np.linalg.svd(x-x.mean(axis=1, keepdims=True), compute_uv=False)
    tol = float(s[0]*max(x.shape)*np.finfo(float).eps)
    rank = int(np.sum(s > tol))
    return dict(samples=x.shape[1], seconds=x.shape[1]/FS, rank=rank,
                tolerance_v=tol, singular_values_v=s.tolist(),
                retained_condition_number=float(s[0]/s[rank-1]))


def training_screen(data, inputs):
    """Screen continuous windows and propose a geometry-only training sample."""
    windows = []
    chosen = []
    for block in inputs["blocks"]:
        start, stop = block["output_start"], block["output_stop"]
        for task in inputs["order"]:
            native_a, native_b = inputs["spans"][task]
            # Training windows must be wholly inside the native task span.
            left, right = max(start+GUARD, (native_a+1)//2), min(stop-GUARD, native_b//2)
            group = []
            for a in range(left, right-WINDOW+1, WINDOW):
                b = a+WINDOW
                x = data[:64, a:b]
                f, p = psd(x, FS)
                hf = power(f, p, 30, 45) + power(f, p, 55, 90)
                group.append(dict(block=block["block"], task=task, start=a, stop=b,
                                  max_scalp_ptp_v=float(np.ptp(x, axis=1).max()),
                                  max_scalp_step_v=float(abs(np.diff(x)).max()),
                                  max_hf_v2=float(hf.max()), max_hf_channel=inputs["channels"][int(hf.argmax())],
                                  proposed_training=False))
            for i in np.unique(np.rint(np.linspace(0, len(group)-1, min(4,len(group)))).astype(int)):
                group[i]["proposed_training"] = True
                chosen.append(group[i])
            windows.extend(group)
    ranks = {}
    for label, rows in [
        ("pooled", chosen),
        *[(task, [w for w in chosen if w["task"] == task]) for task in inputs["order"]],
        *[(f"block_{b['block']}", [w for w in chosen if w["block"] == b["block"]])
          for b in inputs["blocks"]],
    ]:
        ranks[label] = singular_summary(np.concatenate([data[:64,w["start"]:w["stop"]] for w in rows], axis=1)) if rows else None
    # Report the extremes of the observed screen without setting a cutoff.
    extremes = {key: sorted(windows, key=lambda w: w[key], reverse=True)[:3]
                for key in ("max_scalp_ptp_v", "max_scalp_step_v", "max_hf_v2")}
    groups = [dict(block=block["block"], task=task,
                   eligible_windows=sum(w["block"]==block["block"] and w["task"]==task for w in windows),
                   proposed_windows=sum(w["block"]==block["block"] and w["task"]==task for w in chosen))
              for block in inputs["blocks"] for task in inputs["order"]]
    return windows, chosen, ranks, extremes, groups


def boundary_diagnostics(raw, inputs, arrays):
    """Compare split and joined 32-s local contexts at each real junction."""
    channels = [inputs["channels"].index(name) for name in ROI]
    half = 16*FS
    results = []
    for block in inputs["blocks"][1:]:
        center = block["output_start"]
        native = 2*center
        # half is in output samples; read 16 s in native samples on each side.
        x = raw.get_data(picks=list(range(66)), start=native-2*half, stop=native+2*half)
        require(x.shape == (66,4*half), "Insufficient context for boundary diagnostic")
        def decimate(values):
            return resample(values, up=1, down=2, method="polyphase", window=RESAMPLER,
                            pad="reflect", verbose="ERROR")
        shared = decimate(x)
        split = (decimate(x[:, :2*half]), decimate(x[:, 2*half:]))
        for branch, data in arrays.items():
            separate = np.concatenate([reference(filtered(v, branch))[channels] for v in split],axis=1)
            joined = reference(filtered(shared, branch))[channels]
            actual = data[channels, center-half:center+half]
            near = slice(half-6*FS, half+6*FS)
            record = dict(block_after=block["block"], native_boundary=native, branch=branch,
                          local_split_vs_full_split_6s_rms_v=float(np.sqrt(np.mean((separate[:,near]-actual[:,near])**2))),
                          differential_rms_v=[])
            for lo, hi in [(0,1),(1,3),(3,6)]:
                for side, such in [("before",slice(half-hi*FS,half-lo*FS)),
                                   ("after",slice(half+lo*FS,half+hi*FS))]:
                    record["differential_rms_v"].append(dict(side=side, seconds_from_edge=[lo,hi],
                        rms_v=float(np.sqrt(np.mean((separate[:,such]-joined[:,such])**2)))))
            results.append(record)
    return results


def regress(root, crosswalk):
    s1 = participant_inputs(root, "sub-s1", crosswalk["sub-s1"])
    history = read_rows(STAGE5 / "trial_coordinates.tsv")
    keys = ("participant_id", "task", "trial_number", "native_feedback_sample",
            "output_feedback_sample", "block", "residual_s")
    saved = {(r["task"], r["trial_number"]): r for r in history}
    for trial in s1["trials"]:
        old = saved[trial["task"], str(trial["trial_number"])]
        require(all(str(trial[key]) == old[key] for key in keys), "Archived sub-s1 coordinates differ")
    manifest = json.loads((STAGE5/"manifest.json").read_text(encoding="utf-8"))
    require(s1["blocks"] == manifest["blocks"]
            and np.array_equal(RESAMPLER, manifest["resample"]["fir_taps"]), "Archived Stage 5 settings differ")
    block = min(s1["blocks"], key=lambda b:b["duration_s"])
    start, stop = block["output_start"], block["output_stop"]
    candidates = dict(block, output_start=0, output_stop=stop-start)
    arrays = {key: np.empty((66,stop-start)) for key in ("ica","analysis")}
    with open_raw(s1) as raw:
        process_block(raw, candidates, arrays)
    errors = {}
    for branch, candidate in arrays.items():
        old = np.load(STAGE5/f"{branch}_input.npy", mmap_mode="r")
        errors[branch] = float(abs(candidate-old[:,start:stop]).max())
        np.testing.assert_allclose(candidate, old[:,start:stop], rtol=1e-12, atol=1e-15)
    s8 = participant_inputs(root, "sub-s8", crosswalk["sub-s8"])
    issues = [e for e in s8["events"] if e["coordinate_issue"]]
    require(len(issues)==1, "Expected a single sub-s8 pause exception")
    issue = issues[0]
    block8 = s8["blocks"][issue["block"]-1]
    require(issue["source_tsv_line"] == 1126 and issue["value"] == "S150"
            and issue["native_sample"] == 3533823 == block8["native_stop"]-1
            and block8["output_start"] + round((issue["native_sample"]-block8["native_start"])/2)
            == block8["output_stop"] and issue["output_sample"] is None
            and len(s8["trials"]) == 560, "Pause exception changed")
    return dict(sub_s1=dict(coordinate_matches=560, block_count=len(s1["blocks"]),
                             numerical_replay_block=block["block"], replay_seconds=block["duration_s"],
                             max_abs_error_v=errors),
                sub_s8=dict(event=issue, original_block=block8, mapped_feedback_count=560))


def main():
    require(not LOCAL.exists() and not PUBLIC.exists(), "Refusing to overwrite either pilot output directory.")
    root = PROJECT / json.loads((PROJECT/"config.local.json").read_text(encoding="utf-8"))["data_root"]
    crosswalk = {pid: [] for pid in ("sub-s1","sub-s2","sub-s8")}
    for row in csv.DictReader(sys.stdin, delimiter="\t"):
        if row["participant_id"] in crosswalk:
            crosswalk[row["participant_id"]].append(row)
    preflight()
    inputs = participant_inputs(root, "sub-s2", crosswalk["sub-s2"])
    require(inputs["order"] == ["PUN","REW"] and not any(e["coordinate_issue"] for e in inputs["events"])
            and all(t["epoch_in_block"] for t in inputs["trials"]), "Pilot metadata differs")
    shape = (66, inputs["size"]//DOWNSAMPLE)
    require(shutil.disk_usage(PROJECT).free > 2*np.prod(shape)*8 + 1024**3, "Insufficient space for pilot")
    preserved = {p:file_stat(p) for p in [*inputs["files"].values(), *(STAGE5/f for f in
                 ("manifest.json","trial_coordinates.tsv","analysis_input.npy","ica_input.npy"))]}
    regression = regress(root, crosswalk)
    print("Sub-s1 archive comparisons and sub-s8 pause regression passed.",flush=True)
    LOCAL.mkdir(parents=True)
    raw_stats = []
    arrays = {b:np.lib.format.open_memmap(LOCAL/f"{b}_input.npy", mode="w+", dtype=np.float64, shape=shape)
              for b in ("ica","analysis")}
    with open_raw(inputs) as raw:
        for block in inputs["blocks"]:
            print(f"Processing sub-s2 block {block['block']} ({block['duration_s']:g} s)",flush=True)
            lo, hi = process_block(raw, block, arrays)
            raw_stats.append(dict(block=block["block"], min_v=lo.tolist(), max_v=hi.tolist()))
        boundary = boundary_diagnostics(raw, inputs, arrays)
    for array in arrays.values():
        array.flush()
    del array
    arrays = {b:np.load(LOCAL/f"{b}_input.npy",mmap_mode="r",allow_pickle=False) for b in arrays}
    branches = {b:distribution(a, inputs["blocks"], inputs["channels"]) for b,a in arrays.items()}
    require(not np.array_equal(arrays["ica"][:,:4096], arrays["analysis"][:,:4096]), "Branches unexpectedly identical")
    windows, chosen, ranks, extremes, groups = training_screen(arrays["ica"], inputs)
    require(all(file_stat(p)==stats for p,stats in preserved.items()), "Source or archive stats changed")
    write_rows(LOCAL/"window_screen.tsv", windows)
    write_rows(LOCAL/"events.tsv", inputs["events"])
    PUBLIC.mkdir()
    write_rows(PUBLIC/"trial_coordinates.tsv", inputs["trials"])
    write_rows(PUBLIC/"training_candidates.tsv", chosen)
    summary = dict(status="pre_ica_pilot_technical_checks_passed", participant="sub-s2", channels=inputs["channels"],
        native_rate=inputs["native_rate"], output_rate=FS, native_samples=inputs["size"],
        task_order=inputs["order"], task_native_spans=inputs["spans"], blocks=inputs["blocks"],
        event_count=len(inputs["events"]), trial_counts={task:{str(f):sum(t["task"]==task and t["positive_feedback"]==f for t in inputs["trials"]) for f in (0,1)} for task in inputs["order"]},
        max_feedback_residual_s=max(abs(t["residual_s"]) for t in inputs["trials"]),
        edge_review_trials=[t for t in inputs["trials"] if t["edge_review"]],
        support_outside_block={k:sum(not t[k] for t in inputs["trials"]) for k in
            ("epoch_in_block","baseline_support_in_block","roi_support_in_block","display_support_in_block")},
        wavelet_geometry=dict(half_support_samples=682, earliest_baseline_before_epoch_samples=67),
        branches=branches, raw_by_block=raw_stats, boundary=boundary,
        training=dict(ranks=ranks, window_count=len(windows), proposed_count=len(chosen), groups=groups,
                      guard_samples=GUARD, window_samples=WINDOW, review_extremes=extremes,
                      decision_status="geometry_only_proposals_requires_review"),
        regression=regression, ica_fitted=False, exclusions=[],
        provenance=dict(seed=None, source_relative={k:p.relative_to(root).as_posix() for k,p in inputs["files"].items()},
            source_stats={k:file_stat(p) for k,p in inputs["files"].items()},
            source_sha256={k:digest(p) for k,p in inputs["files"].items() if k!="fdt"},
            archive_manifest_sha256=digest(STAGE5/"manifest.json"),
            crosswalk_sha256=hashlib.sha256(json.dumps(crosswalk,sort_keys=True).encode()).hexdigest(),
            code_sha256={f:digest(PROJECT/"scripts"/f) for f in (Path(__file__).name,"prepare_eeg_branches.py",
                         "inventory_cohort.py","validate_tfr_settings.py")},
            uv_lock_sha256=digest(PROJECT/"uv.lock"), versions=dict(python=sys.version.split()[0],
                numpy=np.__version__, mne=mne.__version__, scipy=scipy.__version__),
            local_directory=LOCAL.relative_to(PROJECT).as_posix(),
            order=["block-local polyphase","branch filter","50 Hz FIR notch","scalp average reference"],
            filters=SPECS, filter_phase="zero", filter_pad="reflect_limited",
            resample=dict(up=1,down=2,pad="reflect",fir_taps=RESAMPLER.tolist()),
            calibration="Stage 5 MNE reader scaling, physical calibration and acquisition reference unresolved"))
    with (PUBLIC/"summary.json").open("x",encoding="utf-8") as f:
        json.dump(summary,f,indent=2,allow_nan=False)
        f.write("\n")
    print("Sub-s2 pre-ICA processing and readback checks completed.",flush=True)


if __name__ == "__main__":
    main()
