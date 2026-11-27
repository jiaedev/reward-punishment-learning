"""Build outcome-masked endpoint review proposals from validated EEG derivatives."""
import argparse
from collections import Counter
from pathlib import Path
import random

import numpy as np
from mne.time_frequency import morlet

from fit_ica_trial import rows, write_json, write_rows
from compute_fmtheta import FREQS, ROI
from validate_clean_epochs import FS, ROOT, digest, read

SIGNAL = ("amplitude", "step", "hf", "anterior", "tail")
ENDPOINTS = ("early_fmtheta", "late_tfr", "pe_eeg")
STATUSES = ("technical_unavailable", "recommend_include", "recommend_exclude", "hold")


def key(row):
    return row["task"], int(row.get("trial_number", row.get("trial")))


def held_steps(path, original, cleaned, windows, trial_rows, half):
    """Measure dominant recorded steps within previously reviewed ICA holds."""
    original = np.load(original, mmap_mode="r")
    cleaned = np.load(cleaned, mmap_mode="r")
    probes = []
    for w in windows:
        start, stop = w["start"], w["stop"]
        before, after = original[:64, start:stop], cleaned[:64, start:stop]
        step = abs(np.diff(before, axis=1))
        ch, offset = np.unravel_index(step.argmax(), step.shape)
        sample = int(start + offset + 1)
        residual = abs(after[ch, offset+1]-after[ch, offset])
        for trial in trial_rows:
            if int(trial["block"]) != w["block"]:
                continue
            feedback = int(trial["output_feedback_sample"])
            relative = sample-feedback
            early = -153-half <= relative <= 256+half
            display = -153-half <= relative <= 1024+half
            within_epoch = int(trial["epoch_start"]) <= sample < int(trial["epoch_stop"])
            if display or within_epoch:
                probes.append(dict(task=trial["task"], trial=trial["trial_number"], dominant_step_output=sample,
                    feedback_offset_s=relative/FS, block=w["block"], channel=path[ch],
                    input_step_uveq=float(step[ch,offset]*1e6), residual_step_uveq=float(residual*1e6),
                    overlaps_early_envelope=bool(early), overlaps_display_envelope=bool(display),
                    overlaps_epoch=bool(within_epoch)))
        if not any(v["dominant_step_output"] == sample for v in probes):
            probes.append(dict(task="", trial="", dominant_step_output=sample, feedback_offset_s="",
                block=w["block"], channel=path[ch], input_step_uveq=float(step[ch,offset]*1e6),
                residual_step_uveq=float(residual*1e6), overlaps_early_envelope=False,
                overlaps_display_envelope=False, overlaps_epoch=False))
    return probes


def support_cases(cleaned_path, channels, blocks, held, named, records):
    """Describe local residual steps and their direct support in the adopted transform."""
    cleanup = np.load(cleaned_path, mmap_mode="r")
    half_widths = [len(w)//2 for w in morlet(FS,FREQS,n_cycles=7,zero_mean=True)]
    baseline = np.arange(-153,-102)
    roi_times = np.arange(128,257)
    by_key = {key(row):row for row in records}
    summaries, channel_rows = [], []
    radius = round(.05*FS)
    for event in held:
        if not event["trial"] or key(event) not in named or not event["overlaps_early_envelope"]:
            continue
        row = by_key[key(event)]
        sample = event["dominant_step_output"]
        feedback = int(row["output_feedback_sample"])
        rel = sample-feedback
        block = blocks[int(row["block"])-1]
        start = max(sample-radius, block["output_start"]+1)
        stop = min(sample+radius+1, block["output_stop"])
        assert start <= sample < stop
        steps = np.diff(cleanup[:64,start-1:stop],axis=1)*1e6
        at_step = steps[:,sample-start]
        peak_time = np.argmax(np.abs(steps),axis=1)
        for i,channel in enumerate(channels[:64]):
            channel_rows.append(dict(task=row["task"],trial=row["trial_number"],channel=channel,
                roi_channel=channel in ROI,step_at_center_uveq=float(at_step[i]),
                neighborhood_max_abs_step_uveq=float(abs(steps[i,peak_time[i]])),
                neighborhood_peak_feedback_offset_s=float((start+peak_time[i]-feedback)/FS)))
        freq_support = [
            dict(hz=float(f),half_samples=h,
                 baseline_points=int(np.sum(np.abs(baseline-rel)<=h)),
                 roi_points=int(np.sum(np.abs(roi_times-rel)<=h)))
            for f,h in zip(FREQS,half_widths)
        ]
        roi_indices = [channels.index(ch) for ch in ROI]
        roi_steps = np.abs(steps[roi_indices])
        summaries.append(dict(task=row["task"],trial=row["trial_number"],step_sample=sample,
            feedback_offset_s=rel/FS,held_step_channel=event["channel"],
            signed_step_reader_uveq=float(at_step[channels.index(event["channel"])]),
            roi_channel_largest_step_at_center_uveq=float(np.abs(at_step[roi_indices]).max()),
            roi_largest_local_step_uveq=float(roi_steps.max()),
            roi_largest_local_step_channel=ROI[int(np.argmax(roi_steps)//steps.shape[1])],
            local_window_offsets_samples=[start-sample,stop-1-sample],
            center_in_time_domain_mean_window=bool(-768<=rel<=-717),
            baseline_support_offsets_samples=[int(baseline[0])-max(half_widths),int(baseline[-1])+max(half_widths)],
            roi_support_offsets_samples=[int(roi_times[0])-max(half_widths),int(roi_times[-1])+max(half_widths)],
            wavelet_support_at_center_by_frequency=freq_support))
    return summaries, channel_rows


def recommendation(flags, named, episode, supported, late):
    if not supported:
        reason = ("The complete theta display through +2 s lacks same-block wavelet support." if late
                  else "The baseline or early theta ROI lacks same-block wavelet support.")
        return "technical_unavailable", reason
    reasons = [f for f in flags]
    if named:
        reasons.append("designated review case")
    if episode:
        reasons.append("dominant step in a reviewed recording interval overlaps this endpoint")
    if reasons:
        return "hold", "; ".join(reasons)
    return "recommend_include", "Support and screening pass. Recommend use within the validated theta scope."


def review(approval, attempt=None):
    cfg = read(approval)
    public, local = (ROOT/cfg[k] for k in ("public", "derivative"))
    if attempt is not None and (Path(attempt).name != attempt or not attempt.startswith("review-")):
        raise ValueError("Use a fresh review-* attempt directory name")
    out = public if attempt is None else public/attempt
    manifest = read(public/"validation.json")
    assert manifest["status"] == "technical_validation_passed_final_trial_use_pending"
    assert manifest["source_hashes"][approval.resolve().relative_to(ROOT).as_posix()]==digest(approval)
    names = ("endpoint_review_blinded.tsv", "endpoint_review_counts.tsv", "named_case_evidence.tsv",
             "held_step_evidence.tsv", "endpoint_review_validation.json",
             "support_case_summary.json", "support_case_channels.tsv")
    key_path = local/("endpoint_review_key.tsv" if attempt is None else f"{attempt}_key.tsv")
    if key_path.exists() or any((out/name).exists() for name in names):
        raise FileExistsError("Preserve existing review outputs")
    records = rows(public/"trial_qc_fmtheta.tsv")
    assert len(records)==len({key(r) for r in records})==560 and all(r["trial_excluded"]=="False" for r in records)
    assert digest(local/"analysis_cleaned.npy")==manifest["clean_validation"]["file_sha256"]
    settings = read(ROOT/cfg["fit"]/"settings.json")
    held = held_steps(manifest["channels"], ROOT/cfg["preparation"]/"analysis_input.npy",
                      local/"analysis_cleaned.npy",settings.get("held",[]), records,
                      manifest["wavelet_geometry"]["half_support_samples"])
    named = {key(r) for r in cfg.get("context_review", [])}
    studied = {key(r) for r in held if r["trial"]}
    assert named <= {key(r) for r in records}
    order=list(range(len(records)))
    random.Random(20261126).shuffle(order)
    masked, lookup = [], []
    for seq,i in enumerate(order,1):
        row = records[i]
        token = f"Q{seq:03d}"
        common = [name for name in (*SIGNAL,"edge","low_baseline") if row[name]=="True"]
        matching = [h for h in held if h["trial"] and key(h)==key(row)]
        early, early_reason = recommendation(common, key(row) in named,
            any(h["overlaps_early_envelope"] for h in matching),
            all(row[k]=="True" for k in ("epoch_in_block","baseline_support_in_block","roi_support_in_block")), False)
        late, late_reason = recommendation(common, key(row) in named,
            any(h["overlaps_display_envelope"] for h in matching), row["display_support_in_block"]=="True", True)
        late_supported = row["display_support_in_block"] == "True"
        review_group = "+".join(common) if common else "none"
        review_group += "|late_supported" if late_supported else "|late_support_missing"
        masked.append(dict(review_id=token, review_group=review_group, signal_flags=" ".join(common),
            amplitude_channels=row["amplitude_channels"], step_channels=row["step_channels"], hf_channels=row["hf_channels"],
            block_edge_clearance_samples=row["unused_edge_samples"], low_baseline_channel=row["min_z_baseline_channel"]
            if row["low_baseline"]=="True" else "",
            held_step_offset_s=" ".join(f'{h["feedback_offset_s"]:.4f}' for h in matching),
            early_fmtheta=early,early_reason=early_reason,late_tfr=late,late_reason=late_reason,
            pe_eeg="hold",pe_eeg_signal_review=early,
            pe_reason="The EEG recommendation is provisional. Participant model and rating predictors require separate validation.",
            final_decision="pending"))
        lookup.append(dict(review_id=token,epoch_index=row["epoch_index"],task=row["task"],
                           trial=row["trial_number"],feedback_output=row["output_feedback_sample"]))
    counts = [dict(endpoint=ep,**{status:sum(r[ep]==status for r in masked) for status in STATUSES})
              for ep in ENDPOINTS]
    context={key(r):r["context_minus_primary_db"] for r in rows(public/"context_sensitivity.tsv")}
    paired, full = {}, {}
    if cfg["remove"]:
        assessment_dir = ROOT/cfg["assessment"]
        paired = {key(r):r for r in rows(assessment_dir/"paired_trials.tsv")}
        full_path = assessment_dir.parents[1]/"temporary_effects/paired_trials.tsv"
        if full_path.is_file():
            full = {key(r):r for r in rows(full_path)}
    evidence=[]
    row_lookup={key(records[i]):masked[j] for j,i in enumerate(order)}
    for row in records:
        k = key(row)
        if k in named|studied or row["edge"]=="True":
            old = paired.get(k)
            transfer = dict(transfer_delta_db=0., log_baseline_change_db=0., log_roi_change_db=0.)
            if old:
                transfer = dict(transfer_delta_db=float(old["delta_db"]),
                    log_baseline_change_db=float(old["joint_mean_log_baseline"])-float(old["before_mean_log_baseline"]),
                    log_roi_change_db=float(old["joint_mean_log_roi"])-float(old["before_mean_log_roi"]))
            assessment = row_lookup[k]
            evidence.append(dict(task=k[0],trial=k[1],early_fmtheta=assessment["early_fmtheta"],late_tfr=assessment["late_tfr"],
                early_reason=assessment["early_reason"],late_reason=assessment["late_reason"],
                clearance_samples=row["unused_edge_samples"],context_delta_db=context.get(k,""),
                flags=assessment["signal_flags"],fitted_db=row["fmtheta_db"],
                initial_proposal_delta_db=(full[k]["delta_db"] if k in full else ""), **transfer))
    support, support_channels = support_cases(local/"analysis_cleaned.npy",manifest["channels"],manifest["blocks"],held,named,records)
    if attempt is not None:
        out.mkdir(exist_ok=False)
    masked.sort(key=lambda row: (row["review_group"], row["review_id"]))
    write_rows(out/"endpoint_review_blinded.tsv", masked)
    write_rows(key_path, lookup)
    write_rows(out/"endpoint_review_counts.tsv", counts)
    if evidence:
        write_rows(out/"named_case_evidence.tsv", evidence)
    if held:
        write_rows(out/"held_step_evidence.tsv",held)
    if support:
        write_json(out/"support_case_summary.json",dict(cases=support,
            interpretation="Direct wavelet support for one dominant step center. The local window is descriptive. Previous filtering and residual activity at neighboring samples can influence both endpoints.",
            channels_file="support_case_channels.tsv"))
        write_rows(out/"support_case_channels.tsv", support_channels)
    sensitivities={}
    d=np.array([float(r["fmtheta_db"]) for r in records])
    for k in ("baseline53_db", *(f"six_bin_phase_{i}_db" for i in range(3))):
        v=np.abs(np.array([float(r[k]) for r in records])-d)
        sensitivities[k]=dict(median_abs_db=float(np.median(v)),max_abs_db=float(v.max()))
    n=Counter()
    for k in ("any_review","signal_review","low_baseline","edge","fm_outlier"):
        n[k]=sum(r[k]=="True" for r in records)
    write_json(out/"endpoint_review_validation.json",dict(status="recommendations_ready_researcher_adjudication_pending",
        trial_count=len(records),preexisting_qc_flags=n,sensitivity=sensitivities,context_count=len(context),
        max_abs_context_db=max(abs(float(v)) for v in context.values()),endpoint_counts=counts,
        masked_fields_omitted=["task","trial","feedback valence","PE","FMtheta value","condition effects"],
        review_key_relative=key_path.relative_to(ROOT).as_posix(),
        review_group_order="Existing signal, edge and baseline flag combination plus late support; ties by shuffled review ID.",
        grouped_profile_counts=dict(Counter(row["review_group"] for row in masked)),
        reviewers_use_key_only_after_masked_review=True,
        targeted_support_cases=[dict(task=r["task"],trial=r["trial"]) for r in support],
        review_script_sha256=digest(Path(__file__)),
        derivative_sha256_verified=manifest["clean_validation"]["file_sha256"],
        technical_late_rule="Full planned theta display under same-block support. No late TFR was calculated.",
        prior_pilot_proxy_not_applied=True, final_trial_exclusions=[]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("approval", type=Path)
    parser.add_argument("--review-attempt", help="Preserve an incomplete review and retry in a fresh review-* directory.")
    args = parser.parse_args()
    review(args.approval.resolve(), args.review_attempt)

