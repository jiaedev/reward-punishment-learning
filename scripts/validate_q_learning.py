"""Synthetic C2-equation checks; no empirical input, optimization or MATLAB run.

The independent evaluator uses Decimal arithmetic and direct exp/sum/log rather
than the production NumPy log-softmax or any shared update helper. Hand-derived
state tables additionally protect against a shared transcription error.
"""
import argparse
from decimal import Decimal, localcontext
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

from q_learning import PARAMETER_ORDER, q_learning


ATOL = 1e-12
RTOL = 1e-12
COMPARISONS = {str(m): 0 for m in range(1, 6)}
MAX_ERROR = {str(m): 0.0 for m in range(1, 6)}


def decimal_reference(parameters, model, actions, feedback, context, intervals):
    """Independent source transcription for the finite synthetic fixtures only."""
    with localcontext() as ctx:
        ctx.prec = 80
        beta, alpha, decay, coupling, time_scale = map(lambda x: Decimal(str(x)), parameters)
        q = [Decimal(0 if context == 1 else -1) for _ in range(2)]
        rewards = [Decimal(int(x) - (context - 1)) for x in feedback]
        outcomes = [Decimal(1-context), Decimal(2-context)]  # Declared binary task domain.
        pre, post, chosen, errors, probability, logs = [], [], [], [], [], []
        total = Decimal(0)
        for i, a in enumerate(actions):
            selected = a - 1
            pre.append(list(q))
            weights = [(beta * value).exp() for value in q]
            probs = [w / sum(weights) for w in weights]
            probability.append(probs)
            logs.append([x.ln() for x in probs])
            total -= probs[selected].ln()
            chosen.append(q[selected])
            error = rewards[i] - q[selected]
            errors.append(error)
            if model == 3:
                q[selected] = q[selected] + alpha * (time_scale / Decimal(str(intervals[i]))) * error
            else:
                q[selected] = q[selected] + alpha * error
            if model == 2:
                imagined = outcomes[1] if rewards[i] == outcomes[0] else outcomes[0]
                for j in range(2):
                    if j != selected:
                        q[j] = q[j] + coupling * alpha * (imagined - q[j])
            if model in (4, 5) and (model == 5 or rewards[i] == Decimal(2 - context)):
                for j in range(2):
                    if j != selected:
                        if context == 1:
                            q[j] = (1 - decay) * q[j]
                        else:
                            q[j] = (1 - decay) * (1 + q[j]) - 1
            post.append(list(q))
        convert = lambda x: np.array(x, dtype=np.float64)
        return dict(q_before=convert(pre), q_after=convert(post), chosen_q=convert(chosen),
                    prediction_error=convert(errors), probabilities=convert(probability),
                    log_probabilities=convert(logs), negative_log_likelihood=float(total))


class SyntheticC2Checks(unittest.TestCase):
    def check_reference(self, par, model, a, f, context, intervals):
        observed = q_learning(par, model, a, f, context, intervals)
        expected = decimal_reference(par, model, a, f, context, intervals)
        for name, value in expected.items():
            actual = getattr(observed, name)
            np.testing.assert_allclose(actual, value, atol=ATOL, rtol=RTOL, err_msg=name)
            MAX_ERROR[str(model)] = max(MAX_ERROR[str(model)], float(np.max(np.abs(actual - value))))
        COMPARISONS[str(model)] += 1
        return observed

    def test_hand_calculated_states_and_likelihood(self):
        expected = {
            1: [[.5, 0], [.5, 0], [.25, 0], [.25, .5]],
            2: [[.5, 0], [.6, 0], [.3, .2], [.24, .6]],
            3: [[.5, 0], [.5, 0], [.25, 0], [.25, .25]],
            4: [[.5, 0], [.5, 0], [.25, 0], [.1875, .5]],
            5: [[.5, 0], [.375, 0], [.1875, 0], [.140625, .5]],
        }
        a, f, t = [1, 2, 1, 2], [1, 0, 0, 1], [2, 4, 2, 4]
        for m in range(1, 6):
            for context in (1, 2):
                with self.subTest(model=m, context=context):
                    r = self.check_reference([2, .5, .25, .4, 2], m, a, f, context, t)
                    post = np.array(expected[m]) - (context - 1)
                    pre = np.vstack([np.full(2, -(context - 1)), post[:-1]])
                    chosen = pre[np.arange(4), np.array(a) - 1]
                    probs = np.array([[1 / (1 + math.exp(2 * (q[1] - q[0]))),
                                       1 / (1 + math.exp(2 * (q[0] - q[1])))] for q in pre])
                    np.testing.assert_allclose(r.q_after, post, atol=ATOL, rtol=RTOL)
                    np.testing.assert_allclose(r.q_before, pre, atol=ATOL, rtol=RTOL)
                    np.testing.assert_allclose(r.chosen_q, chosen, atol=ATOL, rtol=RTOL)
                    np.testing.assert_allclose(r.prediction_error, np.array(f) - (context - 1) - chosen, atol=ATOL)
                    np.testing.assert_allclose(r.probabilities, probs, atol=ATOL, rtol=RTOL)
                    self.assertAlmostEqual(r.negative_log_likelihood, -sum(math.log(probs[i, a[i]-1]) for i in range(4)), places=12)
                    np.testing.assert_array_equal(r.probabilities[0], [.5, .5])

    def test_boundary_and_interior_parameters(self):
        a, f, t = [1, 2, 2, 1, 1, 2], [1, 0, 1, 0, 1, 0], [2, 4, 3, 5, 1, 6]
        profiles = [[0, 0, 0, 0, 1], [10, 1, 1, 1, 1], [2.3, .35, .4, .6, 4]]
        for slot in range(5):
            for value in ([0, 10] if slot == 0 else [1, 4] if slot == 4 else [0, 1]):
                p = [2, .5, .25, .4, 2]
                p[slot] = value
                profiles.append(p)
        for m in range(1, 6):
            for context in (1, 2):
                for p in profiles:
                    with self.subTest(model=m, context=context, parameters=p):
                        self.check_reference(p, m, a, f, context, t)

    def test_beta_zero_chance_likelihood(self):
        for m in range(1, 6):
            for c in (1, 2):
                r = q_learning([0, .7, .3, .4, 2], m, [1, 2, 1, 2], [1, 0, 0, 1], c, [1, 2, 3, 4])
                np.testing.assert_array_equal(r.probabilities, np.full((4, 2), .5))
                self.assertAlmostEqual(r.negative_log_likelihood, 4 * math.log(2), places=14)

    def test_extreme_beta_stable_logs_without_probability_clipping(self):
        # beta=1000 exceeds the reported fitting cap 10: numerical stress only.
        for m in range(1, 6):
            for c in (1, 2):
                r = self.check_reference([1000, 1, 0, 0, 1], m, [1, 2], [1, 0], c, [1, 1])
                self.assertTrue(np.isfinite(r.log_probabilities).all())
                self.assertEqual(r.probabilities[1, 1], 0.0)
                self.assertAlmostEqual(r.negative_log_likelihood, 1000 + math.log(2), places=12)
        with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
            literal_reward_probability = np.exp(0.) / (np.exp(1000.) + np.exp(0.))
            literal_pun_probability = np.exp(-1000.) / (np.exp(0.) + np.exp(-1000.))
        self.assertEqual(literal_reward_probability, 0)
        self.assertEqual(literal_pun_probability, 0)

    def test_inactive_parameter_invariance_and_reductions(self):
        a, f, t = [1, 2, 1, 2], [1, 0, 0, 1], [2, 2, 2, 2]
        active = {1: [0, 1], 2: [0, 1, 3], 3: [0, 1, 4], 4: [0, 1, 2], 5: [0, 1, 2]}
        for c in (1, 2):
            for m in range(1, 6):
                p = np.array([2, .5, .25, .4, 2.])
                alt = p.copy()
                for j in set(range(5)) - set(active[m]):
                    alt[j] = 99
                x, y = q_learning(p, m, a, f, c, t), q_learning(alt, m, a, f, c, t)
                np.testing.assert_array_equal(x.q_after, y.q_after)
                self.assertEqual(x.negative_log_likelihood, y.negative_log_likelihood)
            base = q_learning([2, .5, 0, 0, 2], 1, a, f, c)
            for m in [2, 3, 4, 5]:
                r = q_learning([2, .5, 0, 0, 2], m, a, f, c, t)
                np.testing.assert_array_equal(base.q_after, r.q_after)
                self.assertEqual(base.negative_log_likelihood, r.negative_log_likelihood)

    def test_option_relabeling_and_context_shift(self):
        a, f, t = [1, 2, 2, 1], [1, 0, 1, 0], [2, 3, 4, 5]
        for m in range(1, 6):
            p = [3, .6, .2, .3, 2]
            rew = q_learning(p, m, a, f, 1, t)
            pun = q_learning(p, m, a, f, 2, t)
            np.testing.assert_allclose(rew.q_before, pun.q_before + 1, atol=ATOL)
            np.testing.assert_allclose(rew.q_after, pun.q_after + 1, atol=ATOL)
            np.testing.assert_allclose(rew.prediction_error, pun.prediction_error, atol=ATOL)
            np.testing.assert_allclose(rew.log_probabilities, pun.log_probabilities, atol=ATOL)
            self.assertAlmostEqual(rew.negative_log_likelihood, pun.negative_log_likelihood, places=12)
            for c in (1, 2):
                original = q_learning(p, m, a, f, c, t)
                swap = q_learning(p, m, [3-x for x in a], f, c, t)
                np.testing.assert_allclose(original.q_before, swap.q_before[:, ::-1], atol=ATOL)
                np.testing.assert_allclose(original.prediction_error, swap.prediction_error, atol=ATOL)
                self.assertAlmostEqual(original.negative_log_likelihood, swap.negative_log_likelihood, places=12)

    def test_m3_equal_product_and_zero_alpha_ridges(self):
        a, f, t = [1, 2, 1, 2, 1, 2], [1, 0, 0, 1, 1, 0], [1, 2, 3, 4, 5, 6]
        for c in (1, 2):
            reference = q_learning([3, .5, 0, 0, 4], 3, a, f, c, t)
            for alpha, lam in [(.25, 8), (1, 2), (.125, 16)]:
                r = self.check_reference([3, alpha, 0, 0, lam], 3, a, f, c, t)
                np.testing.assert_array_equal(reference.q_before, r.q_before)
                np.testing.assert_array_equal(reference.q_after, r.q_after)
                np.testing.assert_array_equal(reference.prediction_error, r.prediction_error)
                np.testing.assert_array_equal(reference.log_probabilities, r.log_probabilities)
                self.assertEqual(reference.negative_log_likelihood, r.negative_log_likelihood)
            x = q_learning([3, 0, 0, 0, 1], 3, a, f, c, t)
            y = q_learning([3, 0, 0, 0, 100], 3, a, f, c, t)
            np.testing.assert_array_equal(x.q_after, y.q_after)
            self.assertEqual(x.negative_log_likelihood, y.negative_log_likelihood)

    def test_m3_overshoot_is_not_clipped(self):
        r = self.check_reference([1, 1, 0, 0, 4], 3, [1, 2], [1, 0], 1, [1, 1])
        self.assertEqual(r.q_after[0, 0], 4)
        self.assertGreater(r.q_after.max(), 1)

    def test_input_preservation_and_repeated_call_reset(self):
        p = np.array([2, .5, .25, .4, 2])
        a, f, t = np.array([1, 2, 1, 2]), np.array([1, 0, 0, 1]), np.array([1, 2, 3, 4])
        copies = [x.copy() for x in [p, a, f, t]]
        for m in range(1, 6):
            for c in (1, 2):
                x = q_learning(p, m, a, f, c, t)
                y = q_learning(p, m, a, f, c, t)
                np.testing.assert_array_equal(x.q_before, y.q_before)
                np.testing.assert_array_equal(x.q_before[1:], x.q_after[:-1])
        for original, copy in zip([p, a, f, t], copies):
            np.testing.assert_array_equal(original, copy)

    def test_observed_subsets_of_declared_domain(self):
        for model in range(1, 6):
            for context in (1, 2):
                for actions in ([1, 1, 1], [2, 2, 2], [1, 2, 1]):
                    for feedback in ([0, 0, 0], [1, 1, 1], [0, 1, 0]):
                        with self.subTest(model=model, context=context, actions=actions, feedback=feedback):
                            self.check_reference([3, .4, .3, .6, 2], model,
                                                 actions, feedback, context, [2, 3, 4])

    def test_invalid_inputs_fail_without_repair(self):
        defaults = dict(parameters=[2, .5, 0, 0, 1], model=1, actions=[1, 2], feedback=[1, 0], context=1)
        cases = [
            dict(model=0), dict(model=1.0), dict(model=True), dict(context=3),
            dict(parameters=[1, 2]), dict(parameters=[1, np.nan, 0, 0, 1]),
            dict(actions=[]), dict(actions=[0, 2]), dict(actions=[3, 2]),
            dict(actions=[1, 1.5]), dict(feedback=[1]), dict(feedback=[1, -1]),
            dict(feedback=[1, np.nan]), dict(feedback=[1, 2]),
            dict(model=3), dict(model=3, intervals=[0, 1]),
            dict(model=3, intervals=[-1, 1]), dict(model=3, intervals=[1]),
            dict(model=3, intervals=[1, np.inf]),
        ]
        for overrides in cases:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                q_learning(**(defaults | overrides))
        # Extreme finite inputs can exceed representable arithmetic, without a
        # clipping/penalty rule being silently added to C2.
        with self.assertRaises(FloatingPointError):
            q_learning([1, 1, 0, 0, 1e308], 3, [1, 2], [1, 0], 1, [1e-308, 1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-report", action="store_true", help="Create a new small synthetic report exclusively.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    target = root / "results/stage6-synthetic/validation.json"
    if args.write_report and target.exists():
        raise FileExistsError("Refusing to overwrite an existing synthetic validation report")
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SyntheticC2Checks)
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    print(stream.getvalue(), file=sys.stderr)
    report = dict(
        scope="Synthetic source-equation validation only; no MATLAB runtime comparison or empirical application",
        status="passed" if result.wasSuccessful() else "failed",
        parameter_order=list(PARAMETER_ORDER), tolerance=dict(atol=ATOL, rtol=RTOL),
        independent_reference="80-digit Decimal exp/sum/log with independent C2 update transcription, plus hand-calculated state tables",
        test_methods=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        decimal_comparisons_by_model=COMPARISONS, maximum_absolute_reference_error_by_model=MAX_ERROR,
        m3_identifiability="Equal alpha*lambda pairs give identical traces/log probabilities/NLL in the tested fixtures; structural ambiguity, not an optimizer result",
        stability="Stable log-softmax; no state/probability clipping; beta=1000 is an out-of-fitting-range stress test; probabilities may underflow while log probabilities remain finite",
        kernel_domain="Finite five-slot parameters; no fitting bounds enforced. C2 itself has no bounds. Declared two-option/binary-outcome domain; observed subsets allowed; M3 requires aligned positive finite intervals.",
        limitations=["O3 remains unresolved; C2 code equation is the approved numerical target", "No actual arrays, fitting, optimizer, saved-fit comparison, recovery simulation or EEG analysis", "C1/P1 fitting bounds and empirical assumptions remain separately gated"],
        source=dict(dataset="ds004295", version="1.0.0", file="code/Q_learning.m", sha256="c34cd9ae66e933100579ee7d3a9b234a444963533d7e7467d3801fce6e984451"),
        python=sys.version.split()[0], numpy=np.__version__,
        code_sha256_lf={str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                        for p in [Path(__file__), Path(__file__).with_name("q_learning.py")]},
    )
    if args.write_report and result.wasSuccessful():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, indent=2, allow_nan=False)
            f.write("\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
