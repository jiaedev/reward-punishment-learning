"""Inventory ds004295 v1.0.0 metadata and compare complete task histories, read-only.

Default stdout is the participant inventory. --feedback-links emits supported
digital feedback references only. Neither mode reads FDT signals or fits models.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import re
import sys

import numpy as np
from scipy.io import loadmat


ROOT = Path(__file__).resolve().parents[1]
TASKS = {"REW": (100, 50), "PUN": (200, 70)}
EVENT_FIELDS = ["nbchan", "srate", "pnts", "trials", "datfile", "event", "urevent", "chanlocs"]


def tsv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def vectors(mat, name):
    cells = mat[name]
    if cells.ndim != 2 or cells.shape[0] != 1 or cells.dtype != object:
        raise ValueError(f"Unexpected cell layout for {name}")
    return [v.ravel() for v in cells[0]]


def matches(values, candidates):
    return [i for i, vector in enumerate(candidates, 1) if np.array_equal(values, vector)]


def task_rows(codes, task):
    start, base = TASKS[task]
    starts = np.flatnonzero(codes == start)
    ends = np.flatnonzero(codes == start + 1)
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise ValueError(f"Ambiguous {task} span")
    left, right = int(starts[0]), int(ends[0])
    all_fb = np.flatnonzero(np.isin(codes, [base + 10, base + 11]))
    fb = all_fb[(all_fb > left) & (all_fb < right)].tolist()
    selection = np.flatnonzero(np.isin(codes, [base + 1, base + 2]))
    rating = np.flatnonzero((codes >= base + 3) & (codes <= base + 6))
    comparable = {}
    previous = left
    before = 0
    for trial, row in enumerate(fb, 1):
        choices = selection[(selection > previous) & (selection < row)]
        ratings = rating[(rating > previous) & (rating < row)]
        if len(choices) == 1:
            before += int(sum(ratings < choices[0]))
            after = ratings[ratings > choices[0]]
            if len(after) == 1:
                comparable[trial] = int(codes[after[0]] - base)
        previous = row
    report = dict(span_lines=[left + 2, right + 2], feedback_in=len(fb),
                  outside_feedback_lines=(all_fb[(all_fb <= left) | (all_fb >= right)] + 2).tolist(),
                  selections=int(sum((selection > left) & (selection < right))),
                  ratings=int(sum((rating > left) & (rating < right))),
                  preselection_ratings_in_single_choice_intervals=before,
                  ambiguous_intervals=[i for i in range(1, len(fb) + 1) if i not in comparable])
    return fb, comparable, report


def inspect(root, meta, mats, reference_channels):
    pid = meta["participant_id"]
    folder = root / pid / "eeg"
    prefix = pid + "_task-task_"
    files = {suffix: folder / (prefix + suffix) for suffix in
             ("channels.tsv", "events.tsv", "eeg.json", "eeg.set", "eeg.fdt")}
    missing = [p.name for p in files.values() if not p.is_file()]
    if missing:
        raise ValueError(f"{pid}: missing {missing}")
    rows = tsv(files["events.tsv"])
    channels = tsv(files["channels.tsv"])
    names = [r["name"] for r in channels]
    side = json.loads(files["eeg.json"].read_text())
    eeg = loadmat(files["eeg.set"], variable_names=EVENT_FIELDS, simplify_cells=True)
    events, original = eeg["event"], eeg["urevent"]
    sf, n = int(eeg["srate"]), int(eeg["pnts"])
    samples = np.array([int(r["sample"]) for r in rows])
    onsets = np.array([float(r["onset"]) for r in rows])
    codes = np.array([int(re.fullmatch(r"S[ _]*(\d+)", r["value"])[1]) for r in rows])
    pointers = [int(e["urevent"]) for e in events]
    checks = {
        "channel_order": names == [c["labels"] for c in eeg["chanlocs"]] == reference_channels,
        "channels": len(names) == len(set(names)) == eeg["nbchan"] == side["EEGChannelCount"],
        "sample_rate": sf == side["SamplingFrequency"],
        "external_fdt": eeg["trials"] == 1 and eeg["datfile"] == files["eeg.fdt"].name
                        and files["eeg.fdt"].stat().st_size == 4 * len(names) * n,
        "sample_geometry": bool(np.all(np.diff(samples) > 0) and samples[0] >= 0
                                and samples[-1] < n and np.array_equal(samples / sf, onsets)),
        "current_events": len(rows) == len(events) and all(
            e["type"] == r["value"] and e["latency"] == sm + 1 for e, r, sm in zip(events, rows, samples)),
        "urevent_links": len(set(pointers)) == len(events) and all(
            ptr == e["urevent"] and 1 <= ptr <= len(original) and original[ptr-1]["latency"] == e["latency"]
            for ptr, e in zip(pointers, events)),
    }
    notes = {t: task_rows(codes, t) for t in TASKS}
    ordered = sorted(TASKS, key=lambda t: notes[t][2]["span_lines"][0])
    checks["task_order"] = (notes[ordered[0]][2]["span_lines"][1] < notes[ordered[1]][2]["span_lines"][0]
                            and int(meta["task_sequence"]) == (1 if ordered[0] == "REW" else 2))
    starts = [int(e["latency"]) - 1 for e in original if e["type"] == "Start Epoch"]
    bounds = [float(e["latency"]) for e in original if e["type"] == "boundary"]
    checks["block_coordinates"] = bool(starts and starts[0] == 0 and starts[-1] < n
                                           and np.all(np.diff(starts) > 0))
    report = dict(id=pid, metadata_excluded=meta["Excluded"], first=ordered[0], hz=sf,
                  event_rows=len(events), files_present=sorted(files), checks=checks, start_epoch_count=len(starts),
                  boundary_latencies_1based=bounds, pause_markers=[int(sum(codes == v)) for v in (150, 151)],
                  tasks={})
    cells = []
    links = []
    for task, (positions, comparable, group) in notes.items():
        raw = codes[positions] - TASKS[task][1] - 10
        behavior, aux, marker, timing, saved_pr, saved_fit = mats
        candidates = matches(raw, vectors(behavior, task + "_feedback"))
        group["behavior_cells"] = candidates
        group["aux_feedback_cells"] = matches(raw, vectors(aux, task + "_feedback"))
        group["marker_cells"] = matches(raw, vectors(marker, task + "_MarkerFeedback"))
        report["tasks"][task] = group
        if len(candidates) != 1 or len(raw) != 280 or group["outside_feedback_lines"]:
            continue
        cell = candidates[0]
        get = lambda name: vectors(behavior, task + "_" + name)[cell-1]
        action, rt, rating, interval = [get(k) for k in ("action", "rt", "expect", "responseFB_interval")]
        rt_error = float(abs(rt.mean() - float(meta[task + "_RTs"])))
        group.update(rt_mean_abs_error=rt_error, action_cells=matches(action, vectors(aux, task + "_action")),
                     timing_rt_cells=matches(rt, vectors(timing, task + "_rt")),
                     timing_interval_cells=matches(interval, vectors(timing, task + "_responseFB_interval")))
        if not (all(len(v) == 280 and np.isfinite(v).all() for v in (action, rt, rating, interval))
                and np.isin(action, [1, 2]).all() and np.isin(rating, [3, 4, 5, 6]).all()
                and np.all(rt > 0) and np.isfinite(rt_error) and rt_error <= 1e-9):
            continue
        other = "PUN" if task == "REW" else "REW"
        alternative = vectors(behavior, other + "_expect")[cell-1]
        saved_q = vectors(saved_pr, "Q_" + task + "_gen")
        saved_pe = vectors(saved_pr, "PR_" + task + "_gen")
        group["saved_m5_output_cells"] = [
            j for j, (q, pe) in enumerate(zip(saved_q, saved_pe, strict=True), 1)
            if q.shape == pe.shape == raw.shape and np.allclose(q + pe, raw, rtol=0, atol=1e-12)
        ]
        fit_params = {"alpha": "alpha", "beta_SM": "beta", "decay": "decay"}
        fit_agreement = [
            np.isclose(saved_fit[task + "_" + field].ravel(), float(meta[f"M5_{task}_{label}"]),
                       rtol=0, atol=5e-11)
            for field, label in fit_params.items()
        ]
        group["saved_m5_parameter_rows"] = (np.flatnonzero(np.logical_and.reduce(fit_agreement)) + 1).tolist()
        group["own_rating_mismatches"] = sum(v != int(rating[i-1]) for i, v in comparable.items())
        group["other_rating_mismatches"] = sum(v != int(alternative[i-1]) for i, v in comparable.items())
        group["native_window_crossings"] = [i for i, row in enumerate(positions, 1)
            if samples[row] - 1.5*sf < 0 or samples[row] + 3*sf >= n
            or any(samples[row] - 1.5*sf < b <= samples[row] + 3*sf for b in starts[1:])]
        cells.append(cell)
        for i, row in enumerate(positions, 1):
            links.append((pid, task, i, cell, row+2, int(samples[row]), pointers[row], int(raw[i-1])))
    if len(cells) == 2 and cells[0] == cells[1] and all(checks.values()):
        report["feedback_cell"] = cells[0]
    else:
        report["feedback_cell"] = None
        links = []
    return report, links


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feedback-links", action="store_true")
    args = parser.parse_args()
    root = ROOT / json.loads((ROOT / "config.local.json").read_text(encoding="utf-8"))["data_root"]
    people = tsv(root / "participants.tsv")
    ids = [p["participant_id"] for p in people]
    if len(ids) != len(set(ids)) or set(ids) != {d.name for d in root.glob("sub-*") if d.is_dir()}:
        raise ValueError("Participant metadata and directories differ or contain duplicate IDs.")
    mats = [loadmat(root / "code/Data" / ("RevEx1_" + name + ".mat")) for name in
            ("behavioralData", "ActionFeedbackData", "FeedbackMarkerbased", "tInterval_Select_Feedback")]
    mats.extend(loadmat(root / "code/Saves" / name) for name in
                ("RevEx1_PR_M5.mat", "RevEx1_fmcon_M5_decayAll.mat"))
    reference = [r["name"] for r in tsv(root / "sub-s1/eeg/sub-s1_task-task_channels.tsv")]
    records, all_links = [], []
    for meta in sorted(people, key=lambda p: int(p["participant_id"][5:])):
        report, links = inspect(root, meta, mats, reference)
        records.append(report)
        all_links.extend(links)
    counts = Counter(r["feedback_cell"] for r in records if r["feedback_cell"] is not None)
    for r in records:
        if counts[r["feedback_cell"]] > 1:
            r["cohort_collision_cell"] = r["feedback_cell"]
            r["feedback_cell"] = None
    if args.feedback_links:
        writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
        writer.writerow(("participant_id", "task", "trial_1based", "behavior_cell_1based",
                         "events_tsv_line", "native_sample_0based", "urevent_1based", "positive_feedback"))
        writer.writerows(row for row in all_links if counts[row[3]] == 1)
    else:
        print(json.dumps(records, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
