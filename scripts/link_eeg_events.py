"""Link sub-s1 trial records to SET events, original urevents and MNE annotations.

No EEG samples, clock corrections, exclusions or model fitting. Record linkage
is verified separately from unresolved scientific meanings and analysis readiness.
"""

import argparse
import json
from pathlib import Path
import re
import sys

import mne
import numpy as np
import pandas as pd
from scipy.io import loadmat

from build_trial_table import MAT_SOURCE, SUFFIXES, build_tables
from check_participant_mapping import TASKS
from check_trial_timing import TIME_SOURCE, TIME_SUFFIXES, check_eeg_events, timing_tables


SET_SOURCE = "sub-s1/eeg/sub-s1_task-task_eeg.set"
# Paper section 2.5: after-trial reversal positions by task order, not task label.
PAPER_TRANSITIONS = {1: [83, 151, 226], 2: [87, 161, 224]}


def link_records(trials, non_trials, audit, events, eeg, annotations):
    """Require explicit, unique event references; preserve unexported urevents."""
    check_eeg_events(events, eeg, annotations)
    key = ["participant_id", "task", "trial_number"]
    if not trials[key].equals(audit[key]):
        raise ValueError("Trial/timing keys differ or are reordered.")
    references = {}
    for row in trials.itertuples(index=False):
        for role in ("selection", "expectation", "feedback"):
            index = int(getattr(row, f"{role}_tsv_line")) - 2
            if index in references:
                raise ValueError("Duplicate trial-to-event reference.")
            references[index] = (row.task, row.trial_number, role)
    for row in non_trials.itertuples(index=False):
        index = int(row.tsv_line) - 2
        if index in references:
            raise ValueError("Non-trial event also assigned to a trial.")
        references[index] = (row.task, None, row.event_role)
    if set(references) != set(range(len(events))):
        raise ValueError("Current events are not accounted for exactly once.")

    original = list(eeg["urevent"])
    reverse = {}
    pointers = []
    for index, event in enumerate(eeg["event"]):
        pointer = float(event["urevent"])
        if not np.isfinite(pointer) or not pointer.is_integer() or not 1 <= pointer <= len(original):
            raise ValueError(f"SET event {index}: invalid urevent pointer.")
        pointer = int(pointer) - 1
        if pointer in reverse:
            raise ValueError("Multiple current events reference one urevent; no guessed mapping.")
        if float(original[pointer]["latency"]) != float(event["latency"]):
            raise ValueError("Current/original event latencies differ; a transformation needs review.")
        reverse[pointer] = index
        pointers.append(pointer)

    records = []
    for original_index, event in enumerate(original):
        latency = float(event["latency"])
        if not np.isfinite(latency):
            raise ValueError("Original event has nonfinite latency.")
        index = reverse.get(original_index)
        record = {"participant_id": "sub-s1", "set_source": SET_SOURCE,
                  "urevent_number_1based": original_index + 1,
                  "urevent_index_0based": original_index,
                  "urevent_marker_raw": event["type"], "urevent_latency_1based": latency,
                  "reference_status": "not_in_current_event" if index is None else "linked",
                  "task": None, "trial_number": None, "event_role": "not_in_current_event",
                  "event_tsv_line": None, "set_event_index_0based": None,
                  "mne_annotation_index_0based": None, "current_marker_raw": None,
                  "sample_0based": None, "onset_s": None, "tsv_duration_raw": None,
                  "set_duration_raw": None, "mne_duration_s": None}
        if index is not None:
            task, trial_number, role = references[index]
            current = events.iloc[index]
            record.update({"task": task, "trial_number": trial_number, "event_role": role,
                           "event_tsv_line": index + 2, "set_event_index_0based": index,
                           "mne_annotation_index_0based": index, "current_marker_raw": current.value,
                           "sample_0based": int(current["sample"]), "onset_s": float(current.onset),
                           "tsv_duration_raw": current.duration,
                           "set_duration_raw": eeg["event"][index]["duration"],
                           "mne_duration_s": annotations.duration[index]})
        records.append(record)
    event_links = pd.DataFrame(records)
    integer_columns = ["trial_number", "event_tsv_line", "set_event_index_0based",
                       "mne_annotation_index_0based", "sample_0based"]
    for column in integer_columns:
        event_links[column] = event_links[column].astype("Int64")

    linked = trials.copy(deep=True)
    for role in ("selection", "expectation", "feedback"):
        indices = linked[f"{role}_tsv_line"].to_numpy(dtype=int) - 2
        linked[f"{role}_set_event_index_0based"] = indices
        linked[f"{role}_mne_annotation_index_0based"] = indices
        linked[f"{role}_urevent_index_0based"] = [pointers[i] for i in indices]
        linked[f"{role}_urevent_marker_raw"] = [original[pointers[i]]["type"] for i in indices]
        linked[f"{role}_mne_duration_s"] = annotations.duration[indices]
    linked["set_source"] = SET_SOURCE
    linked["clock_segment_id"] = audit.segment_id.to_numpy(dtype=int)
    linked["preselection_extra_present"] = audit.preselection_extra_tsv_line.notna().to_numpy()
    linked["record_link_status"] = "digital_event_references_verified"
    linked["analysis_readiness"] = "pending_methodological_decisions"

    # Observe original code-pair runs and compare their starts with paper schedules.
    # A matching schedule is not a dictionary for choice/shape identities.
    linked["observed_feedback_code_run"] = 0
    linked["observed_feedback_code_pair"] = ""
    boundaries = {}
    for task, group in linked.groupby("task", sort=False):
        parsed = [re.fullmatch(r"S\s*(\d+)", value) for value in group.feedback_urevent_marker_raw]
        if any(value is None for value in parsed):
            raise ValueError(f"{task}: unknown original feedback spelling.")
        raw = np.array([int(value.group(1)) for value in parsed])
        pair = (raw - 1) // 2
        starts = np.r_[0, np.flatnonzero(np.diff(pair)) + 1]
        order = int(group.task_order.iloc[0])
        if starts.tolist() != [0, *[n - 1 for n in PAPER_TRANSITIONS[order]]]:
            raise ValueError(f"{task}: observed original feedback-code transitions differ from paper schedule.")
        if len(np.unique(pair)) != 4 or not np.array_equal(raw % 2, group.mat_feedback.to_numpy()):
            raise ValueError(f"{task}: original code-pair or valence pattern differs from inspected pattern.")
        runs = np.searchsorted(starts, np.arange(len(group)), side="right")
        linked.loc[group.index, "observed_feedback_code_run"] = runs
        linked.loc[group.index, "observed_feedback_code_pair"] = [f"{2 * v + 1}/{2 * v + 2}" for v in pair]
        boundaries[task] = (starts[1:] + 1).tolist()
    if len(event_links.loc[event_links.reference_status == "linked"]) != len(events):
        raise ValueError("Incomplete final event linkage.")
    return linked, event_links, boundaries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", required=True, choices=["sub-s1"])
    parser.add_argument("--write", action="store_true", help="Write two new local linkage TSVs; never overwrite.")
    args = parser.parse_args()
    project = Path(__file__).resolve().parent.parent
    try:
        config = json.loads((project / "config.local.json").read_text(encoding="utf-8"))
        if not isinstance(config, dict) or not isinstance(config.get("data_root"), str) or not config["data_root"].strip():
            raise ValueError("Expected a non-empty data_root string.")
        root = Path(config["data_root"])
        if not root.is_absolute():
            root = project / root
        output = (project / "data/derivatives" / args.participant).resolve()
        if not output.is_relative_to(project.resolve()) or output.is_relative_to(root.resolve()):
            raise ValueError("Output must stay inside the project and outside the source dataset.")
        participants = pd.read_csv(root / "participants.tsv", sep="\t")
        selected = participants.loc[participants.participant_id == args.participant]
        if len(selected) != 1 or selected.iloc[0].task_sequence != 1:
            raise ValueError("sub-s1 participant/order metadata differs from inspected reward-first setup.")
        events = pd.read_csv(root / args.participant / "eeg" / f"{args.participant}_task-task_events.tsv", sep="\t")
        behavior = loadmat(root / MAT_SOURCE, variable_names=[f"{t}_{s}" for t in TASKS for s in SUFFIXES])
        trials, other, _ = build_tables(events, behavior, selected.iloc[0])
        eeg = loadmat(root / SET_SOURCE, variable_names=["event", "urevent", "srate", "pnts"], simplify_cells=True)
        annotations = mne.read_annotations(root / SET_SOURCE)
        check_eeg_events(events, eeg, annotations)
        time = loadmat(root / TIME_SOURCE, variable_names=[f"{t}_{s}" for t in TASKS for s in TIME_SUFFIXES])
        audit, segments, _ = timing_tables(trials, other, events, time, eeg)
        for name, rebuilt in [("trials.tsv", trials), ("non_trial_events.tsv", other),
                              ("timing_trials.tsv", audit), ("timing_segments.tsv", segments)]:
            converters = {"urevent_start_epoch_samples_before_segment": str} if name == "timing_segments.tsv" else None
            saved = pd.read_csv(output / name, sep="\t", converters=converters)
            try:
                pd.testing.assert_frame_equal(saved, rebuilt, check_dtype=False,
                    check_exact=not name.startswith("timing_"), rtol=1e-14, atol=1e-12)
            except AssertionError as error:
                raise ValueError(f"Saved {name} differs from source reconstruction.") from error
        linked, event_links, boundaries = link_records(trials, other, audit, events, eeg, annotations)
        paths = [output / "linked_trials.tsv", output / "eeg_event_links.tsv"]
        if args.write:
            if any(path.exists() or path.is_symlink() for path in paths):
                raise FileExistsError("Linkage output already exists; refusing to overwrite. Omit --write to revalidate.")
            for path, table in zip(paths, (linked, event_links), strict=True):
                with path.open("x", encoding="utf-8", newline="") as stream:
                    table.to_csv(stream, sep="\t", index=False, na_rep="n/a", lineterminator="\n")
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Linked {len(linked)} trial records to exact SET and MNE event indices and original urevent references.")
    print(f"Preserved {len(event_links)} original urevents: {len(events)} current-event links and "
          f"{len(event_links) - len(events)} without a current-event counterpart.")
    print(f"Observed feedback-code transitions (first trial of new run): {boundaries}; agree with paper task-order schedules.")
    print(f"Unresolved preselection-extra flags: {int(linked.preselection_extra_present.sum())}; no trials excluded.")
    for path in paths if args.write else []:
        print(f"Created: {path}")
    if not args.write:
        print("Validation only; no files written.")
    print("RECORD LINKAGE VERIFIED for sub-s1 only; action identity, extraction rules and physical timing remain unresolved.")
    print("No corrected intervals/durations, EEG samples, epochs, model fits or cohort expansion.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
