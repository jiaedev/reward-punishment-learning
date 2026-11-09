"""Build provisional sub-s1 trial tables with source references and raw values.

Inputs remain read-only. By default, validate in memory; --write creates two
local derivative TSVs exclusively and never overwrites existing files.
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.io import loadmat

from check_participant_mapping import (
    TASKS, cell_vectors, event_codes, feedback_sequences,
    match_participant, reconstruct_trials,
)


MAT_SOURCE = "code/Data/RevEx1_behavioralData.mat"
SUFFIXES = ("action", "expect", "feedback", "rt", "responseFB_interval")
CONTROL_ROLES = {100: "task_start", 101: "task_end", 200: "task_start",
                 201: "task_end", 150: "pause_start", 151: "pause_end"}


def source_event(events: pd.DataFrame, row: int) -> dict:
    """Retain numeric source values and exact marker text; TSV lines include header."""
    event = events.iloc[row]
    return {"tsv_line": row + 2, "marker_raw": event["value"],
            "onset_s": event["onset"], "sample": event["sample"],
            "duration_raw": event["duration"]}


def build_tables(events: pd.DataFrame, mat: dict, participant: pd.Series) -> tuple:
    """Join within-task ordinal positions only after sequence/length checks.

    A matching feedback and expectation sequence supports an ordered join;
    it does not independently establish action identity or physical timing.
    """
    participant_id = participant["participant_id"]
    if participant_id != "sub-s1":
        raise ValueError("Only the inspected participant sub-s1 is supported.")
    if "duration" not in events:
        raise ValueError("Events TSV lacks 'duration'; source field cannot be preserved.")
    report = match_participant(mat, feedback_sequences(events), participant)
    structure = reconstruct_trials(events)
    codes = event_codes(events)
    cell_index = report["index"]
    event_source = f"{participant_id}/eeg/{participant_id}_task-task_events.tsv"
    trials = []
    other_events = []
    extras = {row for _, row in structure["unmatched_expectations"]}
    controls = set(structure["control_rows"])

    for task_order, (task, triples) in enumerate(structure["trials"].items(), 1):
        arrays = {}
        for suffix in SUFFIXES:
            name = f"{task}_{suffix}"
            cells = cell_vectors(mat, name)
            if len(cells) != report["cell_count"]:
                raise ValueError(f"{name}: participant cell count differs from matched feedback.")
            values = cells[cell_index]
            if len(values) != len(triples):
                raise ValueError(f"{name}: trial length differs from event triples.")
            arrays[suffix] = values
        if not np.isin(arrays["action"], [1, 2]).all():
            raise ValueError(f"{task}: action codes outside inspected 1/2 range; no recoding applied.")
        if not np.isin(arrays["expect"], [3, 4, 5, 6]).all():
            raise ValueError(f"{task}: expectation codes outside inspected 3-6 range.")
        base = TASKS[task][2] - 10
        observed_expect = np.array([codes[expectation] - base for _, expectation, _ in triples])
        observed_feedback = np.array([int(codes[feedback] == TASKS[task][3])
                                      for _, _, feedback in triples])
        if not np.array_equal(observed_expect, arrays["expect"]):
            positions = np.flatnonzero(observed_expect != arrays["expect"]) + 1
            raise ValueError(f"{task}: MAT/event expectation mismatch at trial numbers {positions.tolist()}; no join exported.")
        if not np.array_equal(observed_feedback, arrays["feedback"]):
            raise ValueError(f"{task}: MAT/event feedback mismatch; no join exported.")

        for index, (selection, expectation, feedback) in enumerate(triples):
            positive = bool(observed_feedback[index])
            row = {
                "participant_id": participant_id, "task": task, "task_order": task_order,
                "trial_number": index + 1,
                "mat_cell_number_1based": cell_index + 1,
                "mat_cell_index_0based": cell_index,
                "mat_trial_number_1based": index + 1, "mat_trial_index_0based": index,
                "behavioral_source": MAT_SOURCE, "event_source": event_source,
                "linkage_status": "sequence_matched_timing_unverified",
                "selection_side": "left" if codes[selection] == base + 1 else "right",
                "expectation_level": int(observed_expect[index] - 3),
                "feedback_event_binary": int(positive),
                "feedback_valence": "positive" if positive else "negative",
                "feedback_consequence": (("gain_10_cents" if positive else "gain_0_cents")
                                         if task == "REW" else
                                         ("noise_avoided" if positive else "noise_delivered")),
            }
            for suffix in SUFFIXES:
                row[f"mat_{suffix}"] = arrays[suffix][index]
            for role, position in (("selection", selection), ("expectation", expectation),
                                   ("feedback", feedback)):
                row.update({f"{role}_{key}": value for key, value in source_event(events, position).items()})
            trials.append(row)

        start = int(np.flatnonzero(codes == TASKS[task][0])[0])
        end = int(np.flatnonzero(codes == TASKS[task][1])[0])
        for position in range(start, end + 1):
            if position not in extras and position not in controls:
                continue
            other_events.append({
                "participant_id": participant_id, "task": task, "task_order": task_order,
                "event_source": event_source,
                "event_role": "unmatched_expectation" if position in extras else CONTROL_ROLES[codes[position]],
                **source_event(events, position),
            })

    trial_table = pd.DataFrame(trials)
    non_trial_table = pd.DataFrame(other_events)
    if trial_table.duplicated(["participant_id", "task", "trial_number"]).any():
        raise ValueError("Duplicate trial keys.")
    lines = [int(value) for role in ("selection", "expectation", "feedback")
             for value in trial_table[f"{role}_tsv_line"]]
    lines.extend(int(value) for value in non_trial_table["tsv_line"])
    if sorted(lines) != list(range(2, len(events) + 2)):
        raise ValueError("Export accounting failed: source rows missing or assigned more than once.")
    return trial_table, non_trial_table, report


def write_tables(project_root: Path, data_root: Path, tables: tuple) -> list[Path]:
    """Create local derivatives only; reject source locations and existing targets."""
    destination = (project_root / "data" / "derivatives" / "sub-s1").resolve()
    if not destination.is_relative_to(project_root.resolve()) or destination.is_relative_to(data_root.resolve()):
        raise ValueError("Output must stay inside the project and outside the source dataset.")
    paths = [destination / "trials.tsv", destination / "non_trial_events.tsv"]
    if any(path.exists() or path.is_symlink() for path in paths):
        raise FileExistsError("Output already exists; refusing to overwrite either table. Omit --write to validate again.")
    destination.mkdir(parents=True, exist_ok=True)
    for path, table in zip(paths, tables, strict=True):
        with path.open("x", encoding="utf-8", newline="") as stream:
            table.to_csv(stream, sep="\t", index=False, na_rep="n/a", lineterminator="\n")
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", required=True, choices=["sub-s1"])
    parser.add_argument("--write", action="store_true", help="Create local derivative TSVs; never overwrite.")
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parent.parent
    try:
        config = json.loads((project_root / "config.local.json").read_text(encoding="utf-8"))
        if not isinstance(config, dict) or not isinstance(config.get("data_root"), str) or not config["data_root"].strip():
            raise ValueError("config.local.json must provide a non-empty string 'data_root'.")
        data_root = Path(config["data_root"])
        if not data_root.is_absolute():
            data_root = project_root / data_root
        if not data_root.is_dir():
            raise ValueError(f"Data directory does not exist: {data_root}")
        participants = pd.read_csv(data_root / "participants.tsv", sep="\t")
        selected = participants.loc[participants["participant_id"] == args.participant]
        if len(selected) != 1:
            raise ValueError("Expected exactly one participant metadata row.")
        event_path = data_root / args.participant / "eeg" / f"{args.participant}_task-task_events.tsv"
        events = pd.read_csv(event_path, sep="\t")
        names = [f"{task}_{suffix}" for task in TASKS for suffix in SUFFIXES]
        mat = loadmat(data_root / MAT_SOURCE, variable_names=names)
        trial_table, non_trial_table, report = build_tables(events, mat, selected.iloc[0])
        paths = write_tables(project_root, data_root, (trial_table, non_trial_table)) if args.write else []
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"Participant: {args.participant}; MATLAB cell {report['index'] + 1}, Python index {report['index']}")
    for task, group in trial_table.groupby("task", sort=False):
        print(f"{task}: {len(group)} trial rows; all feedback and expectation codes match MAT in order.")
    extra_count = int((non_trial_table["event_role"] == "unmatched_expectation").sum())
    print(f"Non-trial events: {len(non_trial_table)} ({extra_count} unmatched expectations; "
          f"{len(non_trial_table) - extra_count} task/pause markers); no trial assignment.")
    print(f"All {len(events)} source event rows are represented exactly once across both tables.")
    for path in paths:
        print(f"Created: {path}")
    if not paths:
        print("Validation only: no files written. Use --write to create local derivative tables.")
    print("OK: Provisional source-preserving tables built; no model/EEG analysis performed.")
    print("Action identity, timing/units and extra-rating meaning remain unresolved; raw values are not corrected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
