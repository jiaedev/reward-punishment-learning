"""Check sub-s1's behavioral MAT cell using feedback sequences and mean RTs.

Read-only participant identification with optional event-triple reconstruction.
No EEG signal reads or derived-file writes.
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.io import loadmat


TASKS = {"REW": (100, 101, 60, 61), "PUN": (200, 201, 80, 81)}
EXPECTED_TRIALS = 280  # Bounded check of the inspected sub-s1 task exports.
RT_ATOL = 1e-9  # Stored RT units; allows ten-decimal TSV rounding, not timing error.


def event_codes(events: pd.DataFrame) -> np.ndarray:
    """Normalize marker spellings in memory while retaining source rows."""
    if "value" not in events:
        raise ValueError("Events TSV lacks 'value'.")
    # Accept the observed space notation and the dictionary's underscore notation.
    # The original table is not changed; no markers are silently discarded.
    codes = events["value"].astype("string").str.extract(r"^S[ _]*(\d+)$", expand=False)
    if codes.isna().any():
        raise ValueError("Events contain missing or unsupported marker spellings.")
    return codes.astype(int).to_numpy()


def feedback_sequences(events: pd.DataFrame) -> dict[str, np.ndarray]:
    """Extract feedback in file order, requiring one enclosing task interval."""
    codes = event_codes(events)
    result = {}
    for task, (start, end, negative, positive) in TASKS.items():
        starts = np.flatnonzero(codes == start)
        ends = np.flatnonzero(codes == end)
        if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
            raise ValueError(f"{task}: expected one ordered start/end marker pair.")
        positions = np.flatnonzero(np.isin(codes, [negative, positive]))
        if len(positions) != EXPECTED_TRIALS:
            raise ValueError(f"{task}: expected {EXPECTED_TRIALS} feedback events, got {len(positions)}.")
        if np.any(positions <= starts[0]) or np.any(positions >= ends[0]):
            raise ValueError(f"{task}: feedback occurs outside its task interval.")
        # 1 denotes positive feedback, including successful avoidance in PUN.
        result[task] = (codes[positions] == positive).astype(int)
    return result


def reconstruct_trials(events: pd.DataFrame) -> dict:
    """Account for ordered event triples without repairing ambiguous sequences.

    A candidate trial starts at selection and ends at feedback. Exactly one
    intervening expectation is required. Expectations outside such intervals
    are retained separately; their behavioral meaning remains unresolved.
    Source rows below are zero-based positions in the TSV, excluding its header.
    """
    feedback_sequences(events)  # Require the bounded feedback counts/boundaries.
    codes = event_codes(events)
    for column in ("onset", "sample"):
        if column not in events:
            raise ValueError(f"Events TSV lacks '{column}'.")
        values = pd.to_numeric(events[column], errors="raise").to_numpy(dtype=float)
        if not np.isfinite(values).all() or np.any(values < 0) or np.any(np.diff(values) <= 0):
            raise ValueError(f"{column}: expected finite, nonnegative, strictly increasing values; no sorting applied.")
        if column == "sample" and np.any(values != np.floor(values)):
            raise ValueError("sample: expected integer sample positions.")

    spans = []
    for task, (start, end, _, _) in TASKS.items():
        spans.append((int(np.flatnonzero(codes == start)[0]),
                      int(np.flatnonzero(codes == end)[0]), task))
    spans.sort()
    if any(left[1] >= right[0] for left, right in zip(spans, spans[1:])):
        raise ValueError("Task intervals overlap or nest.")

    result = {"trials": {}, "unmatched_expectations": [], "control_rows": []}
    accounted = set()
    for start, end, task in spans:
        base = TASKS[task][2] - 10
        trials = []
        selection = None
        expectation = None
        paused = False
        result["control_rows"].extend([start, end])
        accounted.update([start, end])
        for row in range(start + 1, end):
            code = codes[row]
            where = f"{task}, TSV line {row + 2} ({events.iloc[row]['value']})"
            if code in (150, 151):
                if selection is not None:
                    raise ValueError(f"{where}: pause boundary interrupts a pending trial.")
                if (code == 150 and paused) or (code == 151 and not paused):
                    raise ValueError(f"{where}: unbalanced pause markers.")
                paused = code == 150
                result["control_rows"].append(row)
            elif paused:
                raise ValueError(f"{where}: task event occurs during a pause.")
            elif code in (base + 1, base + 2):
                if selection is not None:
                    raise ValueError(f"{where}: repeated selection before feedback; no pairing chosen.")
                selection = row
            elif base + 3 <= code <= base + 6:
                if selection is None:
                    result["unmatched_expectations"].append((task, row))
                elif expectation is not None:
                    raise ValueError(f"{where}: multiple expectations within one trial; no rating chosen.")
                else:
                    expectation = row
            elif code in TASKS[task][2:]:
                if selection is None:
                    raise ValueError(f"{where}: feedback without a pending selection.")
                if expectation is None:
                    raise ValueError(f"{where}: missing expectation between selection and feedback.")
                trials.append((selection, expectation, row))
                selection = None
                expectation = None
            else:
                raise ValueError(f"{where}: unexpected marker in this task interval.")
            accounted.add(row)
        if paused or selection is not None:
            raise ValueError(f"{task}: task ends during a pause or unfinished trial.")
        if len(trials) != EXPECTED_TRIALS:
            raise ValueError(f"{task}: expected {EXPECTED_TRIALS} complete event triples, got {len(trials)}.")
        result["trials"][task] = trials

    outside = sorted(set(range(len(events))) - accounted)
    if outside:
        raise ValueError(f"Events outside task intervals at TSV lines {[row + 2 for row in outside]}.")
    assigned = [row for trials in result["trials"].values() for triple in trials for row in triple]
    assigned += [row for _, row in result["unmatched_expectations"]]
    assigned += result["control_rows"]
    if len(assigned) != len(events) or len(set(assigned)) != len(events):
        raise ValueError("Event accounting failed: missing or multiply assigned source rows.")
    return result


def cell_vectors(mat: dict, name: str) -> list[np.ndarray]:
    """Preserve MATLAB cell positions; reject unexpected or nonfinite contents."""
    if name not in mat:
        raise ValueError(f"MAT file lacks '{name}'.")
    cells = mat[name]
    if cells.dtype != object or cells.ndim != 2 or 1 not in cells.shape or cells.size == 0:
        raise ValueError(f"{name}: expected a nonempty MATLAB cell vector.")
    vectors = []
    for index, cell in enumerate(cells.ravel(order="F")):
        values = np.asarray(cell)
        if values.ndim != 2 or 1 not in values.shape or values.size == 0:
            raise ValueError(f"{name}, MATLAB cell {index + 1}: expected a nonempty vector.")
        if values.dtype.kind not in "iuf" or not np.isfinite(values).all():
            raise ValueError(f"{name}, MATLAB cell {index + 1}: expected finite real numbers.")
        vectors.append(values.ravel())
    return vectors


def match_participant(mat: dict, feedback: dict, participant: pd.Series) -> dict:
    """Require unique same-cell matches in both tasks, then corroborate with RTs."""
    cells = {f"{task}_{suffix}": cell_vectors(mat, f"{task}_{suffix}")
             for task in TASKS for suffix in ("feedback", "rt")}
    counts = {len(values) for values in cells.values()}
    if len(counts) != 1:
        raise ValueError("Feedback and RT variables have inconsistent participant counts.")
    candidates = {}
    for task in TASKS:
        vectors = cells[f"{task}_feedback"]
        if any(not np.isin(v, [0, 1]).all() for v in vectors):
            raise ValueError(f"{task}: MAT feedback contains values other than 0/1.")
        matches = [i for i, v in enumerate(vectors) if np.array_equal(v, feedback[task])]
        if len(matches) != 1:
            raise ValueError(f"{task}: expected a unique full-sequence match; "
                             f"MATLAB candidate cells: {[i + 1 for i in matches]}.")
        candidates[task] = matches[0]
    if len(set(candidates.values())) != 1:
        raise ValueError(f"REW and PUN identify different MATLAB cells: {candidates} (zero-based).")
    index = candidates["REW"]
    report = {"index": index, "cell_count": counts.pop(), "tasks": {}}
    for task in TASKS:
        rt = cells[f"{task}_rt"][index]
        if len(rt) != len(feedback[task]):
            raise ValueError(f"{task}: RT and matched feedback lengths differ.")
        observed = float(rt.mean())  # No dropping, imputation, or unit conversion.
        declared = float(participant[f"{task}_RTs"])
        if not np.isfinite(declared) or not np.isclose(observed, declared, rtol=0, atol=RT_ATOL):
            raise ValueError(f"{task}: mean RT mismatch: MAT={observed}, metadata={declared}.")
        report["tasks"][task] = (len(feedback[task]), observed, declared)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", required=True, choices=["sub-s1"],
                        help="Only the inspected participant is supported in this bounded check.")
    parser.add_argument("--check-trials", action="store_true",
                        help="Also reconstruct event triples and report unmatched expectations; write no files.")
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parent.parent
    try:
        config = json.loads((project_root / "config.local.json").read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("config.local.json must contain a JSON object.")
        root_value = config.get("data_root")
        if not isinstance(root_value, str) or not root_value.strip():
            raise ValueError("'data_root' must be a non-empty string.")
        root = Path(root_value)
        if not root.is_absolute():
            root = project_root / root
        if not root.is_dir():
            raise ValueError(f"Data directory does not exist: {root}")
        participants = pd.read_csv(root / "participants.tsv", sep="\t")
        required = {"participant_id", "REW_RTs", "PUN_RTs"}
        if not required.issubset(participants.columns):
            raise ValueError(f"Participants TSV lacks columns: {sorted(required - set(participants.columns))}")
        selected = participants.loc[participants["participant_id"] == args.participant]
        if len(selected) != 1:
            raise ValueError("Expected exactly one participant metadata row.")
        event_path = root / args.participant / "eeg" / f"{args.participant}_task-task_events.tsv"
        events = pd.read_csv(event_path, sep="\t")
        feedback = feedback_sequences(events)
        mat_path = root / "code" / "Data" / "RevEx1_behavioralData.mat"
        names = [f"{task}_{suffix}" for task in TASKS for suffix in ("feedback", "rt")]
        mat = loadmat(mat_path, variable_names=names)
        report = match_participant(mat, feedback, selected.iloc[0])
        structure = reconstruct_trials(events) if args.check_trials else None
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"Participant: {args.participant}")
    print(f"Behavioral source: {mat_path.relative_to(root)}")
    print(f"Event source: {event_path.relative_to(root)}")
    print(f"Candidate cell count: {report['cell_count']}")
    print(f"Matched MATLAB cell (1-based): {report['index'] + 1}")
    print(f"Matched Python index (0-based): {report['index']}")
    for task, (count, observed, declared) in report["tasks"].items():
        print(f"{task}: {count}/{count} feedback values match; unique same-cell candidate.")
        print(f"{task} mean RT (stored units): MAT={observed:.12f}, metadata={declared:.12f}, "
              f"absolute difference={abs(observed - declared):.3g}")
    print(f"RT comparison: rtol=0, atol={RT_ATOL:g} in stored units; no unit conversion.")
    print("OK: Participant-to-behavioral-cell correspondence supported for sub-s1 only.")
    print("RT summaries corroborate supplied data; they are not an independent RT reconstruction.")
    if structure is not None:
        for task, trials in structure["trials"].items():
            extra = sum(owner == task for owner, _ in structure["unmatched_expectations"])
            print(f"{task}: {len(trials)} selection -> expectation -> feedback triples; "
                  f"{extra} unmatched expectation events retained separately.")
        for task, row in structure["unmatched_expectations"]:
            event = events.iloc[row]
            print(f"UNMATCHED {task}: TSV line {row + 2}, value={event['value']!r}, "
                  f"onset={event['onset']}, sample={event['sample']}; outside selection-feedback interval.")
        matched = sum(3 * len(trials) for trials in structure["trials"].values())
        extra = len(structure["unmatched_expectations"])
        controls = len(structure["control_rows"])
        print(f"Event accounting: {matched} trial events + {extra} unmatched expectations "
              f"+ {controls} task/pause markers = {len(events)} source rows; each accounted for once.")
        print("OK: Event structure checked; unmatched expectations remain unresolved, not deleted or reassigned.")
        print("Event triples are provisional structural records, not a validated behavioral trial table.")
    else:
        print("Trial structure was not checked (use --check-trials for the bounded event check).")
    print("Action identities, behavioral trial linkage, timing discrepancies, other MAT files, and cohort inclusion remain unverified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
