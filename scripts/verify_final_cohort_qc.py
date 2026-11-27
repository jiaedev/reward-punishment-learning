"""Verify and index the complete masked QC handoff without altering any prior results."""
from collections import Counter

import numpy as np

from backup_project import eeg_derivative_files
from prepare_cohort_qc_handoff import MASKED_NAME, OUT, pilot_paths, reference, review_counts
from review_eeg_endpoints import ENDPOINTS, SIGNAL, STATUSES, key
from validate_clean_epochs import FREQS, ROOT, digest, read, rows, write_json, write_rows

RESULTS = ROOT / "results"
BATCH = RESULTS / "stage7c-batch-6"
FINAL = RESULTS / "stage7c-qc-handoff-final"
SENSITIVITY = ("baseline53_db", *(f"six_bin_phase_{i}_db" for i in range(3)))
FLAGS = (*SIGNAL, "edge", "low_baseline")
TRIALS = {(task, trial) for task in ("REW", "PUN") for trial in range(1, 281)}


def verify_reference(record):
    file = ROOT / record["path"]
    assert digest(file) == record["sha256"], file
    return file


def new_review(pid):
    public = BATCH / pid / "endpoint_qc"
    validation = public / "endpoint_review_validation.json"
    return dict(participant=pid, masked_review=reference(public / MASKED_NAME),
                review_validation=reference(validation),
                rejoin_key=reference(ROOT / read(validation)["review_key_relative"]),
                trial_source=reference(public / "trial_qc_fmtheta.tsv"))


def verify_trials(pid, trials, approval_path, native_events):
    """Match archived key order to original TSV rows and read back stored samples."""
    cfg = read(approval_path)
    if pid == "sub-s1":
        paths = pilot_paths(pid)
        model = (approval_path.parent / cfg["source_ica"]).resolve()
        removed = cfg["removed_components_zero_based"]
        epoch, signal, grid, measures = (paths[field] for field in ("epoch", "continuous", "grid", "measures"))
        coord_table = paths["geometry"].parent / "epoch_metadata.tsv"
        fit = RESULTS / "stage5-sub-s1"
    else:
        model, measures, fit = (ROOT / cfg[field] for field in ("model", "derivative", "fit"))
        removed = cfg["remove"]
        coord_table = ROOT / cfg["pilot"] / "trial_coordinates.tsv"
        epoch, signal, grid = (measures / name for name in ("epochs.npy", "analysis_cleaned.npy", "epoch_times_s.npy"))
        manifest = read(approval_path.parent / "validation.json")
        assert manifest["approval"] == cfg and manifest["removed"] == removed and not manifest["excluded_trials"]
        assert manifest["source_hashes"][approval_path.relative_to(ROOT).as_posix()] == digest(approval_path)
        assert read(fit / "fit_checks.json")["model_sha256"] == cfg["model_sha256"]
    assert digest(model) == cfg["model_sha256"], pid

    coords = rows(coord_table)
    assert len(trials) == len(coords) == 560 and {key(r) for r in trials} == TRIALS
    assert {r["output_feedback_sample"] for r in trials} == {r["output_feedback_sample"] for r in coords}
    offsets = np.arange(-768, 1537)
    a, y, db, base, power = (np.load(p, mmap_mode="r") for p in (
        epoch, signal, measures / "roi_db.npy", measures / "baseline_power.npy", measures / "roi_power.npy"))
    assert a.shape == (560, 66, 2305) and y.shape[0] == 66
    assert db.shape == power.shape == (560, 6, 18, 129) and base.shape == (560, 6, 18)
    assert np.array_equal(np.load(grid), offsets / 512)
    assert np.array_equal(np.load(measures / "roi_times_s.npy"), offsets[896:1025] / 512)
    assert np.array_equal(np.load(measures / "frequencies_hz.npy"), FREQS)
    line_field = "feedback_tsv_line" if pid == "sub-s1" else "source_tsv_line"
    positive_field = "feedback_event_binary" if pid == "sub-s1" else "positive_feedback"
    for i, (record, coord) in enumerate(zip(trials, coords)):
        assert int(record["epoch_index"]) == i and record["participant_id"] == pid
        assert key(record) == key(coord) and record["trial_excluded"] == "False"
        assert all(record[field] == coord[field] for field in (
            "native_feedback_sample", "output_feedback_sample", line_field, positive_field))
        raw = native_events[int(record[line_field]) - 2]
        marker = int(raw["value"].replace("_", "").strip()[1:].strip())
        assert marker == {"REW": 60, "PUN": 80}[record["task"]] + int(record[positive_field])
        assert int(raw["sample"]) == int(record["native_feedback_sample"])
        f = int(record["output_feedback_sample"])
        assert np.array_equal(a[i, :, 768], y[:, f]), (pid, i)
    assert np.isfinite(db).all() and np.isfinite(base).all() and np.all(base > 0)
    assert np.allclose(np.mean(db, axis=(1, 2, 3)), [float(r["fmtheta_db"]) for r in trials], rtol=0, atol=1e-12)
    return dict(approval=reference(approval_path), model=reference(model), removed=removed,
                coordinates=reference(coord_table), fit=fit), (signal, a.shape, db.shape)


def verify_review(entry, schema, external):
    pid = entry["participant"]
    masked_file, validation_file, lookup_file, trial_file = (
        verify_reference(entry[k]) for k in ("masked_review", "review_validation", "rejoin_key", "trial_source"))
    masked, lookup, trials = (rows(p) for p in (masked_file, lookup_file, trial_file))
    assert len(masked) == len(lookup) == len(trials) == 560
    assert list(masked[0]) == schema
    assert {r["review_id"] for r in lookup} == {r["review_id"] for r in masked}
    assert len({r["review_id"] for r in masked}) == 560 and {int(r["epoch_index"]) for r in lookup} == set(range(560))
    for item in lookup:
        row = trials[int(item["epoch_index"])]
        assert key(item) == key(row) and item["feedback_output"] == row["output_feedback_sample"]
    meta = read(validation_file)
    counts = review_counts(masked)
    assert counts == meta["endpoint_counts"] and not meta["final_trial_exclusions"]
    assert all(row["final_decision"] == "pending" and row["pe_eeg"] == "hold" for row in masked)
    ordered = [(r["review_group"], r["review_id"]) for r in masked]
    assert ordered == sorted(ordered)

    source = ROOT / meta["local_sensitivity"]["path"] if "local_sensitivity" in meta else trial_file
    if "local_sensitivity" in meta:
        verify_reference(meta["local_sensitivity"])
    sensitivity = {key(r): r for r in rows(source)}
    assert set(sensitivity) == TRIALS and set(meta["sensitivity"]) == set(SENSITIVITY)
    for field in SENSITIVITY:
        alt = np.array([abs(float(sensitivity[key(r)][field]) - float(r["fmtheta_db"])) for r in trials])
        assert np.isfinite(alt).all() and np.isclose(alt.max(), meta["sensitivity"][field]["max_abs_db"], rtol=0, atol=1e-12)
    approval = pilot_paths(pid)["cleaning"] if pid in ("sub-s1", "sub-s2") else trial_file.parent / "approval.json"
    native = external / pid / "eeg" / f"{pid}_task-task_events.tsv"
    ica, arrays = verify_trials(pid, trials, approval, rows(native))
    fit = ica.pop("fit")
    existing = (ROOT / path for path in entry.get("separately_reviewed_evidence", []))
    evidence = set(existing) | set(trial_file.parent.glob("*evidence.tsv")) | set(trial_file.parent.glob("support_case*"))
    evidence |= set(trial_file.parent.parent.glob("held_step_review.tsv"))
    evidence |= set(trial_file.parent.parent.glob("residual_peak_followup.tsv"))
    ocular = [fit / "components" / filename for filename in ("review.tsv", "components.tsv", "auxiliary_events.tsv",
             "component_atlas.pdf", "held_and_spectral.png")]
    ocular += [fit / filename for filename in ("component_assessments.tsv", "IC00_review.png", "IC01_review.png")]
    ocular += sorted((trial_file.parent.parent / "ocular_check").glob("**/review_ready.json"))
    row_type_counts = Counter(flag for row in masked for flag in row["signal_flags"].split())
    row_type_counts["any_signal"] = sum(bool(set(row["signal_flags"].split()).intersection(SIGNAL)) for row in masked)
    row_type_counts["late_support_missing"] = sum(row["late_tfr"] == "technical_unavailable" for row in masked)
    counts_by_type = {k: row_type_counts[k] for k in (*FLAGS, "any_signal", "late_support_missing")}
    summary = dict(participant=pid, trials=560, **counts_by_type)
    for ep in counts:
        summary.update({f"{ep['endpoint']}_{status}": ep[status] for status in STATUSES})
    record = dict(entry, status="technical_processing_complete_final_review_pending", endpoint_counts=counts,
                  qc_type_counts=counts_by_type, ica=ica, sensitivity=reference(source), review_signal=arrays[0].relative_to(ROOT).as_posix(),
                  epochs_shape=arrays[1], pointwise_shape=arrays[2], source_events=dict(path=native.relative_to(external).as_posix(), sha256=digest(native)),
                  separately_reviewed_evidence=[reference(p) for p in sorted(evidence) if p.is_file()],
                  ocular_diagnostics=[reference(p) for p in ocular if p.is_file()])
    return masked, summary, record


def final_transfer(record, collected):
    pid = record["participant"]
    public = BATCH / pid / "endpoint_qc"
    manifest_path = public / "validation.json"
    manifest = read(manifest_path)
    cfg = manifest["approval"]
    assessment = ROOT / cfg["assessment"]
    assert digest(assessment / "assessment.json") == cfg["assessment_sha256"]
    assert digest(assessment / "paired_trials.tsv") == cfg["paired_trials_sha256"]
    assert digest(public.parent / "approval_review/summary.json") == cfg["focused_review_sha256"]
    for path, sha in manifest["source_hashes"].items():
        assert digest(ROOT / path) == sha, path
    local = ROOT / cfg["derivative"]
    for file, fields in manifest["files"].items():
        path = local / file
        assert path.stat().st_size == fields["bytes"] and digest(path) == fields["sha256"], path
    files = list(local.iterdir())
    assert all(p in collected for p in files)
    assert all(manifest["prior_diagnostic_max_errors"][name] == 0 for name in (
        "fmtheta_db", "baseline_power_relative", "roi_power_relative"))
    old = read(public.parent / "approval_review/summary.json")["maximum_case"]
    case = next(r for r in rows(public / "named_case_evidence.tsv") if key(r) == key(old))
    assert abs(float(case["transfer_delta_db"]) - old["delta_db"]) < 1e-12
    return dict(participant=pid, validation=reference(manifest_path), maximum_transfer_case=old,
                transfer_error=manifest["prior_diagnostic_max_errors"], manual_convolution_db=manifest["manual_convolution_max_pointwise_db"],
                local_files=len(files), local_bytes=sum(p.stat().st_size for p in files), all_discovered_for_backup=True)


def late_step():
    """Verify the archived residual center for sub-s24 PUN 273 on the saved cleaned signal."""
    base = BATCH / "sub-s24"
    public = base / "endpoint_qc"
    manifest = read(public / "validation.json")
    old = next(row for row in rows(base / "held_step_review.tsv") if row["max_remaining_trial_keys"] == "PUN 273")
    trial = next(r for r in rows(public / "trial_qc_fmtheta.tsv") if key(r) == ("PUN", 273))
    signal = np.load(ROOT / manifest["approval"]["derivative"] / "analysis_cleaned.npy", mmap_mode="r")
    sample = int(old["max_remaining_step_sample"])
    ch = manifest["channels"].index(old["max_remaining_step_channel"])
    change = float(abs(signal[ch, sample] - signal[ch, sample - 1]) * 1e6)
    assert np.isclose(change, float(old["max_remaining_step_in_window_uveq"]), rtol=0, atol=1e-9)
    rel = sample - int(trial["output_feedback_sample"])
    half = manifest["wavelet_geometry"]["half_support_samples"]
    assert rel > 256 + half and rel <= 1024 + half
    return dict(participant="sub-s24", task="PUN", trial=273, channel=manifest["channels"][ch], sample=sample,
                feedback_offset_s=rel / 512, step_reader_uveq=change,
                original_evidence=reference(base / "held_step_review.tsv"),
                interpretation="The residual center is within the late display envelope. Earlier filter spread remains possible.")


def main():
    if FINAL.exists():
        raise FileExistsError(FINAL)
    historical = read(OUT / "inventory.json")
    assert historical["technical_processing_complete"] == 21
    expected = [r["participant"] for r in historical["participants"]]
    external = ROOT / read(ROOT / "config.local.json")["data_root"]
    profiles = Counter()
    combined = {e: Counter({s: 0 for s in STATUSES}) for e in ENDPOINTS}
    index, summaries = [], []
    for entry in historical["participants"]:
        pid = entry["participant"]
        if pid in historical["pending_ica_approval"]:
            entry = new_review(pid)
        masked, summary, record = verify_review(entry, historical["common_masked_schema"], external)
        for row in masked:
            for e in ENDPOINTS:
                assert row[e] in STATUSES
                profiles[row["review_group"], e, row[e]] += 1
                combined[e][row[e]] += 1
        index.append(record)
        summaries.append(summary)
        print(f"{pid} audit complete", flush=True)
    assert len(set(expected)) == len(index) == 23 and [r["participant"] for r in index] == expected
    assert all(sum(c.values()) == 12880 for c in combined.values())
    assert combined["pe_eeg"]["hold"] == 12880
    collected = set(eeg_derivative_files(ROOT))
    transfers = [final_transfer(r, collected) for r in index if r["participant"] in historical["pending_ica_approval"]]
    late = late_step()

    FINAL.mkdir()
    write_rows(FINAL / "review_load_by_type.tsv", [dict(review_group=g, endpoint=e, provisional_status=s, count=n)
                for (g, e, s), n in sorted(profiles.items())])
    write_rows(FINAL / "review_load_by_participant.tsv", summaries)
    write_json(FINAL / "final_transfer_audit.json", dict(participants=transfers, late_residual_case=late))
    write_json(FINAL / "inventory.json", dict(
        technical_processing_complete=23, masked_review_rows=12880, pending_ica_approval=[],
        common_masked_schema=historical["common_masked_schema"], endpoints=combined,
        all_trial_decisions_pending=True, review_rejoin_identity=historical["review_rejoin_identity"],
        review_limitations=historical["review_limitations"], required_next_work=historical["required_next_work"][1:] + [
            "Freeze endpoint-specific decisions and the analysis-ready trial set after key verification; validate PE predictors separately."],
        reviewer_order="Open only masked_review files initially. Access separate evidence through the local rejoin key when needed, with task, valence, FMtheta and PE still hidden.",
        participants=index, historical_handoff=reference(OUT / "inventory.json"),
        handoff_script=reference(ROOT / "scripts/verify_final_cohort_qc.py")))


if __name__ == "__main__":
    main()

