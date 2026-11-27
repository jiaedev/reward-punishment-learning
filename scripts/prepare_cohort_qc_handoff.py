"""Prepare outcome-masked QC handoff views from saved cohort artifacts."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import random

import numpy as np
from mne.time_frequency import morlet

from assess_sub_s2_removal import TAPER
from compute_fmtheta import FREQS, PILOT, ROI, calculate, complex_tfr, reduce_power, robust
from fit_ica_trial import rows, write_json, write_rows
from review_eeg_endpoints import ENDPOINTS, SIGNAL, STATUSES, key, recommendation
from validate_clean_epochs import FS, ROOT, digest, read

RESULTS = ROOT / "results"
OUT = RESULTS / "stage7c-qc-handoff"
DERIVATIVES = ROOT / "data/derivatives"
BASELINE = slice(615, 666)
ROI_TIMES = slice(896, 1025)
HALF = max(len(w) // 2 for w in morlet(FS, FREQS, n_cycles=7, zero_mean=True))
MASKED_NAME = "endpoint_review_blinded.tsv"
S1_FLAGS = dict(zip((*SIGNAL, "edge", "low_baseline"), (
    "amplitude_candidate", "abrupt_change_candidate", "high_frequency_candidate",
    "anterior_excursion_candidate", "known_transient", "block_edge_review_6s", "low_baseline_candidate"
)))


def relative(path):
    return path.relative_to(ROOT).as_posix()


def reference(path):
    return dict(path=relative(path), sha256=digest(path))


def review_counts(table):
    return [
        dict(endpoint=endpoint, **{s: sum(x[endpoint] == s for x in table) for s in STATUSES})
        for endpoint in ENDPOINTS
    ]


def group(flags, supported):
    labels = "+".join(flags) if flags else "none"
    return labels + ("|late_supported" if supported else "|late_support_missing")


def pilot_paths(pid):
    local = DERIVATIVES / pid
    if pid == "sub-s1":
        historical = RESULTS / "stage5-sub-s1"
        measures = local / "fmtheta_trial_v1/full"
        continuous = local / "analysis_ica_cleaned_v1"
        epoch = local / "feedback_epochs_v1"
        return dict(table=historical / "trial_fmtheta.tsv", measures=measures,
                    epoch=epoch / "epochs.npy", grid=epoch / "times.npy",
                    continuous=continuous / "analysis_cleaned.npy",
                    geometry=epoch / "manifest.json", check=historical / "fmtheta_validation.json",
                    cleaning=continuous / "manifest.json",
                    recorded_context=measures.parent / "pilot/pilot_sensitivity.tsv",
                    archived_sensitivity=measures / "method_sensitivity.tsv")
    historical = RESULTS / "stage7c-sub-s2-clean-epoch-theta"
    measures = local / "stage7c_clean_epoch_theta_v1"
    return dict(table=historical / "trial_qc_fmtheta.tsv", measures=measures,
                epoch=measures / "epochs.npy", grid=measures / "epoch_times_s.npy",
                continuous=measures / "analysis_cleaned.npy",
                geometry=historical / "validation.json", check=historical / "validation.json",
                cleaning=historical / "approval.json",
                coords=RESULTS / "stage7c-sub-s2-pilot/trial_coordinates.tsv",
                burst=RESULTS / "stage7c-sub-s2-removal-assessment/temporary_effects/assessment.json")


def pilot_support(row, block):
    center = int(row["output_feedback_sample"])
    begin, end = center - 768, center + 1537
    low, high = (block[k] for k in ("output_start", "output_stop"))
    margin = min(begin - low, high - end)
    early = low <= center - 153 - HALF and center + 256 + HALF < high
    late = low <= center - 153 - HALF and center + 1024 + HALF < high
    return begin, end, margin, early, late


def pilot_compatibility(pid):
    paths = pilot_paths(pid)
    out = OUT / pid
    local = DERIVATIVES / pid / "stage7c_qc_handoff_v1"
    if out.exists() or local.exists():
        raise FileExistsError("Preserve existing handoff outputs")
    s1 = pid == "sub-s1"
    trials = rows(paths["table"])
    assert len(trials) == len({key(r) for r in trials}) == 560
    assert all(int(r["epoch_index"]) == i and r["trial_excluded"] == "False" for i, r in enumerate(trials))
    blocks = read(paths["geometry"])["blocks"]
    channels = read(paths["geometry"])["channels"]
    check = read(paths["check"])
    axes = paths["measures"]
    db, power, baseline = (np.load(axes / (k + ".npy"), mmap_mode="r")
                           for k in ("roi_db", "roi_power", "baseline_power"))
    epochs = np.load(paths["epoch"], mmap_mode="r")
    continuous = np.load(paths["continuous"], mmap_mode="r")
    assert epochs.shape == (560, 66, 2305) and db.shape == power.shape == (560, 6, 18, 129)
    assert baseline.shape == (560, 6, 18)
    assert np.array_equal(np.load(paths["grid"]), np.arange(-768, 1537) / FS)
    assert np.array_equal(np.load(axes / "roi_times_s.npy"), np.arange(128, 257) / FS)
    assert np.array_equal(np.load(axes / "frequencies_hz.npy"), FREQS)
    roi = [channels.index(ch) for ch in ROI]
    assert np.all(np.isfinite(baseline)) and np.all(baseline > 0)
    if s1:
        native_sensitivity = {key(r): r for r in rows(paths["archived_sensitivity"])}
        assert len(native_sensitivity) == 560
    else:
        old_coords = rows(paths["coords"])
        fields = ("task", "trial_number", "output_feedback_sample", "native_feedback_sample")
        assert [tuple(r[k] for k in fields) for r in old_coords] == [tuple(r[k] for k in fields) for r in trials]
    baseline_z = np.empty(baseline.shape)
    for task in ("PUN", "REW"):
        indices = np.array([i for i, r in enumerate(trials) if r["task"] == task])
        assert indices.size == 280
        baseline_z[indices] = robust(np.log10(baseline[indices]))
    aliases = S1_FLAGS if s1 else {k: k for k in (*SIGNAL, "edge", "low_baseline")}
    mask_inputs, sensitivity = [], []
    legacy_z = "min_log_baseline_robust_z" if s1 else "min_logbaseline_z"
    payload = hashlib.sha256()
    tail = ("PUN", 60 if s1 else 212)
    tail_sample = 1462934 if s1 else int(read(paths["cleaning"])["tail_review"][0]["event_output"])
    for i, row in enumerate(trials):
        center = int(row["output_feedback_sample"])
        block = blocks[int(row["block"]) - 1]
        start, stop, margin, early, late = pilot_support(row, block)
        begin_name, end_name = ("output_start", "output_stop_exclusive") if s1 else ("epoch_start", "epoch_stop")
        assert (int(row[begin_name]), int(row[end_name])) == (start, stop) and margin >= 0
        assert np.array_equal(epochs[i, :, 768], continuous[:, center])
        assert np.isfinite(db[i]).all() and np.all(power[i] > 0)
        assert np.allclose(db[i], 10 * np.log10(power[i] / baseline[i, ..., None]), rtol=1e-12, atol=1e-12)
        primary = float(row["fmtheta_db"])
        assert abs(db[i].mean() - primary) < 1e-12
        if s1:
            payload.update(db[i].tobytes())
            assert margin == min(int(row["left_clearance_samples"]), int(row["right_clearance_samples"]))
            assert row["technical_valid"] == "True" and row["crosses_processing_boundary"] == "False"
        else:
            assert margin == int(row["unused_edge_samples"]) and row["epoch_in_block"] == "True"
            assert early == (row["baseline_support_in_block"] == row["roi_support_in_block"] == "True")
            assert late == (row["display_support_in_block"] == "True")
        names = [name for name, legacy in aliases.items() if row[legacy] == "True"]
        z = baseline_z[i]
        assert abs(z.min() - float(row[legacy_z])) < 1e-10 and (z.min() < -5) == ("low_baseline" in names)
        assert ("edge" in names) == (margin < 6 * FS)
        channel = ROI[np.unravel_index(z.argmin(), z.shape)[0]] if "low_baseline" in names else ""
        comps = [float(db[i, :, phase::3].mean()) for phase in range(3)]
        if s1:
            saved = native_sensitivity[key(row)]
            assert abs(float(saved["primary_db"]) - primary) < 1e-12
            assert all(abs(float(saved[f"six_bin_phase_{j}_db"]) - v) < 1e-12 for j, v in enumerate(comps))
            alternate = float(saved["baseline53_db"])
        else:
            z_tf, p = calculate(epochs[i, roi], TAPER, BASELINE, ROI_TIMES)
            assert np.allclose(baseline[i], p["baseline"], rtol=2e-12, atol=0)
            assert np.allclose(power[i], p["power_roi"], rtol=2e-12, atol=0)
            alternate = reduce_power(abs(z_tf)**2, slice(614, 667), ROI_TIMES)["value"]
        sensitivity.append(dict(task=row["task"], trial=row["trial_number"], primary_db=primary, baseline53_db=alternate,
                                **{f"six_bin_phase_{j}_db": v for j, v in enumerate(comps)}))
        evidence = (("ptp_flag_channels", "step_flag_channels", "hf_flag_channels") if s1 else
                    ("amplitude_channels", "step_channels", "hf_channels"))
        amp, step, fast = (row[k].replace(";", " ") for k in evidence)
        assert (key(row) == tail) == ("tail" in names)
        early_state, e_reason = recommendation(names, False, False, early, False)
        late_state, l_reason = recommendation(names, False, False, late, True)
        mask_inputs.append(dict(review_group=group(names, late), signal_flags=" ".join(names),
                                amplitude_channels=amp, step_channels=step, hf_channels=fast,
                                block_edge_clearance_samples=margin, low_baseline_channel=channel,
                                held_step_offset_s=f"{(tail_sample - center) / FS:.4f}" if key(row) == tail else "",
                                early_fmtheta=early_state, early_reason=e_reason, late_tfr=late_state, late_reason=l_reason,
                                pe_eeg="hold", pe_eeg_signal_review=early_state,
                                pe_reason="The EEG recommendation is provisional. Participant model and rating predictors require separate validation.",
                                final_decision="pending"))
    if s1:
        assert payload.hexdigest() == check["roi_db_payload_sha256"]
    else:
        for k in ("roi_db.npy", "roi_power.npy", "baseline_power.npy", "analysis_cleaned.npy", "epochs.npy"):
            p = (axes / k)
            assert digest(p) == check["files"][k]["sha256"]
    selected = set(PILOT) if s1 else {key(r) for i, r in enumerate(trials) if "edge" in mask_inputs[i]["signal_flags"].split()}
    selected.add(tail)
    selected.add(key(min(trials, key=lambda r: float(r[legacy_z]))))
    saved_context = {key(r): r for r in rows(paths["recorded_context"])
                     if r["variant"] == "same_block_extension_preserve_epoch_taper"} if s1 else {}
    context = []
    for i, row in enumerate(trials):
        if key(row) not in selected:
            continue
        a, b, _, _, _ = pilot_support(row, blocks[int(row["block"]) - 1])
        old = saved_context.get(key(row))
        if old:
            delta = float(old["delta_db"])
            assert abs(float(old["primary_db"]) - float(row["fmtheta_db"])) < 1e-12
        else:
            block = blocks[int(row["block"]) - 1]
            start, stop = max(a - HALF, block["output_start"]), min(b + HALF, block["output_stop"])
            original = epochs[i, roi]
            assert np.array_equal(continuous[roi, a:b], original)
            ext = continuous[roi, start:stop].copy() - original[:, :52].mean(axis=1, keepdims=True)
            inner = slice(a - start, b - start)
            ext[:, inner] *= TAPER
            tf = complex_tfr(ext)[..., inner]
            delta = reduce_power(abs(tf)**2, BASELINE, ROI_TIMES)["value"] - float(row["fmtheta_db"])
        context.append(dict(task=row["task"], trial=row["trial_number"], context_minus_primary_db=delta,
                            source="archived_same_block_probe" if old else "saved_cleaned_signal_probe"))
    order = list(range(560))
    random.Random(20261126).shuffle(order)
    mask, rejoin = [], []
    for seq, i in enumerate(order, 1):
        token = f"Q{seq:03d}"
        row = trials[i]
        mask.append(dict(review_id=token, **mask_inputs[i]))
        rejoin.append(dict(review_id=token, epoch_index=i, task=row["task"], trial=row["trial_number"],
                           feedback_output=row["output_feedback_sample"]))
    mask.sort(key=lambda r: (r["review_group"], r["review_id"]))
    counts = review_counts(mask)
    out.mkdir(parents=True)
    local.mkdir(parents=True)
    write_rows(out / MASKED_NAME, mask)
    write_rows(out / "endpoint_review_counts.tsv", counts)
    write_rows(local / "endpoint_review_key.tsv", rejoin)
    write_rows(local / "sensitivity.tsv", sensitivity)
    write_rows(local / "context.tsv", context)
    write_json(local / "case_evidence.json", dict(
        task=tail[0], trial=tail[1], dominant_sample=tail_sample,
        note="Historical transient or tail observation. Previous filtering may spread activity."))
    keys = ("baseline53_db", *(f"six_bin_phase_{j}_db" for j in range(3)))
    sens = {}
    for k in keys:
        delta = np.abs([r[k] - r["primary_db"] for r in sensitivity])
        sens[k] = dict(median_abs_db=float(np.median(delta)), max_abs_db=float(delta.max()))
    sources = [p for p in paths.values() if p.is_file()]
    sources += [axes / name for name in ("roi_db.npy", "roi_power.npy", "baseline_power.npy",
                                         "roi_times_s.npy", "frequencies_hz.npy")]
    write_json(out / "endpoint_review_validation.json", dict(
        participant=pid, status="recommendations_ready_researcher_adjudication_pending", trial_count=560,
        trial_source=relative(paths["table"]), verified_payload_sources=[reference(p) for p in dict.fromkeys(sources)],
        review_key_relative=relative(local / "endpoint_review_key.tsv"), endpoint_counts=counts, sensitivity=sens,
        sensitivity_source=("archived_O8_and_readback_O7" if s1 else "saved_ROI_dB_O7_and_saved_epochs_O8"),
        context_count=len(context), max_abs_context_db=max(abs(r["context_minus_primary_db"]) for r in context),
        grouped_profile_counts=dict(Counter(r["review_group"] for r in mask)),
        local_sensitivity=reference(local / "sensitivity.tsv"), local_context=reference(local / "context.tsv"),
        local_case_evidence=reference(local / "case_evidence.json"),
        review_script_sha256=digest(Path(__file__)),
        final_trial_exclusions=[]))


def regroup(pid):
    src = RESULTS / "stage7c-first-batch" / pid / "endpoint_qc"
    manifest = read(src / "endpoint_review_validation.json")
    key_path = ROOT / manifest["review_key_relative"]
    trial_path = src / "trial_qc_fmtheta.tsv"
    prior = rows(src / MASKED_NAME)
    by_id = {row["review_id"]: row for row in rows(key_path)}
    trials = rows(trial_path)
    assert len(prior) == len(by_id) == len(trials) == 560
    view = []
    for original in prior:
        token = original["review_id"]
        trial = trials[int(by_id[token]["epoch_index"])]
        supported = trial["display_support_in_block"] == "True"
        view.append(dict(review_id=token, review_group=group(original["signal_flags"].split(), supported),
                         **{k: v for k, v in original.items() if k != "review_id"}))
    view.sort(key=lambda x: (x["review_group"], x["review_id"]))
    assert review_counts(view) == manifest["endpoint_counts"]
    out = OUT / pid
    out.mkdir(parents=True)
    write_rows(out / MASKED_NAME, view)
    write_json(out / "endpoint_review_validation.json", dict(
        participant=pid, status="presentation_only_regrouping", trial_count=560, trial_source=relative(trial_path),
        original_masked_table=reference(src / MASKED_NAME), original_review=reference(src / "endpoint_review_validation.json"),
        original_key=reference(key_path), review_key_relative=relative(key_path), sensitivity=manifest["sensitivity"],
        endpoint_counts=manifest["endpoint_counts"], grouped_profile_counts=dict(Counter(x["review_group"] for x in view)),
        final_trial_exclusions=[]))


def build_index():
    complete = {}
    manifests = sorted(RESULTS.glob("stage7c-*/**/endpoint_review_validation.json"))
    for path in manifests:
        meta = read(path)
        if path.is_relative_to(OUT):
            pid = meta["participant"]
            source = ROOT / meta["trial_source"]
        else:
            base = path.parent if (path.parent / "validation.json").is_file() else path.parent.parent
            pid = read(base / "validation.json")["participant"]
            source = base / "trial_qc_fmtheta.tsv"
            if pid in ("sub-s3", "sub-s8"):
                continue
        assert pid not in complete
        complete[pid] = (path, meta, source)
    assert len(complete) == 21
    profiles = Counter()
    status_counts = {key: Counter() for key in ENDPOINTS}
    index = []
    schema = None
    for pid, (path, meta, source) in sorted(complete.items(), key=lambda x: int(x[0][5:])):
        masked_path = path.parent / MASKED_NAME
        lookup_path = ROOT / meta["review_key_relative"]
        masked, lookup, trials = (rows(p) for p in (masked_path, lookup_path, source))
        assert len(masked) == len(lookup) == len(trials) == 560
        assert len({r["review_id"] for r in lookup}) == 560
        assert {r["review_id"] for r in lookup} == {r["review_id"] for r in masked}
        assert [(r["review_group"], r["review_id"]) for r in masked] == sorted(
            (r["review_group"], r["review_id"]) for r in masked)
        if schema is None:
            schema = list(masked[0])
        assert list(masked[0]) == schema and not ({"task", "trial", "feedback_valence", "fmtheta_db", "PE"} & set(schema))
        for item in lookup:
            row = trials[int(item["epoch_index"])]
            assert (item["task"], item["trial"], item["feedback_output"]) == (
                row["task"], row["trial_number"], row["output_feedback_sample"])
            assert row["trial_excluded"] == "False"
        counts = review_counts(masked)
        assert counts == meta["endpoint_counts"] and meta["final_trial_exclusions"] == []
        assert set(meta["sensitivity"]) == {"baseline53_db", *(f"six_bin_phase_{j}_db" for j in range(3))}
        for row in masked:
            assert row["final_decision"] == "pending" and row["pe_eeg"] == "hold"
            for e in ENDPOINTS:
                assert row[e] in STATUSES
                profiles[row["review_group"], e, row[e]] += 1
                status_counts[e][row[e]] += 1
        public = source.parent
        evidence = [p for folder in (path.parent, public) for p in
                    (folder / "held_step_evidence.tsv", folder / "named_case_evidence.tsv", folder / "support_case_summary.json")
                    if p.is_file()]
        if pid in ("sub-s1", "sub-s2"):
            evidence.extend(pilot_paths(pid).values())
            evidence.append(ROOT / meta["local_case_evidence"]["path"])
        else:
            evidence.extend(p for p in (public / "validation.json", public / "approval.json",
                                        public.parent / "held_step_review.tsv", public.parent / "residual_peak_followup.tsv")
                            if p.is_file())
        index.append(dict(participant=pid, status="technical_processing_complete_final_review_pending",
                          masked_review=reference(masked_path), review_validation=reference(path), rejoin_key=reference(lookup_path),
                          trial_source=reference(source), endpoint_counts=counts,
                          separately_reviewed_evidence=sorted({relative(p) for p in evidence if p.is_file()
                                                              and p.suffix not in (".npy", ".npz")})))
    last = RESULTS / "stage7c-batch-6"
    definitions = read(last / "participants.json")
    waiting = [r for r in read(last / "validation.json")["participants"] if r["participant"] in ("sub-s18", "sub-s24")]
    for row in waiting:
        pid = row["participant"]
        p = ROOT / definitions[pid]["public"] / "approval_review/summary.json"
        assert read(p)["status"] == "researcher_approval_pending" and pid not in complete
        assert not (ROOT / definitions[pid]["derivative"] / "post_ica").exists()
        index.append(dict(participant=pid, status="ica_removal_approval_pending", decision_evidence=reference(p)))
    assert len(index) == 23
    write_rows(OUT / "review_load_by_type.tsv", [
        dict(review_group=g, endpoint=e, provisional_status=s, count=n)
        for (g, e, s), n in sorted(profiles.items())
    ])
    write_json(OUT / "inventory.json", dict(technical_processing_complete=21, masked_review_rows=11760,
        pending_ica_approval=[r["participant"] for r in waiting], common_masked_schema=schema,
        endpoints=status_counts, all_trial_decisions_pending=True,
        review_rejoin_identity=["participant", "review_id"],
        review_limitations=["Residual ocular and recording artifacts still require masked adjudication.",
                            "The full late display is a support check. No late TFR is claimed.",
                            "PE review awaits independent predictor validation.",
                            "O7 and O8 remain limited reconstructions of original-method choices."],
        required_next_work=["Approve and process both waiting participants.",
                            "Adjudicate provisional endpoint statuses while keeping masked outcomes separate.",
                            "Rejoin decisions by participant and review ID and verify complete trial coverage."],
        participants=index, handoff_script_sha256=digest(Path(__file__))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("sub-s1", "sub-s2", "sub-s3", "sub-s8", "index"))
    step = parser.parse_args().step
    if step == "index":
        build_index()
    elif step in ("sub-s1", "sub-s2"):
        pilot_compatibility(step)
    else:
        regroup(step)

