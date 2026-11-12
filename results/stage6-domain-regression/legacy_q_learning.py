"""Two-option numerical reproduction of public Q_learning.m (C2), M1-M5.

Source: Stolz et al., ds004295 v1.0.0, code/Q_learning.m (2022-10-14).
Only the source equations are targeted; this is not approval of empirical inputs.
Parameters retain C2 order: beta, alpha, decay (gamma), kappa, lambda.
C2 has no intrinsic parameter-bound checks. This evaluator requires finite
parameters but imposes no optimizer bounds; the driver bounds remain separate.
"""
from dataclasses import dataclass

import numpy as np


PARAMETER_ORDER = ("beta", "alpha", "gamma", "kappa", "lambda")


@dataclass
class QLearningResult:
    """Rows are trials; Q columns are supplied option indices 1 and 2.

    q_before, chosen_q and prediction_error use the state before feedback update.
    q_after includes all chosen/unchosen updates on that trial. Probabilities and
    log probabilities describe the choice before its own feedback was observed.
    """
    reinforcement: np.ndarray
    q_before: np.ndarray
    q_after: np.ndarray
    chosen_q: np.ndarray
    prediction_error: np.ndarray
    probabilities: np.ndarray
    log_probabilities: np.ndarray
    negative_log_likelihood: float


def q_learning(parameters, model, actions, feedback, context, intervals=None):
    """Evaluate C2 equations for validated two-option sequences, without fitting.

    model is 1..5, context is 1 (REW) or 2 (PUN). feedback is always raw binary
    positive-feedback coding, not pre-shifted reinforcement. Both option labels
    must occur. M2 additionally requires both outcomes, as in C2 unique(r).
    Only M3 consumes intervals: an aligned, strictly positive finite vector in
    declared input units. No reset, missing-response repair or trial mask exists.

    Stable log softmax is algebraically equivalent to C2's exp/sum/log expression.
    Probabilities may underflow to zero while log probabilities remain finite.
    Q/probabilities/PEs are never clipped. Nonfinite arithmetic raises instead of
    silently returning an invalid numerical trace.
    """
    if isinstance(model, (bool, np.bool_)) or model not in (1, 2, 3, 4, 5):
        raise ValueError("model must be an integer from 1 to 5")
    if isinstance(context, (bool, np.bool_)) or context not in (1, 2):
        raise ValueError("context must be 1 (REW) or 2 (PUN)")
    # Reject nonintegral labels even when their numeric value might compare equal.
    if not isinstance(model, (int, np.integer)) or not isinstance(context, (int, np.integer)):
        raise ValueError("model and context must be integers")
    par = np.asarray(parameters, dtype=np.float64)
    a = np.asarray(actions, dtype=np.float64)
    f = np.asarray(feedback, dtype=np.float64)
    if par.shape != (5,) or not np.isfinite(par).all():
        raise ValueError("parameters must contain five finite values in C2 order")
    if a.ndim != 1 or a.size == 0 or not np.isfinite(a).all():
        raise ValueError("actions must be a nonempty finite vector")
    if not np.array_equal(np.unique(a), [1, 2]):
        raise ValueError("this two-option contract requires both action labels 1 and 2")
    if f.shape != a.shape or not np.isin(f, [0, 1]).all():
        raise ValueError("feedback must be an aligned raw binary vector")
    if model == 2 and np.unique(f).size != 2:
        raise ValueError("C2 DualUpdate requires both observed outcomes")
    if model == 3:
        t = np.asarray(intervals, dtype=np.float64)
        if t.shape != a.shape or not np.isfinite(t).all() or np.any(t <= 0):
            raise ValueError("M3 requires aligned positive finite intervals")
    beta, alpha, gamma, kappa, lam = par
    indices = a.astype(np.int64) - 1
    reinforcement = f.copy() if context == 1 else f - 1
    q = np.full(2, 0.0 if context == 1 else -1.0)
    before = np.empty((a.size, 2))
    after = np.empty_like(before)
    logp = np.empty_like(before)
    pe = np.empty(a.size)
    chosen = np.empty(a.size)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        for i, option in enumerate(indices):
            before[i] = q
            # Subtract the common state offset before multiplication to avoid
            # cancellation in beta*Q - logsumexp(beta*Q), especially for PUN.
            logits = beta * (q - np.max(q))
            logp[i] = logits - np.logaddexp(logits[0], logits[1])
            chosen[i] = q[option]
            pe[i] = reinforcement[i] - chosen[i]
            factor = alpha * (lam / t[i]) if model == 3 else alpha
            q[option] += factor * pe[i]
            other = 1 - option
            if model == 2:
                opposite = 1 - reinforcement[i] if context == 1 else -1 - reinforcement[i]
                q[other] += kappa * alpha * (opposite - q[other])
            elif model == 5 or (model == 4 and f[i] == 1):
                if context == 1:
                    q[other] *= 1 - gamma
                else:
                    q[other] = (1 - gamma) * (1 + q[other]) - 1
            after[i] = q
        probabilities = np.exp(logp)
        nll = float(-logp[np.arange(a.size), indices].sum())
    if not all(np.isfinite(x).all() for x in (before, after, pe, logp)) or not np.isfinite(nll):
        raise FloatingPointError("C2 calculation produced nonfinite state or likelihood")
    return QLearningResult(reinforcement, before, after, chosen, pe, probabilities, logp, nll)
