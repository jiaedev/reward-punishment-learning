"""Check Stage 5 coordinate rules on a Stage 7A feedback crosswalk from stdin.

Read SET metadata and event TSVs only. Emit diagnostic JSON on stdout.
"""
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import numpy as np
from scipy.io import loadmat

from prepare_eeg_branches import FS, coordinate, read_rows


def inspect(root, pid, links):
    prefix = root / pid / "eeg" / f"{pid}_task-task"
    header = loadmat(prefix.with_name(prefix.name + "_eeg.set"),
                     variable_names=["pnts", "srate", "urevent"], simplify_cells=True)
    if header["srate"] != 2 * FS:
        raise ValueError(f"{pid}: the Stage 5 decimator requires a 1024 Hz input")
    starts = [int(e["latency"]) - 1 for e in header["urevent"] if e["type"] == "Start Epoch"]
    stops = starts[1:] + [int(header["pnts"])]
    if not starts or starts[0] != 0 or any(a % 2 or b % 2 or b <= a for a, b in zip(starts, stops)):
        raise ValueError(f"{pid}: block dimensions do not support exact halving")
    blocks = [dict(block=i, native_start=a, native_stop=b, output_start=a//2, output_stop=b//2)
              for i, (a, b) in enumerate(zip(starts, stops), 1)]
    events = read_rows(prefix.with_name(prefix.name + "_events.tsv"))
    mapped, issues = {}, []
    for line, row in enumerate(events, 2):
        sample = int(row["sample"])
        try:
            mapped[line] = coordinate(sample, blocks)
        except ValueError as exc:
            issues.append(dict(line=line, marker=row["value"], native=sample, reason=str(exc)))
    coords = [v[0] for v in mapped.values()]
    counts, edge_counts, support = Counter(), Counter(), Counter()
    min_margin = None
    max_error = 0.
    keys = set()
    for link in links:
        task, trial = link["task"], int(link["trial_1based"])
        line, sample = int(link["events_tsv_line"]), int(link["native_sample_0based"])
        positive = int(link["positive_feedback"])
        source = events[line-2]
        marker = int(source["value"][1:].replace("_", "").strip())
        if (sample != int(source["sample"]) or positive not in (0, 1)
                or marker != {"REW": 60, "PUN": 80}[task] + positive):
            raise ValueError(f"{pid} line {line}: crosswalk differs from source")
        keys.add((task, trial))
        center, block, error = mapped[line]
        max_error = max(max_error, abs(error))
        left, stop = starts[block-1]//2, stops[block-1]//2
        group = task + ("_positive" if positive else "_negative")
        counts[group] += 1
        margin = min(center-768-left, stop-1-(center+1536))
        if margin < 6*FS:
            edge_counts[group] += 1
        if min_margin is None or margin < min_margin["samples"]:
            min_margin = dict(samples=margin, task=task, trial=trial)
        # Inclusive offsets on the recorded 512 Hz grid. At 4.18 Hz the
        # Stage 5 Morlet kernel extends 682 samples on each side.
        for label, (first, last) in {"epoch": (-768, 1536), "power_baseline": (-153-682, -103+682),
                                     "early_roi": (128-682, 256+682),
                                     "display": (-153-682, 1024+682)}.items():
            if center + first < left or center + last >= stop:
                support[label] += 1
    if len(links) != 560 or keys != {(t, i) for t in ("REW", "PUN") for i in range(1, 281)}:
        raise ValueError(f"{pid}: invalid trial keys")
    return dict(id=pid, blocks=len(blocks), shortest_block_s=min(np.subtract(stops, starts)).item()/1024,
                event_count=len(events), event_issues=issues,
                nonincreasing_valid_event_pairs=int(sum(np.diff(coords) <= 0)),
                counts=dict(counts), edge_review=dict(edge_counts), nearest=min_margin,
                max_feedback_error_s=max_error, outside_block=dict(support))


def main():
    project = Path(__file__).resolve().parents[1]
    root = project / json.loads((project / "config.local.json").read_text(encoding="utf-8"))["data_root"]
    subjects = defaultdict(list)
    for link in csv.DictReader(sys.stdin, delimiter="\t"):
        subjects[link["participant_id"]].append(link)
    if len(subjects) != 23:
        raise ValueError("Expected the complete 23-participant Stage 7A crosswalk on stdin")
    reports = [inspect(root, pid, links) for pid, links in subjects.items()]
    print(json.dumps(reports, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
