"""Synthetic-only likelihood/L-BFGS-B technical validation; no empirical fitting."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import scipy

from fit_q_learning import fit_multistart, full_parameters, objective, specification
from q_learning import q_learning
from validate_q_learning import decimal_reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-report", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    target = root / "results/stage6-optimizer-synthetic/validation.json"
    if args.write_report and target.exists():
        raise FileExistsError("Refusing to overwrite existing optimizer validation")
    fixture_rng = np.random.default_rng(20261112)
    actions = fixture_rng.integers(1, 3, 24).tolist()
    feedback = fixture_rng.integers(0, 2, 24).tolist()
    intervals = fixture_rng.integers(50, 101, 24).astype(float).tolist()
    fixture_before = (actions.copy(), feedback.copy(), intervals.copy())
    fits = []
    numerical_errors = []
    repeatability = []
    # Every fit is independently repeated with identical seed/options/input.
    for model in range(1, 6):
        for context in (1, 2):
            seed = 20261111 + model * 10 + context
            fitted = fit_multistart(model, actions, feedback, context, intervals, seed=seed)
            repeated = fit_multistart(model, actions, feedback, context, intervals, seed=seed)
            assert fitted == repeated, (model, context, "nondeterministic fitting record")
            repeatability.append(dict(model=model, context=context, identical=True))
            assert len(fitted["runs"]) == 10
            successful = []
            for run in fitted["runs"]:
                p0 = full_parameters(run["start_active"], model)
                expected = q_learning(p0, model, actions, feedback, context, intervals).negative_log_likelihood
                assert expected == run["initial_nll"]
                independent = decimal_reference(p0, model, actions, feedback, context, intervals)["negative_log_likelihood"]
                numerical_errors.append(abs(expected - independent))
                assert np.isclose(expected, independent, atol=1e-9, rtol=1e-11)
                if run["nll"] is not None:
                    p = full_parameters(run["parameters_active"], model)
                    assert np.isfinite(run["nll"]) and run["objective_matches"]
                    independent = decimal_reference(p, model, actions, feedback, context, intervals)["negative_log_likelihood"]
                    numerical_errors.append(abs(run["nll"] - independent))
                    assert np.isclose(run["nll"], independent, atol=1e-9, rtol=1e-11)
                    assert run["nll"] <= run["initial_nll"] + 1e-7
                if run["eligible"]:
                    assert run["optimizer_success"]
                    successful.append(run)
            if successful:
                best = min(successful, key=lambda r: r["nll"])
                assert fitted["best_start_index"] == best["start_index"] and fitted["best_nll"] == best["nll"]
            else:
                assert fitted["best_start_index"] is None and fitted["best_nll"] is None
            fits.append(fitted)
            print(f"M{model} context {context}: {fitted['success_count']}/10 eligible; best NLL={fitted['best_nll']}", flush=True)

    # Known global minimum: log(2) + log(1+exp(beta*alpha)) >= 2*log(2).
    # M1, REW, a=[1,2], f=[1,0]; beta=0 or alpha=0 attains the bound.
    known = fit_multistart(1, [1, 2], [1, 0], 1, seed=314159)
    assert known["success_count"] > 0
    assert abs(known["best_nll"] - 2 * math.log(2)) < 1e-8
    assert any(r["boundary_parameters"] for r in known["runs"] if r["eligible"])

    starts = [[2.0, .4]] * 10
    stopped = fit_multistart(1, [1, 1, 2, 1, 2, 2, 1, 2],
                            [1, 1, 0, 0, 1, 0, 1, 0], 1,
                            starts=starts, options=dict(maxiter=0))
    assert stopped["all_starts_failed"] and stopped["best_nll"] is None
    assert all(not r["optimizer_success"] and r["status"] == 1 for r in stopped["runs"])

    mixed = fit_multistart(1, [1, 1, 2, 1, 2, 2, 1, 2],
                           [1, 1, 0, 0, 1, 0, 1, 0], 1,
                           starts=[[0., 0.]]*5 + [[2., .4]]*5, options=dict(maxiter=0))
    assert mixed["success_count"] == 5 and mixed["best_start_index"] in range(5)
    assert all(not r["eligible"] for r in mixed["runs"][5:])

    arithmetic = fit_multistart(3, [1, 2], [1, 0], 1, [1e-308, 1],
                                starts=[[10., 1., 1.]] * 10)
    assert arithmetic["all_starts_failed"] and arithmetic["best_parameters"] is None
    assert all(r.get("failure_phase") == "initial_objective" and r["nfev"] == 0 for r in arithmetic["runs"])

    equal_product = []
    for context in (1, 2):
        scores = [objective([3, alpha, lam], 3, actions, feedback, context, intervals)
                  for alpha, lam in [(.5, 4), (.25, 8), (1, 2), (.125, 16)]]
        assert np.allclose(scores, scores[0], atol=1e-12, rtol=1e-12)
        equal_product.append(dict(context=context, pairs=[[.5, 4], [.25, 8], [1, 2], [.125, 16]],
                                  nll=scores, max_abs_difference=float(np.ptp(scores))))

    invalid_cases = [
        dict(model=0), dict(model=True), dict(model=1.0), dict(context=3),
        dict(actions=[0, 2]), dict(feedback=[1]), dict(model=2, feedback=[1, 2]),
        dict(model=3, intervals=[0, 1]), dict(seed=-1), dict(seed=True),
        dict(starts=[[1, .5]] * 9), dict(starts=[[11, .5]] * 10),
        dict(starts=[[1, -.1]] * 10), dict(starts=[[1, .5, 2]] * 10),
        dict(starts=[[float("nan"), .5]] * 10),
        dict(model=3, intervals=[1, 2], starts=[[1, .5, .5]] * 10),
        dict(options=dict(maxiter=-1)), dict(options=dict(maxfun=0)),
        dict(options=dict(eps=0)), dict(options=dict(gtol=float("nan"))),
        dict(options=dict(unknown_option=1)),
    ]
    defaults = dict(model=1, actions=[1, 2], feedback=[1, 0], context=1)
    for override in invalid_cases:
        try:
            fit_multistart(**(defaults | override))
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid input accepted: " + str(override))

    assert (actions, feedback, intervals) == fixture_before
    by_model = []
    for model in range(1, 6):
        cases = [f for f in fits if f["model"] == model]
        eligible = [r for f in cases for r in f["runs"] if r["eligible"]]
        by_model.append(dict(model=model, dimensions=len(specification(model)[0]),
                             success_count=len(eligible), starts=20,
                             context_best_nll={str(f["context"]): f["best_nll"] for f in cases},
                             boundary_successes=sum(bool(r["boundary_parameters"]) for r in eligible),
                             within_context_success_nll_range={str(f["context"]): (
                                 float(np.ptp([r["nll"] for r in f["runs"] if r["eligible"]]))
                                 if f["success_count"] else None) for f in cases},
                             interpretation="Synthetic technical result, not parameter recovery, model comparison or an identified M3 estimate"))
    report = dict(scope="Synthetic likelihood and bounded optimizer validation only", status="passed",
                  fixture=dict(actions=actions, feedback=feedback, intervals=intervals,
                               interval_units="arbitrary declared positive synthetic units, not MAT or physical units",
                               generation="PCG64 seed 20261112; independent binary arrays, not generated by fitted parameters",
                               all_inputs_preserved=True),
                  versions=dict(python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__),
                  fit_summary=by_model, fits=fits, exact_repeatability=repeatability,
                  maximum_absolute_decimal_nll_error=max(numerical_errors),
                  decimal_comparison_tolerance=dict(atol=1e-9, rtol=1e-11),
                  known_global_minimum=dict(expected_nll=2*math.log(2), fit=known,
                                            note="Nonunique boundary optimum; not a generating-parameter recovery result"),
                  forced_iteration_limit=stopped, mixed_termination_selection=mixed, forced_arithmetic_failures=arithmetic,
                  invalid_input_cases=len(invalid_cases), m3_equal_product=equal_product,
                  caveats=["No MATLAB runtime comparison; SciPy and MATLAB RNG/optimizer differ",
                           "C1 lower-bound vector dimensions repaired explicitly; C1 lambda lower bound ambiguous",
                           "No empirical arrays, participant fits, recovery study, final model selection or EEG analysis",
                           "Successful termination can be ftol or projected-gradient stopping, not proof of global/unique optimum",
                           "M3 alpha/lambda remain structurally non-identifiable; no reparameterization or lambda upper cap"],
                  code_sha256_lf={p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                  for p in [Path(__file__), Path(__file__).with_name("fit_q_learning.py"),
                                            Path(__file__).with_name("q_learning.py"), Path(__file__).with_name("validate_q_learning.py")]})
    if args.write_report:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, indent=2, allow_nan=False)
            f.write("\n")
    print(json.dumps(dict(status=report["status"], fit_summary=by_model,
                         maximum_absolute_decimal_nll_error=max(numerical_errors),
                         forced_failure_checks=True, invalid_cases=len(invalid_cases)), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
