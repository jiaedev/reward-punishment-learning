"""Bounded multi-start C2 NLL optimization; empirical use requires approval.

C1/P1 intent: ten starts, beta [0,10], alpha/gamma/kappa [0,1],
lambda [1,infinity), 10000 iterations. C1's malformed lower-bound vector is
replaced explicitly by model-specific active bounds, not copied or run.
NumPy PCG64 and SciPy L-BFGS-B do not reproduce MATLAB RNG/interior-point paths.
"""
import numpy as np
from scipy.optimize import minimize

from q_learning import PARAMETER_ORDER, q_learning


ACTIVE = {1: (0, 1), 2: (0, 1, 3), 3: (0, 1, 4), 4: (0, 1, 2), 5: (0, 1, 2)}
FULL_BOUNDS = ((0.0, 10.0), (0.0, 1.0), (0.0, 1.0), (0.0, 1.0), (1.0, None))
OPTIONS = dict(maxiter=10000, maxfun=20000, ftol=1e-10, gtol=1e-6,
               eps=1e-8, maxls=20, maxcor=10)


def specification(model):
    if isinstance(model, (bool, np.bool_)) or not isinstance(model, (int, np.integer)) or model not in ACTIVE:
        raise ValueError("model must be an integer from 1 to 5")
    slots = ACTIVE[model]
    return slots, [PARAMETER_ORDER[j] for j in slots], [FULL_BOUNDS[j] for j in slots]


def full_parameters(active, model):
    slots, _, bounds = specification(model)
    x = np.asarray(active, dtype=float)
    if x.shape != (len(slots),) or not np.isfinite(x).all():
        raise ValueError("active parameter dimension/finiteness mismatch")
    if any(v < lo or (hi is not None and v > hi) for v, (lo, hi) in zip(x, bounds)):
        raise ValueError("active parameters are outside model bounds")
    p = np.zeros(5)
    p[list(slots)] = x
    return p


def objective(active, model, actions, feedback, context, intervals=None):
    return q_learning(full_parameters(active, model), model, actions, feedback,
                      context, intervals).negative_log_likelihood


def fit_multistart(model, actions, feedback, context, intervals=None, *, seed=20261111,
                   starts=None, options=None):
    """Return all ten runs and the smallest validated successful NLL.

    Starts are active-coordinate vectors. Inactive C2 slots are fixed at zero.
    Data are validated before optimization; arithmetic failures within a run are
    recorded and abort that start, with no artificial penalty or data repair.
    No parameter recovery, model selection or empirical validity is implied.
    """
    slots, names, bounds = specification(model)
    if isinstance(seed, (bool, np.bool_)) or not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    config = dict(OPTIONS)
    if options is not None:
        if set(options) - set(OPTIONS):
            raise ValueError("unsupported L-BFGS-B option")
        config.update(options)
    for k in ("maxiter", "maxfun", "maxls", "maxcor"):
        v = config[k]
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer)) or v < (0 if k == "maxiter" else 1):
            raise ValueError("invalid integer optimizer limit: " + k)
    for k in ("ftol", "gtol", "eps"):
        if not np.isfinite(config[k]) or config[k] < 0 or (k == "eps" and config[k] == 0):
            raise ValueError("invalid optimizer tolerance: " + k)
    # Zero learning/beta probes the data contract without demanding a finite
    # objective at every nonzero-learning M3 proposal.
    probe = np.zeros(5)
    if model == 3:
        probe[4] = 1
    q_learning(probe, model, actions, feedback, context, intervals)
    if starts is None:
        rng = np.random.default_rng(seed)
        raw = rng.random((10, 5))
        raw[:, 0] *= 10
        raw[:, 4] = 1
        x0s = raw[:, slots]
        start_rule = "PCG64 draws ten five-slot rows; beta scaled by 10, lambda fixed to 1; retain active slots. Not MATLAB draws."
    else:
        x0s = np.asarray(starts, dtype=float)
        start_rule = "Explicit supplied active-coordinate start array"
    if x0s.shape != (10, len(slots)):
        raise ValueError("exactly ten starts with the model's active dimension are required")
    for x in x0s:
        full_parameters(x, model)
    runs = []
    for i, x0 in enumerate(x0s):
        record = dict(start_index=i, start_active=x0.tolist(),
                      start_full=full_parameters(x0, model).tolist(), initial_nll=None,
                      parameters_active=None, parameters_full=None, nll=None,
                      optimizer_success=False, eligible=False, status=None, nit=None,
                      nfev=0, njev=None, objective_calls=0, message="",
                      boundary_parameters=[], objective_matches=False)
        calls = 0
        def tracked(x):
            nonlocal calls
            calls += 1
            return objective(x, model, actions, feedback, context, intervals)
        phase = "initial_objective"
        try:
            record["initial_nll"] = objective(x0, model, actions, feedback, context, intervals)
            phase = "optimizer"
            result = minimize(tracked, x0.copy(), method="L-BFGS-B", jac=None,
                              bounds=bounds, options=config)
            record.update(optimizer_success=bool(result.success), status=int(result.status),
                          nit=int(result.nit), nfev=int(result.nfev), njev=int(result.njev),
                          message=str(result.message), parameters_active=result.x.tolist())
            phase = "final_objective_verification"
            checked = objective(result.x, model, actions, feedback, context, intervals)
            record.update(parameters_full=full_parameters(result.x, model).tolist(), nll=checked,
                          objective_matches=bool(np.isclose(result.fun, checked, rtol=1e-12, atol=1e-12)))
            record["eligible"] = bool(result.success and record["objective_matches"] and np.isfinite(checked))
            record["nll_change"] = checked - record["initial_nll"]
            record["boundary_parameters"] = [
                name for name, value, (lo, hi) in zip(names, result.x, bounds)
                if abs(value-lo) <= 1e-7 or (hi is not None and abs(value-hi) <= 1e-7)]
            gradient = np.array(result.jac, dtype=float)
            record["gradient"] = gradient.tolist()
            projected = gradient.copy()
            for j, (value, (lo, hi)) in enumerate(zip(result.x, bounds)):
                if (value <= lo+1e-10 and gradient[j] > 0) or (hi is not None and value >= hi-1e-10 and gradient[j] < 0):
                    projected[j] = 0
            record["projected_gradient_max_abs"] = float(np.max(abs(projected)))
        except FloatingPointError as exc:
            record.update(eligible=False, failure_phase=phase,
                          message="FloatingPointError: " + str(exc))
        record["objective_calls"] = calls
        runs.append(record)
    eligible = [r for r in runs if r["eligible"]]
    best = min(eligible, key=lambda r: r["nll"]) if eligible else None
    return dict(model=int(model), context=int(context), method="L-BFGS-B", jacobian="forward differences",
                active_parameter_order=names, active_slots=list(slots),
                bounds=[list(b) for b in bounds], options=config, seed=int(seed),
                rng="numpy.default_rng PCG64", start_rule=start_rule, starts=x0s.tolist(),
                boundary_diagnostic_atol=1e-7, n_starts=10,
                success_count=len(eligible), all_starts_failed=not bool(eligible),
                best_start_index=None if best is None else best["start_index"],
                best_nll=None if best is None else best["nll"],
                best_parameters=None if best is None else best["parameters_active"],
                runs=runs)
