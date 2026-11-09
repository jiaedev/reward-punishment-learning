"""Audit sub-s1 timing without correcting source times or excluding trials.

Time-unit conversions are explicit hypotheses, not established acquisition
metadata. No EEG signal samples are read. --write creates new diagnostic TSVs.
"""

import argparse
import json
from pathlib import Path
import sys

import mne
import numpy as np
import pandas as pd
from scipy.io import loadmat

from build_trial_table import MAT_SOURCE, SUFFIXES, build_tables
from check_participant_mapping import TASKS, cell_vectors, event_codes


TIME_SOURCE = "code/Data/RevEx1_tInterval_Select_Feedback.mat"
TIME_SUFFIXES = ("response", "feedbacktime", "responseFB_interval", "rt")
ASSUMED_TICK_SECONDS = 0.0001
ASSUMED_INTERVAL_SECONDS = 0.001


def match_time_cell(time_mat: dict, trials: pd.DataFrame) -> tuple:
    """Match timing-file cells independently using both RT and interval vectors."""
    cells = {f"{task}_{suffix}": cell_vectors(time_mat, f"{task}_{suffix}")
             for task in TASKS for suffix in TIME_SUFFIXES}
    if len({len(v) for v in cells.values()}) != 1:
        raise ValueError("Timing MAT variables have inconsistent participant counts.")
    matches = []
    for task in TASKS:
        rows = trials.loc[trials.task == task]
        candidates = [i for i in range(len(cells[f"{task}_rt"]))
                      if all(np.array_equal(cells[f"{task}_{suffix}"][i], rows[f"mat_{suffix}"].to_numpy())
                             for suffix in ("rt", "responseFB_interval"))]
        if len(candidates) != 1:
            raise ValueError(f"{task}: timing-file correspondence is not unique: {candidates} (zero-based).")
        matches.append(candidates[0])
    if len(set(matches)) != 1:
        raise ValueError("REW and PUN identify different timing-file cells.")
    index = matches[0]
    selected = {}
    for task in TASKS:
        rows = trials.loc[trials.task == task]
        selected[task] = {suffix: cells[f"{task}_{suffix}"][index].astype(float)
                          for suffix in TIME_SUFFIXES}
        if any(len(v) != len(rows) for v in selected[task].values()):
            raise ValueError(f"{task}: timestamp/interval lengths differ from trial count.")
        for suffix in ("response", "feedbacktime"):
            if np.any(np.diff(selected[task][suffix]) <= 0):
                raise ValueError(f"{task}: non-increasing {suffix} timestamps.")
        delta = selected[task]["feedbacktime"] - selected[task]["response"]
        if not np.allclose(delta / 10, selected[task]["responseFB_interval"], rtol=0, atol=1e-9):
            raise ValueError(f"{task}: raw timestamp difference / 10 does not reproduce stored interval.")
    return index, selected


def check_eeg_events(events: pd.DataFrame, eeg: dict, annotations) -> dict:
    """Check exact marker correspondence and numerical sample/time conventions."""
    rate = float(eeg["srate"])
    points = int(eeg["pnts"])
    if not np.isfinite(rate) or rate <= 0 or points <= 0:
        raise ValueError("Invalid EEG recording dimensions.")
    native = list(eeg["event"])
    if len(native) != len(events) or len(annotations) != len(events):
        raise ValueError("TSV, SET and MNE event counts differ.")
    labels = events.value.to_numpy()
    if not np.array_equal([v["type"] for v in native], labels) or not np.array_equal(annotations.description, labels):
        raise ValueError("TSV, SET and MNE event labels/order differ.")
    latency = np.array([v["latency"] for v in native], dtype=float)
    sample = events["sample"].to_numpy(dtype=float)
    onset = events.onset.to_numpy(dtype=float)
    if np.any(sample < 0) or np.any(sample >= points) or not np.array_equal(latency - 1, sample):
        raise ValueError("SET latency - 1 does not match valid TSV sample positions.")
    if not np.allclose(onset, sample / rate, rtol=0, atol=1e-12):
        raise ValueError("TSV onset does not match sample / EEG sampling frequency.")
    if not np.allclose(annotations.onset, onset, rtol=0, atol=1e-12):
        raise ValueError("MNE annotation onsets differ from TSV.")
    durations = np.array([v["duration"] for v in native], dtype=float)
    if not np.allclose(annotations.duration, durations / rate, rtol=0, atol=1e-12):
        raise ValueError("MNE duration conversion differs from SET duration / sampling frequency.")
    return {"sampling_frequency_hz": rate, "event_count": len(events),
            "tsv_duration_values": np.unique(events.duration).tolist(),
            "set_duration_values_raw": np.unique(durations).tolist(),
            "mne_duration_values_s": np.unique(annotations.duration).tolist(),
            "duration_disagreement_count": int(np.sum(~np.isclose(events.duration, annotations.duration, rtol=0, atol=1e-12)))}


def timing_tables(trials: pd.DataFrame, non_trials: pd.DataFrame, events: pd.DataFrame,
                  time_mat: dict, eeg: dict) -> tuple:
    """Report all interval residuals and boundary-defined clock segments; no cutoff."""
    cell, data = match_time_cell(time_mat, trials)
    rate = float(eeg["srate"])
    codes = event_codes(events)
    extra_lines = set(non_trials.loc[non_trials.event_role == "unmatched_expectation", "tsv_line"])
    output = []
    segment_number = 0
    for task in trials.task.drop_duplicates():
        rows = trials.loc[trials.task == task]
        task_start = int(np.flatnonzero(codes == TASKS[task][0])[0])
        pause_ends = non_trials.loc[(non_trials.task == task) & (non_trials.event_role == "pause_end"), "tsv_line"].to_numpy(dtype=int) - 2
        boundaries = [task_start, *pause_ends]
        task_segment_base = segment_number
        segment_number += len(boundaries)
        for position, row in enumerate(rows.itertuples(index=False)):
            selection_row = int(row.selection_tsv_line) - 2
            local_segment = int(np.searchsorted(pause_ends, selection_row))
            boundary = boundaries[local_segment]
            stored = data[task]["responseFB_interval"][position]
            response = data[task]["response"][position]
            feedback = data[task]["feedbacktime"][position]
            eeg_interval = (row.feedback_onset_s - row.selection_onset_s) * 1000
            previous_line = int(row.selection_tsv_line) - 1
            extra_line = previous_line if previous_line in extra_lines else np.nan
            extra_interval = ((row.feedback_onset_s - events.iloc[previous_line - 2].onset) * 1000
                              if previous_line in extra_lines else np.nan)
            output.append({
                "participant_id": row.participant_id, "task": task, "trial_number": row.trial_number,
                "segment_id": task_segment_base + local_segment + 1,
                "segment_boundary_tsv_line": boundary + 2,
                "selection_tsv_line": row.selection_tsv_line, "feedback_tsv_line": row.feedback_tsv_line,
                "timing_source": TIME_SOURCE, "timing_mat_cell_number_1based": cell + 1,
                "timing_mat_trial_number_1based": position + 1,
                "response_time_raw": response, "feedback_time_raw": feedback,
                "stored_interval_raw": stored,
                "eeg_selection_feedback_ms": eeg_interval,
                "residual_ms_if_stored_ms": eeg_interval - stored * ASSUMED_INTERVAL_SECONDS * 1000,
                "preselection_extra_tsv_line": extra_line,
                "extra_to_feedback_ms": extra_interval,
                "extra_residual_ms_if_stored_ms": extra_interval - stored * ASSUMED_INTERVAL_SECONDS * 1000,
                "response_offset_s_if_0p1ms_ticks": row.selection_onset_s - response * ASSUMED_TICK_SECONDS,
                "feedback_offset_s_if_0p1ms_ticks": row.feedback_onset_s - feedback * ASSUMED_TICK_SECONDS,
            })
    audit = pd.DataFrame(output)
    audit["feedback_offset_step_within_task_s"] = audit.groupby("task", sort=False)["feedback_offset_s_if_0p1ms_ticks"].diff()
    starts = np.array([v["latency"] - 1 for v in eeg["urevent"] if v["type"] == "Start Epoch"], dtype=float)
    segments = []
    previous = None
    for segment_id, group in audit.groupby("segment_id", sort=False):
        first, last = group.iloc[0], group.iloc[-1]
        first_selection = events.iloc[int(first.selection_tsv_line) - 2]
        last_feedback = events.iloc[int(last.feedback_tsv_line) - 2]
        lower = -1 if previous is None else float(previous["last_feedback_sample"])
        between = starts[(starts > lower) & (starts < first_selection["sample"])]
        offsets = group.feedback_offset_s_if_0p1ms_ticks
        segments.append({
            "participant_id": first.participant_id, "task": first.task, "segment_id": segment_id,
            "boundary_tsv_line": int(first.segment_boundary_tsv_line),
            "boundary_marker_raw": events.iloc[int(first.segment_boundary_tsv_line) - 2].value,
            "first_trial_number": int(first.trial_number), "last_trial_number": int(last.trial_number),
            "trial_count": len(group), "first_selection_sample": int(first_selection["sample"]),
            "last_feedback_sample": int(last_feedback["sample"]),
            "feedback_offset_first_s": float(offsets.iloc[0]), "feedback_offset_last_s": float(offsets.iloc[-1]),
            "feedback_offset_min_s": float(offsets.min()), "feedback_offset_max_s": float(offsets.max()),
            "offset_step_from_previous_segment_s": (np.nan if previous is None else float(offsets.iloc[0]) - previous["feedback_offset_last_s"]),
            "urevent_start_epoch_samples_before_segment": ";".join(str(int(v)) for v in between),
        })
        previous = segments[-1]
    return audit, pd.DataFrame(segments), cell


def feedback_window_geometry(trials: pd.DataFrame, non_trials: pd.DataFrame,
                             eeg: dict) -> pd.DataFrame:
    """Inspect P1 section 2.8's [-1.5, +3] s window on native sample coordinates.

    Inclusive endpoints are a diagnostic convention, not an epoch implementation
    or rejection rule. Marker overlap does not prove a physical discontinuity.
    """
    rate = float(eeg["srate"])
    points = float(eeg["pnts"])
    if not np.isfinite(rate) or rate <= 0 or not np.isfinite(points) or points <= 0 or not points.is_integer():
        raise ValueError("Invalid sampling frequency or recording length.")
    offsets = np.array([-1.5, 3.0]) * rate
    if not np.equal(offsets, np.floor(offsets)).all():
        raise ValueError("Window endpoints do not fall on native samples; no rounding policy selected.")
    if trials.empty or trials.duplicated(["participant_id", "task", "trial_number"]).any():
        raise ValueError("Expected nonempty, unique trial keys.")
    markers = []
    for number, event in enumerate(eeg["urevent"], 1):
        if event["type"] not in ("Start Epoch", "boundary"):
            continue
        sample = float(event["latency"]) - 1
        if not np.isfinite(sample) or not 0 <= sample < points:
            raise ValueError("Original boundary candidate is outside the recording.")
        markers.append((number, str(event["type"]), sample))
    records = []
    for task, group in trials.groupby("task", sort=False):
        controls = non_trials.loc[non_trials.task == task]
        starts = controls.loc[controls.event_role == "task_start"]
        ends = controls.loc[controls.event_role == "task_end"]
        if len(starts) != 1 or len(ends) != 1:
            raise ValueError(f"{task}: expected one task-start/end pair.")
        begin = float(starts.iloc[0]["sample"])
        end = float(ends.iloc[0]["sample"])
        control_samples = controls["sample"].to_numpy(dtype=float)
        if (not np.isfinite(control_samples).all()
                or np.any(control_samples != np.floor(control_samples))
                or np.any(np.diff(control_samples) <= 0)
                or not 0 <= begin < end < points
                or np.any(control_samples < begin) or np.any(control_samples > end)):
            raise ValueError(f"{task}: invalid or unordered control coordinates.")
        pauses = []
        pending = None
        for row in controls.itertuples(index=False):
            if row.event_role == "pause_start":
                if pending is not None:
                    raise ValueError(f"{task}: nested pause.")
                pending = row
            elif row.event_role == "pause_end":
                if pending is None:
                    raise ValueError(f"{task}: pause end without start.")
                pauses.append((pending.sample, row.sample, pending.tsv_line, row.tsv_line))
                pending = None
        if pending is not None:
            raise ValueError(f"{task}: unterminated pause.")
        for row in group.itertuples(index=False):
            center = float(row.feedback_sample)
            if not np.isfinite(center) or not center.is_integer() or not begin <= center <= end:
                raise ValueError(f"{task}: invalid feedback sample.")
            left, right = (int(center + offset) for offset in offsets)
            pause_hits = [(a, b) for start, stop, a, b in pauses
                          if left <= stop and right >= start]
            marker_hits = [(number, kind) for number, kind, sample in markers
                           if left <= sample <= right]
            outside_recording = left < 0 or right >= points
            outside_task = left < begin or right > end
            records.append({
                "participant_id": row.participant_id, "task": task,
                "trial_number": row.trial_number, "feedback_tsv_line": row.feedback_tsv_line,
                "feedback_sample": int(center),
                "window_first_sample": left, "window_last_sample": right,
                "outside_recording": outside_recording, "outside_task_markers": outside_task,
                "pause_tsv_line_pairs": ";".join(f"{a}:{b}" for a, b in pause_hits),
                "original_boundary_urevents": ";".join(f"{n}:{kind}" for n, kind in marker_hits),
                "geometry_flag": outside_recording or outside_task or bool(pause_hits) or bool(marker_hits),
            })
    return pd.DataFrame(records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", required=True, choices=["sub-s1"])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Create timing TSVs exclusively; never overwrite.")
    mode.add_argument("--check-feedback-windows", action="store_true",
                      help="Inspect paper-window sample bounds and marker overlaps; never create epochs or files.")
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parent.parent
    try:
        config = json.loads((project_root / "config.local.json").read_text(encoding="utf-8"))
        if not isinstance(config, dict) or not isinstance(config.get("data_root"), str) or not config["data_root"].strip():
            raise ValueError("config.local.json must contain a non-empty string data_root.")
        root = Path(config["data_root"])
        if not root.is_absolute():
            root = project_root / root
        destination = (project_root / "data" / "derivatives" / args.participant).resolve()
        if not destination.is_relative_to(project_root.resolve()) or destination.is_relative_to(root.resolve()):
            raise ValueError("Derivatives must stay inside the project and outside the source dataset.")
        participants = pd.read_csv(root / "participants.tsv", sep="\t")
        selected = participants.loc[participants.participant_id == args.participant]
        if len(selected) != 1:
            raise ValueError("Expected exactly one participant metadata row.")
        eeg_path = root / args.participant / "eeg" / f"{args.participant}_task-task_eeg.set"
        events = pd.read_csv(eeg_path.with_name(f"{args.participant}_task-task_events.tsv"), sep="\t")
        behavior = loadmat(root / MAT_SOURCE, variable_names=[f"{t}_{s}" for t in TASKS for s in SUFFIXES])
        trials, non_trials, _ = build_tables(events, behavior, selected.iloc[0])
        for name, rebuilt in (("trials.tsv", trials), ("non_trial_events.tsv", non_trials)):
            saved = pd.read_csv(destination / name, sep="\t")
            try:
                pd.testing.assert_frame_equal(saved, rebuilt, check_dtype=False, check_exact=True)
            except AssertionError as error:
                raise ValueError(f"Saved {name} differs from current inputs; no timing outputs written.") from error
        time_mat = loadmat(root / TIME_SOURCE, variable_names=[f"{t}_{s}" for t in TASKS for s in TIME_SUFFIXES])
        eeg = loadmat(eeg_path, variable_names=["srate", "pnts", "event", "urevent"], simplify_cells=True)
        annotations = mne.read_annotations(eeg_path)  # Reads SET metadata, not FDT signal samples.
        summary = check_eeg_events(events, eeg, annotations)
        audit, segments, cell = timing_tables(trials, non_trials, events, time_mat, eeg)
        windows = feedback_window_geometry(trials, non_trials, eeg) if args.check_feedback_windows else None
        paths = [destination / "timing_trials.tsv", destination / "timing_segments.tsv"]
        if args.write:
            if any(path.exists() or path.is_symlink() for path in paths):
                raise FileExistsError("Timing output exists; refusing to overwrite. Omit --write to rerun the audit.")
            for path, table in zip(paths, (audit, segments), strict=True):
                with path.open("x", encoding="utf-8", newline="") as stream:
                    table.to_csv(stream, sep="\t", index=False, na_rep="n/a", lineterminator="\n")
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"SET/TSV/MNE: {summary['event_count']} labels and onsets agree; latency - 1 = sample; sfreq={summary['sampling_frequency_hz']:g} Hz.")
    print(f"Timing MAT: uniquely matched cell {cell + 1}; RT and interval vectors agree in both tasks; (feedbacktime - response) / 10 reproduces stored intervals.")
    print("CONDITIONAL UNITS: stored intervals treated as ms and raw timestamps as 0.1 ms ticks for comparison only; acquisition units remain unconfirmed.")
    for task, group in audit.groupby("task", sort=False):
        extra = group.preselection_extra_tsv_line.notna()
        normal_max = group.loc[~extra, "residual_ms_if_stored_ms"].abs().max()
        print(f"{task}: {len(group)} trials; {int(extra.sum())} with immediately preceding unmatched ratings; other trials max absolute interval residual={normal_max:.9f} ms.")
        print(group.loc[extra, ["trial_number", "residual_ms_if_stored_ms", "extra_residual_ms_if_stored_ms"]].to_string(index=False))
    print("Clock segments defined only by task starts and pause ends (no fitted correction):")
    print(segments[["task", "segment_id", "first_trial_number", "last_trial_number", "offset_step_from_previous_segment_s"]].to_string(index=False))
    print(f"UNRESOLVED durations: TSV {summary['tsv_duration_values']}, SET raw {summary['set_duration_values_raw']}, MNE seconds {summary['mne_duration_values_s']}; {summary['duration_disagreement_count']} disagreements.")
    if windows is not None:
        print("PAPER WINDOW GEOMETRY ONLY: [-1.5, +3] s; inclusive native-sample endpoints.")
        print(f"Checked {len(windows)} windows; outside recording={int(windows.outside_recording.sum())}; "
              f"outside task markers={int(windows.outside_task_markers.sum())}; "
              f"pause overlaps={int(windows.pause_tsv_line_pairs.ne('').sum())}; "
              f"original boundary-marker overlaps={int(windows.original_boundary_urevents.ne('').sum())}.")
        if windows.geometry_flag.any():
            print(windows.loc[windows.geometry_flag].to_string(index=False))
        else:
            print("No coordinate-bound or inspected marker-overlap flags.")
        print("Flags are coordinate observations, not rejection decisions. Unflagged windows are not quality/continuity validated.")
        print("No epochs, signal reads, time corrections, trial exclusions or files created by this option.")
    if args.write:
        for path in paths:
            print(f"Created: {path}")
    else:
        print("Audit only: no files written.")
    print("COMPLETED WITH UNRESOLVED DISCREPANCIES: no timing correction, trial exclusion, model fitting or EEG signal processing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
