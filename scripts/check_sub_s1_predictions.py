"""Run a fixed-parameter behavioral adequacy check for sub-s1."""

import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path

import numpy as np

from fit_q_learning import full_parameters, specification
from q_learning import q_learning
from recovery_pilot import MODELS, ROOT_SEED, generate, replay


ROOT = Path(__file__).resolve().parents[1]
FIT = ROOT / "results/stage6-sub-s1-trial-v2"
TASKS = {"REW": (1, (82, 150, 225)), "PUN": (2, (86, 160, 223))}
N_TRIALS = 280
N_DRAWS = 1000
WINDOW = 10
# Reserve a point outside the recovery design; keep its choice and outcome streams.
SEED_POINT = 71


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_history(rows, task):
    task_rows = [row for row in rows if row["task"] == task]
    keys = [(row["participant_id"], int(row["trial"])) for row in task_rows]
    require(keys == [("sub-s1", i) for i in range(1, N_TRIALS + 1)], f"{task}: invalid trial keys")
    require(all(row["mat_cell_1based"] == "1" for row in task_rows), f"{task}: unexpected MAT cell")
    actions = np.array([int(row["anonymous_action"]) for row in task_rows])
    feedback = np.array([int(row["raw_feedback"]) for row in task_rows])
    return actions, feedback


def metrics(actions, feedback, reversals, probabilities=None):
    """Use current choice indices, with feedback strata defined by the prior trial."""
    index = np.arange(1, N_TRIALS + 1)
    has_previous = index > 1
    stayed = np.r_[0, actions[1:] == actions[:-1]]
    previous_feedback = np.r_[-1, feedback[:-1]]
    option_a = actions == 1
    predicted_stay = None
    predicted_a = None
    if probabilities is not None:
        predicted_stay = np.r_[0, probabilities[1:][np.arange(N_TRIALS - 1), actions[:-1] - 1]]
        predicted_a = probabilities[:, 0]

    values = {}

    def record(name, mask, actual, expected):
        count = int(mask.sum())
        numerator = int(actual[mask].sum())
        values[name] = {
            "n": count,
            "numerator": numerator,
            "observed": numerator / count if count else None,
            "predicted": float(expected[mask].mean()) if count and expected is not None else None,
        }

    record("stay_all", has_previous, stayed, predicted_stay)
    for valence, code in (("positive", 1), ("negative", 0)):
        record(f"stay_after_{valence}", previous_feedback == code, stayed, predicted_stay)

    for block, (left, right) in enumerate(zip((0, *reversals), (*reversals, N_TRIALS)), 1):
        mask = (index > left) & (index <= right)
        record(f"option_a_block_{block}", mask, option_a, predicted_a)
        record(f"stay_block_{block}", mask & has_previous, stayed, predicted_stay)

    for side in ("pre", "post"):
        pooled = np.zeros(N_TRIALS, dtype=bool)
        for number, boundary in enumerate(reversals, 1):
            end = boundary if side == "pre" else boundary + WINDOW
            mask = (index > end - WINDOW) & (index <= end)
            pooled |= mask
            record(f"switch_reversal_{number}_{side}", mask, 1 - stayed,
                   1 - predicted_stay if predicted_stay is not None else None)
        record(f"switch_reversals_pooled_{side}", pooled, 1 - stayed,
               1 - predicted_stay if predicted_stay is not None else None)
    return values


def observed_predictions(fit, actions, feedback, context, reversals, archived_rows):
    """Evaluate the frozen fit and verify its selected NLL and archived trace."""
    model = fit["model"]
    names = specification(model)[1]
    require(set(fit["selected_parameters"]) == set(names), "Saved active parameter names differ")
    parameters = full_parameters([fit["selected_parameters"][name] for name in names], model)
    trace = q_learning(parameters, model, actions, feedback, context)
    idx = np.arange(N_TRIALS)
    log_p = trace.log_probabilities[idx, actions - 1]
    archived_keys = [(r["participant_id"], r["task"], int(r["trial"]),
                      int(r["anonymous_action"]), int(r["raw_feedback"])) for r in archived_rows]
    require(archived_keys == [("sub-s1", fit["task"], i + 1, int(actions[i]), int(feedback[i]))
                              for i in idx], "Archived trace keys or inputs differ")
    expected = np.array([[float(row[k]) for k in (
        "probability_A", "probability_B", "chosen_log_probability",
        "q_before_A", "q_before_B", "prediction_error")] for row in archived_rows])
    np.testing.assert_allclose(np.column_stack((trace.probabilities, log_p,
                                               trace.q_before, trace.prediction_error)),
                               expected, rtol=0, atol=1e-12)
    np.testing.assert_allclose(trace.probabilities.sum(axis=1), 1, rtol=0, atol=1e-14)
    nll_error = abs(trace.negative_log_likelihood - fit["selected_nll"])
    require(nll_error <= 1e-10, "Saved selected NLL differs")
    groups = metrics(actions, feedback, reversals, trace.probabilities)
    for group in groups.values():
        group["predicted_minus_observed"] = group["predicted"] - group["observed"]

    predictions = []
    for i in idx:
        stay = trace.probabilities[i, actions[i - 1] - 1] if i else None
        predictions.append(("sub-s1", fit["task"], model, i + 1, *trace.probabilities[i],
                            trace.probabilities[i, actions[i] - 1], log_p[i], stay,
                            1 - stay if i else None, *trace.q_before[i], trace.prediction_error[i]))
    return parameters, groups, predictions, nll_error


def compare_distribution(draws, observed):
    valid = draws[np.isfinite(draws)]
    require(valid.size > 0, "Empty simulated metric distribution")
    low, median, high = np.quantile(valid, [0.025, 0.5, 0.975])
    return dict(n_replicates=int(valid.size), mean=float(valid.mean()), sd=float(valid.std(ddof=1)),
                empirical_95_interval=[float(low), float(high)], median=float(median),
                observed_percentile_midrank=float((np.sum(valid < observed)
                                                    + 0.5 * np.sum(valid == observed)) / len(valid) * 100))


def simulations(parameters, model, context, reversals, observed):
    metric_names = list(observed)
    numerators = np.empty((N_DRAWS, len(metric_names)), dtype=np.int16)
    denominators = np.empty_like(numerators)
    errors = {}
    for repeat in range(N_DRAWS):
        sequence = generate(parameters, model, context, repeat, point=SEED_POINT)
        require(tuple(sequence["reversals_after"]) == reversals, "Generator/task schedule mismatch")
        a, f, _, check = replay(sequence)
        require(check["status"] == "passed", "Generator/kernel replay failed")
        for field, error in check["max_errors"].items():
            errors[field] = max(errors.get(field, 0.0), error)
        estimates = metrics(a, f, reversals)
        numerators[repeat] = [estimates[name]["numerator"] for name in metric_names]
        denominators[repeat] = [estimates[name]["n"] for name in metric_names]

    rates = np.divide(numerators, denominators, out=np.full(numerators.shape, np.nan),
                      where=denominators > 0)
    summary = {}
    for j, name in enumerate(metric_names):
        value = observed[name]["observed"]
        entry = compare_distribution(rates[:, j], value)
        entry["trial_denominator_range"] = [int(denominators[:, j].min()), int(denominators[:, j].max())]
        if name.startswith("option_a_block_"):
            # The two-option kernel is permutation-equivariant. Swapping option
            # labels in a generated path gives the initial-B-favored counterpart.
            entry["initial_b_favored"] = compare_distribution(1.0 - rates[:, j], value)
        summary[name] = entry
    return summary, errors, numerators, denominators


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    output = parser.parse_args().output_dir
    require(output.parent.resolve().is_relative_to(ROOT / "results"),
            "Output must be a new directory under the repository results directory")
    if output.exists():
        raise FileExistsError(output)

    inputs = FIT / "input_trials.tsv"
    fits = FIT / "summary.json"
    histories = read_tsv(inputs)
    require(len(histories) == 2 * N_TRIALS, "Unexpected frozen input size")
    by_key = {(row["task"], row["model"]): row for row in json.loads(fits.read_text())["results"]}
    expected_keys = {(task, model) for task in TASKS for model in MODELS}
    require(set(by_key) == expected_keys, "Unexpected saved fit keys")
    predictions, reports, draws = [], [], {}
    provenance = [inputs, fits, FIT / "manifest.json"]
    for task, (context, reversals) in TASKS.items():
        actions, feedback = load_history(histories, task)
        for model in MODELS:
            fit = by_key[task, model]
            require(not fit["selected_descent_detected"], "Selected fit has unresolved descent")
            stem = f"M{model}_{task}"
            trace_path = FIT / f"{stem}_trials.tsv"
            provenance.append(trace_path)
            parameters, conditional, rows, nll_error = observed_predictions(
                fit, actions, feedback, context, reversals, read_tsv(trace_path))
            predictive, replay_errors, numerator, denominator = simulations(
                parameters, model, context, reversals, conditional)
            draws[f"{stem}_numerators"] = numerator
            draws[f"{stem}_denominators"] = denominator
            predictions.extend(rows)
            reports.append(dict(task=task, model=model, fit=fit, n_trials=len(actions),
                                observed_feedback_counts={"negative": int(sum(feedback == 0)),
                                                          "positive": int(sum(feedback == 1))},
                                nll_abs_difference=nll_error, max_replay_errors=replay_errors,
                                conditional=conditional, generated=predictive))
            print(f"{stem}: archived fit replay and {N_DRAWS} generated replays passed.", flush=True)

    manifest = {
        "participant": "sub-s1",
        "scope": "In-sample observed-history and fixed-parameter generative checks",
        "conditional": "Observed choice/feedback history through t-1 determines probabilities for t.",
        "generated": "Softmax choice, then chosen-option independent Bernoulli feedback, then C2 update.",
        "feedback": {"REW": {"0": "no gain", "1": "gain"},
                     "PUN": {"0": "noise delivered", "1": "noise avoided"}},
        "initial_feedback_chances_for_A_and_B": [0.7, 0.3],
        "initial_B_sensitivity": "Label reflection changes option-A share to 1-share and preserves stay/switch.",
        "reversals_after_trial": {task: schedule for task, (_, schedule) in TASKS.items()},
        "window_width_in_trials": WINDOW,
        "replicates_per_model_task": N_DRAWS,
        "seed_rule": "[root,6,model,context,point,repeat,stream,0]; PCG64 via SeedSequence",
        "root_seed": ROOT_SEED, "seed_point": SEED_POINT,
        "repeat_indices": [0, N_DRAWS - 1], "streams": {"choice": 1, "feedback": 2},
        "versions": {"python": platform.python_version(), "numpy": np.__version__},
        "input_sha256": {str(p.relative_to(ROOT).as_posix()): digest(p) for p in provenance},
        "code_sha256_lf": {
            f"scripts/{name}": hashlib.sha256((ROOT / "scripts" / name).read_bytes()
                                              .replace(b"\r\n", b"\n")).hexdigest()
            for name in (Path(__file__).name, "q_learning.py", "recovery_pilot.py", "fit_q_learning.py")
        },
        "draw_columns": list(reports[0]["conditional"]),
        "draw_file": "simulation_draws.npz",
    }
    output.mkdir(exist_ok=False)
    with (output / "predictions.tsv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("participant_id", "task", "model", "trial", "probability_A", "probability_B",
                         "observed_choice_probability", "chosen_log_probability", "probability_stay",
                         "probability_switch", "q_before_A", "q_before_B", "prediction_error"))
        writer.writerows([("n/a" if value is None else value) for value in row] for row in predictions)
    with (output / "simulation_draws.npz").open("xb") as stream:
        np.savez_compressed(stream, **draws)
    with (output / "report.json").open("x", encoding="utf-8") as stream:
        json.dump({"manifest": manifest, "results": reports}, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
