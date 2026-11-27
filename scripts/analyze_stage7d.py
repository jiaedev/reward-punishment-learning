"""Reproduce the limited feedback-valence comparison from the published trial TSV."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy
from scipy import stats

CONDITIONS = (("REW", "positive"), ("REW", "negative"), ("PUN", "positive"), ("PUN", "negative"))
CELLS = tuple(f"{task.lower()}_{valence}" for task, valence in CONDITIONS)
METRICS = (*CELLS, "rew_difference", "pun_difference", "interaction")
SETS = (
    ("primary", "fmtheta_db"), ("qc_empty_flags", "fmtheta_db"),
    ("o7_phase_0", "six_bin_phase_0_db"), ("o7_phase_1", "six_bin_phase_1_db"),
    ("o7_phase_2", "six_bin_phase_2_db"), ("o8_baseline_53", "baseline53_db"),
)
LABELS = ("Primary", "QC · empty flags", "O7 · subset 1", "O7 · subset 2",
          "O7 · subset 3", "O8 · 53 samples")
CONTRAST = "(REW negative - REW positive) - (PUN negative - PUN positive)"
MEASURES = tuple(dict.fromkeys(col for _, col in SETS))
PALETTE = {"positive": "#156476", "negative": "#a64a2d", "primary": "#293c57"}


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def load_trials(path):
    with path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    keys = defaultdict(list)
    for row in rows:
        key = (row["task"], int(row["trial_number"]))
        keys[row["participant_id"]].append(key)
        if (row["task"], row["feedback_valence"]) not in CONDITIONS:
            raise ValueError(f"Invalid condition: {key}")
        if row["primary_eligible"] != "1" or row["qc_eligible"] != str(int(row["signal_flags"] == "")):
            raise ValueError(f"Eligibility rule mismatch: {key}")
        if not all(math.isfinite(float(row[m])) for m in MEASURES):
            raise ValueError(f"Missing or nonfinite measurement: {key}")
    expected = Counter((task, i) for task in ("REW", "PUN") for i in range(1, 281))
    if (len(rows), len(keys), sum(row["qc_eligible"] == "1" for row in rows)) != (12880, 23, 10187):
        raise ValueError("Input does not match the approved cohort and QC denominator")
    if any(Counter(ks) != expected for ks in keys.values()):
        raise ValueError("Each participant must have all 560 unique original trial keys")
    return rows, sorted(keys, key=lambda s: int(s.split("s")[-1]))


def difference(negative, positive):
    return None if negative is None or positive is None else negative - positive


def participant_values(rows, ids, name, measure):
    grouped = defaultdict(list)
    for row in rows:
        if name == "qc_empty_flags" and row["qc_eligible"] == "0":
            continue
        grouped[row["participant_id"], row["task"], row["feedback_valence"]].append(float(row[measure]))
    result = []
    for participant in ids:
        lists = [grouped[participant, *key] for key in CONDITIONS]
        means = [statistics.mean(x) if x else None for x in lists]
        reward = difference(means[1], means[0])
        punishment = difference(means[3], means[2])
        result.append(dict(analysis_set=name, participant_id=participant,
                           **{f"{cell}_n": len(x) for cell, x in zip(CELLS, lists)},
                           **dict(zip(CELLS, means)), rew_difference=reward, pun_difference=punishment,
                           interaction=difference(reward, punishment),
                           empty_cells=" ".join(cell for cell, x in zip(CELLS, lists) if not x)))
    return result


def estimate(values):
    n = len(values)
    mean = statistics.mean(values) if n else None
    sd = statistics.stdev(values) if n >= 2 else None
    half = float(stats.t.ppf(0.975, n-1) * sd / math.sqrt(n)) if sd is not None else None
    return dict(n_participants=n, mean_db=mean, sd_db=sd,
                ci95_lower_db=mean-half if half is not None else None,
                ci95_upper_db=mean+half if half is not None else None)


def write_tsv(path, fieldnames, rows):
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save(fig, output, name):
    fig.savefig(output / name, dpi=180, bbox_inches="tight")
    plt.close(fig)


def errorbar(ax, position, row, color, x=False):
    lo, mean, hi = (row[k] for k in ("ci95_lower_db", "mean_db", "ci95_upper_db"))
    if lo is None:
        return
    args = dict(fmt="o", color=color, capsize=4, linewidth=1.35)
    uncertainty = [[mean-lo], [hi-mean]]
    if x:
        ax.errorbar(mean, position, xerr=uncertainty, **args)
    else:
        ax.errorbar(position, mean, yerr=uncertainty, **args)


def make_figures(output, summaries, primary, group):
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.right": False, "axes.spines.top": False})
    fig, ax = plt.subplots(figsize=(7.4, 4.5), layout="constrained")
    for i, (task, valence) in enumerate(CONDITIONS):
        x = i + 0.5 * (i // 2)
        errorbar(ax, x, summaries["primary", CELLS[i]], PALETTE[valence])
    ax.set(xticks=(0, 1, 2.5, 3.5),
           xticklabels=("Reward\nGain", "Reward\nNo gain", "Punishment\nAvoidance", "Punishment\nDelivered"),
           ylabel="Early FMθ (dB)",
           title="Feedback-locked FMθ by outcome\nParticipant means and 95% CIs")
    ax.set_ylim(bottom=min(ax.get_ylim()[0], 0))
    ax.yaxis.grid(alpha=.2)
    save(fig, output, "condition_means.png")

    fig, ax = plt.subplots(figsize=(7.2, 4.5), layout="constrained")
    paired = [row for row in primary if row["interaction"] is not None]
    for row in paired:
        ax.plot([0, 1], [row["rew_difference"], row["pun_difference"]],
                color="#62748b", alpha=.39, lw=.8, marker="o", ms=2.6, zorder=2)
    ax.axhline(0, color="#64748b", lw=.75, ls="--")
    for pos, key in enumerate(("rew_difference", "pun_difference")):
        errorbar(ax, pos, summaries["primary", key], "#151f30")
    ax.set(xlim=(-.22, 1.22), xticks=(0, 1), xticklabels=("Reward", "Punishment"),
           ylabel="Negative − positive FMθ (dB)", title=f"Paired differences across {len(paired)} participants")
    ax.yaxis.grid(alpha=.15)
    save(fig, output, "paired_differences.png")

    fig, ax = plt.subplots(figsize=(7.8, 4.4), layout="constrained")
    ax.axvline(0, color="#64748b", lw=.85, ls="--")
    for i, row in enumerate(group):
        errorbar(ax, i, row, PALETTE["primary"] if i == 0 else PALETTE["positive"], x=True)
    ax.set(yticks=range(len(group)), yticklabels=LABELS, xlabel="Reward difference − punishment difference (dB)",
           title="Prespecified interaction across sensitivity analyses")
    ax.invert_yaxis()
    ax.xaxis.grid(alpha=.17)
    save(fig, output, "interaction_sensitivity.png")


def compare(trials, ids):
    per_person, summary, coverage = [], [], {}
    for name, measure in SETS:
        people = participant_values(trials, ids, name, measure)
        per_person.extend(people)
        totals = {c: [r[f"{c}_n"] for r in people] for c in CELLS}
        used = [r["participant_id"] for r in people if r["interaction"] is not None]
        coverage[name] = dict(trials=sum(map(sum, totals.values())), interaction_participants=used,
                              incomplete_cells={r["participant_id"]: r["empty_cells"].split()
                                                for r in people if r["empty_cells"]})
        for metric in METRICS:
            values = [r[metric] for r in people if r[metric] is not None]
            counts = totals.get(metric)
            summary.append(dict(analysis_set=name, metric=metric, **estimate(values),
                                condition_trials=sum(counts) if counts is not None else None,
                                min_trials_per_participant=min(counts) if counts is not None else None,
                                max_trials_per_participant=max(counts) if counts is not None else None))
    common_ids = set.intersection(*(set(c["interaction_participants"]) for c in coverage.values()))
    common = [p for p in ids if p in common_ids]
    sensitivity = []
    for name, _ in SETS:
        s = next(r for r in summary if r["analysis_set"] == name and r["metric"] == "interaction")
        common_values = [r["interaction"] for r in per_person if r["analysis_set"] == name
                         and r["participant_id"] in common_ids]
        s_common = estimate(common_values)
        sensitivity.append(dict(analysis_set=name, trials=coverage[name]["trials"],
                                **{k: v for k, v in s.items() if k not in ("analysis_set", "metric",
                                   "condition_trials", "min_trials_per_participant", "max_trials_per_participant")},
                                common_n=s_common["n_participants"], common_mean_db=s_common["mean_db"],
                                common_ci95_lower_db=s_common["ci95_lower_db"],
                                common_ci95_upper_db=s_common["ci95_upper_db"]))
    return per_person, summary, coverage, common, sensitivity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    output_names = ("participants.tsv", "group_estimates.tsv", "sensitivity.tsv", "analysis.json",
                    "condition_means.png", "paired_differences.png", "interaction_sensitivity.png")
    output = args.output_dir
    if any((output / name).exists() for name in output_names):
        raise FileExistsError("Use an output directory without Stage 7D results")
    source_hash = sha(args.input)
    trials, ids = load_trials(args.input)
    per_person, summary, coverage, common, sensitivity = compare(trials, ids)
    primary = [r for r in per_person if r["analysis_set"] == "primary"]
    values = [r["interaction"] for r in primary if r["interaction"] is not None]
    if len(values) < 2 or statistics.stdev(values) == 0:
        raise ValueError("Primary t test requires at least two variable participant contrasts")
    test = stats.ttest_1samp(values, 0, alternative="two-sided")
    output.mkdir(parents=True, exist_ok=True)
    write_tsv(output / "participants.tsv", tuple(per_person[0]), per_person)
    write_tsv(output / "group_estimates.tsv", tuple(summary[0]), summary)
    write_tsv(output / "sensitivity.tsv", tuple(sensitivity[0]), sensitivity)
    make_figures(output, {(r["analysis_set"], r["metric"]): r for r in summary}, primary, sensitivity)
    result = dict(primary_contrast=CONTRAST, participant_weighting="equal across participants after within-cell means",
                  ci="Two-sided 95% Student t interval for the mean of participant-level values",
                  primary_test=dict(n=len(values), t=float(test.statistic), df=int(test.df), p=float(test.pvalue),
                                    alternative="two-sided", null_db=0,
                                    eta_p_squared_equivalent=float(test.statistic**2 / (test.statistic**2+test.df))),
                  primary_interaction_distribution=dict(min_db=min(values), median_db=statistics.median(values),
                      max_db=max(values), positive=sum(x > 0 for x in values), negative=sum(x < 0 for x in values),
                      zero=sum(x == 0 for x in values)),
                  coverage=coverage, common_interaction_participants=common,
                  input_sha256=source_hash, analysis_script_sha256=sha(Path(__file__)),
                  versions=dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                                matplotlib=matplotlib.__version__, system=platform.system()),
                  files={name: sha(output / name) for name in output_names if name != "analysis.json"})
    with (output / "analysis.json").open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")
    print(f"Primary interaction {sensitivity[0]['mean_db']:.6f} dB, t({int(test.df)})={test.statistic:.6f}, "
          f"p={test.pvalue:.6g}, n={len(values)}")


if __name__ == "__main__":
    main()

