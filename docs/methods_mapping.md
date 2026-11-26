# Methods-to-Implementation Mapping

Last reviewed: 2026-11-11. Project baseline: `c0138ad` (`feat: add single-participant EEG loading check`).

## Purpose and evidence status

This is a living methodological verification document for replication of Stolz, Pickering, and Mueller (2023). The initial source review and mapping are documented; provisional single-participant preparation, trial ICA and core FMtheta estimates are implemented and technically checked, while final scientific adoption and cohort inference remain pending. It connects paper locations and public source code to current project code, verification evidence, and unresolved decisions. Update the same rows as implementation and execution become available; do not replace unknown settings with library defaults without recording the deviation.

Evidence labels used below:

- **Paper:** explicitly stated in the main article; this is a replication target, not a verified property of every local record.
- **Metadata:** observed in local dataset metadata; declarations can contain errors.
- **Source:** observed by static inspection of the distributed MATLAB code; no MATLAB script was executed.
- **Executed:** an actual project check passed. The single-participant EEG loading results are historical evidence preserved in the [technical validation record](validation/initial_checks.md#single-participant-eeg-loading); neither the source review nor the documentation restructuring reran those checks.
- **Open:** unresolved interpretation, unavailable material, or a method not yet implemented/verified.

All dataset paths in this document are relative to the external `data_root`. All implementation paths are relative to the project root. Original data and distributed code remain read-only. No EEG signal, behavioral MAT array, saved fit, or EEG-event TSV was loaded during the paper/code source review. The subsequent documentation restructuring did not rerun research checks or modify analysis code or source data.

## Relationship to the research roadmap

The [research roadmap](../ROADMAP.md) owns the editable sequence, goals, completion criteria, and project-level status. Its [Methods review and mapping](../ROADMAP.md#3-methods-review-and-mapping) milestone covers the initial source review; this document remains active during behavioral linkage, EEG preprocessing, model validation, replication, and exploration.

Keep detailed source references, parameter choices, implementation paths, execution evidence, differences, and decision rationale here. Update the relevant B/M/E/S rows and O issue IDs when evidence changes, preserving the previous observation and explaining any resolution. A completed planning milestone does not resolve an open methodological issue. Record new checks only after execution; retain the historical verification dates and baseline commit above.

## Source register

| ID | Source and scope |
| --- | --- |
| P1 | Stolz, C., Pickering, A. D., & Mueller, E. M. (2023). *Psychophysiology, 60*(5), e14235. [DOI](https://doi.org/10.1111/psyp.14235); [publisher full text](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235). Methods sections 2.1-2.11, relevant Results, and footnotes inspected. The online-first date is December 2022; retain the 2023 volume citation. |
| P2 | [Goldsmiths institutional record](https://research.gold.ac.uk/id/eprint/33034/), which provides a published-version PDF with 20 numbered pages. Pages 6-7 were rendered and visually inspected to check equations and EEG methods; page numbers below refer to this version. No paper PDF is added to this repository. |
| P3 | Appendix S1, `psyp14235-sup-0001-AppendixS1.docx`, linked from P1. Retrieval from the publisher's download link and public direct URL returned HTTP 403. Contents and Tables S1-S7 remain unreviewed; references to them identify pending sources, not evidence inspected here. |
| D1 | [OpenNeuro ds004295, version 1.0.0](https://openneuro.org/datasets/ds004295/versions/1.0.0); [dataset DOI](https://doi.org/10.18112/openneuro.ds004295.v1.0.0). Local `dataset_description.json`, `README`, `participants.tsv`, `participants.json`, and `task-task_events.json` inspected. The OpenNeuro web page itself did not expose readable file content to the web tool. |
| D2 | `sub-s1/eeg/sub-s1_task-task_eeg.json` and `_channels.tsv`: inspected during the single-participant EEG loading check. The actual `.set`/`.fdt` loading result is preserved in the [technical validation record](validation/initial_checks.md#single-participant-eeg-loading). |
| C1 | `code/RevEx1_modelfit.m`: fitting driver; paths L24-34, settings L36-81, missing-response handling L83-88, optimizer calls L100 and L136, best negative objective storage L104 and L140. |
| C2 | `code/Q_learning.m`: parameter layout L21-25, initial values and punishment recoding L30-38, softmax/LLE L42-45, M1-M5 updates L48-145, negative LLE return L150. |
| C3 | `code/modeling_calculatePR.m`: fit loading L39-49; per-trial Q/PE generation L55-75. |
| C4 | `code/modeling_calcRSQ_AIC_BIC.m`: fixed trial count L28, free parameter counts L33-49, fit statistics L53-72, ranking L103-120. |
| C5 | `code/singleTrial_RegressionAnalyses.m`: required inputs and axes L45-109, ROI extraction L119-132, estimated-PE regression L139-261, self-report recoding L313-334 and regressions L403-525. These are examples using precomputed EEG power, not raw EEG preprocessing code. |

The paper's Data Availability Statement explicitly links **ds004295**. The local dataset DOI declares **v1.0.0** and its authors agree with P1. This establishes source correspondence at the publication/metadata level; it does not certify that every local file is identical to the published snapshot. No dataset-wide hash, download, or integrity validation was performed.

Local `dataset_description.json` declares the name "Reward gain and punishment avoidance reversal learning", a CC0 license, and BIDS version 1.1.1. These previously recorded metadata declarations are preserved here from README; they are not a BIDS validation result. No source material was re-inspected during this documentation reorganization.

## Participant reconciliation

P1 section 2.1 (PDF pp. 2-3) reports 26 recruited participants and a final sample of 23 after one technical exclusion and two punishment-task artifact exclusions. A read-only parse of `participants.tsv` found 26 rows with 26 unique IDs, three non-missing `Excluded` entries, and 23 rows without an exclusion entry.

| Participant | Local exclusion metadata | Correspondence / remaining limitation |
| --- | --- | --- |
| `sub-s5` | Technical EEG recording/saving issue; models not fit. `Comments` specifies 23 punishment trials not recorded and EEG-marker-derived feedback arrays. | Corresponds to the paper's single technical exclusion. Missing trials must not be fabricated or silently treated as normal trials. |
| `sub-s7` | Event-related muscle artifacts; models not fit. `Comments` notes acquisition at 512 Hz. | One of the two metadata artifact exclusions. Do not assume all dataset records were acquired at 1,024 Hz. |
| `sub-s9` | Event-related muscle artifacts; models not fit. | The other metadata artifact exclusion. |

The count and reason categories agree. The participant IDs come from metadata, not from an explicit ID list in the article. At the initial source review, a replication cohort and participant-ID-to-MAT-array-index map were not implemented. The bounded check below now supports sub-s1 correspondence in `RevEx1_behavioralData.mat`; the later [cohort inventory](#cohort-inventory-and-analysis-readiness) extends feedback correspondence to the available behavioral cells. A missing exclusion entry is not an independent EEG quality assessment. `sub-s1` was a technical loading example, not a scientifically validated inclusion decision.

Metadata problems retained without correction:

- All 26 rows have numeric values under `Gender` and `F`/`M` under `Age`, contrary to `participants.json`. A swapped-column export is a plausible interpretation, not an authorized data correction.
- `participants.json` describes `PUN_RTs` as reward-task RTs. It also calls win-stay/lose-shift values percentages, while the inspected example rows contain fractions. Check definitions and units before rescaling.
- Existing `*_PES`/`*_PCS` columns are not accepted as reproduced after-minus-before measures solely because of their names. Establish their derivation before comparing them with P1 Table 3.

### Single-participant behavioral-cell correspondence

**Executed on 2026-11-05**, after the initial source review, using [scripts/check_participant_mapping.py](../scripts/check_participant_mapping.py). Code revision before this work: `1718f3c` (`docs: map study methods and organize research documentation`); this baseline does not contain the new checker or prove that it was executed.

Inputs are `participants.tsv`, `sub-s1/eeg/sub-s1_task-task_events.tsv`, and only `REW_feedback`, `PUN_feedback`, `REW_rt`, and `PUN_rt` from `code/Data/RevEx1_behavioralData.mat`. The checker compares the complete ordered feedback sequence against every candidate cell, requires a unique match separately for each task and the same cell across tasks, then compares mean RTs with the selected participant's metadata. It does not assume that participant IDs follow MAT cell order.

The actual event spellings include `S 60/61` and `S 80/81`; the parser also accepts the dictionary's underscore notation without changing the source. Feedback is compared as negative=0 and positive=1, where PUN positive means successful avoidance. These are stored feedback codes, not the punishment model's -1/0 reinforcement values. The bounded checker requires 280 feedback markers per task inside a single ordered task-start/end pair; this is not a general practice-trial or missing-trial handling rule.

| Check | Observed result |
| --- | --- |
| Candidate cells | 23 in each of the four selected MAT variables |
| REW full-sequence match | 280/280; MATLAB cell 1 is the unique candidate |
| PUN full-sequence match | 280/280; MATLAB cell 1 is the unique candidate |
| Participant correspondence | sub-s1 -> MATLAB cell 1 (1-based), Python index 0 (0-based) |
| REW mean RT | MAT 714.803928571429; metadata 714.803928571400; absolute difference about 2.85e-11 |
| PUN mean RT | MAT 563.336785714286; metadata 563.336785714300; absolute difference about 1.43e-11 |

RTs are compared in their stored units without filtering, imputation, or conversion, using `rtol=0` and `atol=1e-9` to allow ten-decimal metadata serialization and floating-point rounding. This tolerance is not an allowed EEG timing discrepancy or a confirmation of physical RT units. Agreement corroborates the supplied arrays and summary metadata, which may share a source; it does not independently reconstruct RTs from stimulus onsets.

Run from the project root in Git Bash:

```bash
uv run --locked --no-sync python -B scripts/check_participant_mapping.py --participant sub-s1
```

This command passed with exit 0 using the existing environment; `--no-sync` avoids environment changes. Fourteen in-memory checks also passed: rejection of ambiguous/no candidate matches, different task candidates, RT mismatch/nonfinite values/length mismatch, invalid feedback values, inconsistent cell counts, missing task boundaries or feedback, feedback outside task boundaries, and unsupported markers; acceptance of underscore spellings and correctly reordered participant cells. These temporary checks used memory copies, wrote no fixtures, and are not a committed test suite. An unsupported participant (`sub-s2`) was rejected by the CLI with exit 2; its data were not opened.

**Scope:** this establishes evidence for the selected participant's behavioral cell only. No trial table, choice/expectation pairing, RT reconstruction, timing correction, cohort inclusion decision, model fit, or EEG processing was implemented. Correspondence in other MAT files, including bad-trial and saved-model arrays, is not established by this check. Prior read-only investigation identified extra pre-selection ratings and behavioral/EEG timing discrepancies (O11); this checker does not resolve or rerun those timing comparisons. Original inputs were read-only; no EEG signal file was opened.

### Additional behavioral-export correspondence

**Executed on 2026-11-09**, limited to sub-s1. The additional files `code/Data/RevEx1_ActionFeedbackData.mat` and `code/Data/RevEx1_FeedbackMarkerbased.mat` were inspected after the existing digital linkage and native-window checks. No other participant was identified or analyzed.

`RevEx1_ActionFeedbackData.mat` contains `REW_action`, `PUN_action`, `REW_feedback` and `PUN_feedback`; `RevEx1_FeedbackMarkerbased.mat` contains `REW_MarkerFeedback` and `PUN_MarkerFeedback`. Each variable is a 1x23 cell vector. Candidate cells were compared with the complete ordered sub-s1 feedback sequence independently in each file/task; their positions were not inherited from `RevEx1_behavioralData.mat`. Reading candidate sequences identifies the selected participant only, not a cohort crosswalk.

| File | Independent REW/PUN feedback match | Selected action comparison |
| --- | --- | --- |
| `RevEx1_behavioralData.mat` | Unique MATLAB cell 1 in both tasks; 280/280 feedback values per task | Both 280-element action vectors match the preserved trial table |
| `RevEx1_ActionFeedbackData.mat` | Unique MATLAB cell 1 in both tasks; 280/280 feedback values per task | 280/280 values per task agree with the behavioral file and trial table |
| `RevEx1_FeedbackMarkerbased.mat` | Unique MATLAB cell 1 in both tasks; 280/280 feedback values per task | No action variable in this file |

**Verification:** an in-memory check used standard-library CSV reading and the installed NumPy/SciPy. Trial numbers were checked against 1..280 for each task; every saved feedback reference was compared with its original event TSV row, marker and sample. Exact `numpy.array_equal` comparisons were used, without tolerance, sorting or recoding of arrays. Both tasks had to identify the same cell within each file. Reversing candidate-cell order moved the unique match to Python index 22; duplicate and absent candidates were rejected. Hashes of these three small MAT files were unchanged before/after the check. No derived table, fixture, standalone script or dataset-wide hash was created. This was not a rerun of the Pandas-based project CLI or its earlier test cases.

The following read-only Git Bash command reproduces the core cross-file comparisons from the project root; the additional in-memory candidate controls above were separate temporary checks:

```bash
.venv/Scripts/python.exe -B - <<'PY'
import csv
import json
from pathlib import Path
import numpy as np
from scipy.io import loadmat

project = Path.cwd()
root = Path(json.loads((project / "config.local.json").read_text())["data_root"])
if not root.is_absolute():
    root = project / root

def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))

def cells(mat, key):
    array = mat[key]
    assert array.dtype == object and array.shape == (1, 23), key
    return [np.asarray(value).ravel() for value in array.ravel(order="F")]

trials = read_rows(project / "data/derivatives/sub-s1/trials.tsv")
events = read_rows(root / "sub-s1/eeg/sub-s1_task-task_events.tsv")
for name, suffix in [("RevEx1_behavioralData.mat", "feedback"),
                     ("RevEx1_ActionFeedbackData.mat", "feedback"),
                     ("RevEx1_FeedbackMarkerbased.mat", "MarkerFeedback")]:
    mat = loadmat(root / "code/Data" / name)
    matched = []
    for task, negative in [("REW", 60), ("PUN", 80)]:
        rows = [row for row in trials if row["task"] == task]
        assert [int(row["trial_number"]) for row in rows] == list(range(1, 281))
        feedback = np.array([int(row["mat_feedback"]) for row in rows])
        for row, value in zip(rows, feedback):
            event = events[int(row["feedback_tsv_line"]) - 2]
            code = int(event["value"].replace("S", "").replace("_", "").strip())
            assert code == negative + value
            assert event["value"] == row["feedback_marker_raw"]
            assert int(event["sample"]) == int(row["feedback_sample"])
        candidates = [i for i, value in enumerate(cells(mat, task + "_" + suffix))
                      if np.array_equal(value, feedback)]
        assert len(candidates) == 1, (name, task, candidates)
        index = candidates[0]
        matched.append(index)
        if suffix == "feedback":
            actions = np.array([int(row["mat_action"]) for row in rows])
            assert np.array_equal(cells(mat, task + "_action")[index], actions)
        print(name, task, "MATLAB cell", index + 1, "feedback", len(feedback))
    assert matched[0] == matched[1]
PY
```

**Interpretation:** these two additional files corroborate the supplied values and their sub-s1 correspondence. They may share the same extraction source. Neither filename nor exact equality identifies a physical shape or establishes stable option coding, practice/missing-response handling, physical timing, or a scientifically usable model input. The inspected MATLAB analysis consumers load `RevEx1_behavioralData.mat`; the local source search did not find consumers or generation rules for the two auxiliary filenames. At this point, bad-trial and saved-model correspondence remained unresolved; the later [saved-artifact check](#saved-model-and-rejection-array-correspondence) narrows the M5 output claim. Other participants and O11-O13 remain unresolved.

### Saved-model and rejection-array correspondence

**Executed on 2026-11-09.** Scope: schema inspection of `code/Data/RevEx1_BadEEGTrials.mat`, `code/Saves/RevEx1_PR_M5.mat` and `code/Saves/RevEx1_fmcon_M5_decayAll.mat`, plus content-based identification of sub-s1 where possible. Standard CSV reading and NumPy/SciPy were used in memory; no models were fitted or replayed, no bad-trial list was applied, and no new derivative was written. Candidate comparisons identify sub-s1 only, not other participants.

| Artifact | Observed structure | Correspondence result and limitation |
| --- | --- | --- |
| `RevEx1_BadEEGTrials.mat` | `bad_trials_REW` and `bad_trials_PUN`, each 1x23 cells; no explicit participant IDs. | Unmapped first cells contain 62 REW indices (9..280) and 86 PUN indices (1..280), finite integer values with no duplicates. C5 L169-171/L222-224 uses these as MATLAB indices into EEG, PE and feedback arrays, supporting one-based indexing. Neither cell identity nor the original epoch-order/rejection provenance is established. Do not assign these lists to sub-s1 or exclude trials. |
| `RevEx1_PR_M5.mat` | Six 1x23 cell variables: `PR_REW_gen`, `PR_PUN_gen`, `Q_REW_gen`, `Q_PUN_gen`, `REW_Q`, `PUN_Q`; no explicit IDs. | Complete stored `Q_<task>_gen + PR_<task>_gen` sequences uniquely match sub-s1 feedback in cell 1 for each task. Selected chosen-Q/PE vectors have 280 entries; option-Q arrays are 2x280. This supports participant/trial correspondence of these stored outputs, not independently validated model estimates. |
| `RevEx1_fmcon_M5_decayAll.mat` | Six 1x23 parameter vectors (`REW/PUN_alpha`, `_beta_SM`, `_decay`) and `REW_LL`/`PUN_LL` of shape 23x5; no explicit IDs. | No row jointly matches sub-s1's six `participants.tsv` M5 parameters at the metadata serialization tolerance below. Its row-to-participant map is not established by the PR-file match or matching array counts. |

**Saved-output checks:** for each task, every candidate pair of stored chosen-Q and PE vectors was compared with the complete ordered feedback vector from the preserved sub-s1 trial table using `numpy.allclose(..., rtol=0, atol=1e-12)`. Only MATLAB cell 1 matched, and its maximum absolute `Q + PE - feedback` residual was exactly 0. Both tasks use the stored 0/1 feedback scale under this identity; comparison with `feedback - 1` failed. This is consistent with C3's context-1 replay, but does not validate fitting conventions or close O6.

For the matched cell, `option_Q[action - 1, trial_index]` agrees with stored chosen-Q on all 280 trials in each task at the same arithmetic tolerance. The matching option row is unique on 279 REW trials and 278 PUN trials. Both option values are equal on REW trial 1 and PUN trials 1/2; those positions cannot independently identify an action. Thus stored output is consistent with the supplied action indices wherever discriminable, but cannot establish actual shape identity or the correctness of the original action extraction. No Q update, model likelihood, parameter fitting or scientific regression was computed.

**New provenance discrepancy:** the first fit row is shown as an *unmapped candidate*, not an accepted sub-s1 fit. All six differences exceed `atol=5e-11, rtol=0`, the half-unit rounding allowance for the metadata's ten decimal places. No joint match exists among the 23 candidate rows; this is an identity check, not a model-selection or cohort-performance analysis.

| Parameter | sub-s1 metadata | Unmapped first fit row | Fit minus metadata |
| --- | --- | --- | --- |
| REW alpha | 0.8766024088 | 0.8764969362810944 | -0.000105472518906 |
| REW beta | 3.9013206899 | 3.901806956597281 | +0.000486266697281 |
| REW decay | 0.7485141226 | 0.7477483989605709 | -0.000765723639429 |
| PUN alpha | 0.6292154453 | 0.6292154236555562 | -2.16444437928e-08 |
| PUN beta | 4.8999159161 | 4.899916074411103 | +1.58311102894e-07 |
| PUN decay | 0.2190741023 | 0.2190739579209816 | -1.44379018407e-07 |

The comparison tolerance is a serialization diagnostic, not a scientific equivalence threshold. Different fit runs/versions, parameter exports or another provenance difference are possibilities, not established explanations. Preserve both sources separately; do not overwrite, round them into agreement or select a nearest row as an ID match. Resolve provenance or state the limits of the selected comparison target during model validation (O2/M3-M5).

### Runtime availability on 2026-11-09

The initial inspection could not start the project Python: `.venv/pyvenv.cfg` referenced a missing managed CPython 3.11.17 installation. `uv python list --only-installed` and `py -0p` reported only Python 3.13. The same 3.11.17 runtime was restored at the original uv installation directory so that the existing `.venv/Scripts/python.exe` could run. No project Python requirement, dependency lock, installed package version or virtual-environment configuration was changed. uv reported that an existing unmanaged global `python3.11.exe` wrapper could not be replaced; no force replacement was attempted.

The restored project interpreter reported Python 3.11.17. NumPy/SciPy imports and the bounded CSV/MAT checks above succeeded. Importing Pandas failed at `pandas._libs.tslibs.vectorized` with a Windows application-control-policy DLL error; no security setting was changed and the blocked DLL was not loaded by another route. Consequently, the existing Pandas-dependent linkage CLI was not successfully rerun during that initial attempt. Earlier successful executions remain historical observations, not evidence of current runtime availability. The root cause of the original runtime removal and the policy block was unverified; the following recheck records the later runtime state.


**Later recheck on 2026-11-09:** Pandas imported successfully and reported 3.1.1 without any package, environment or security-policy change in this work. The existing Git Bash `link_eeg_events.py --participant sub-s1` and `check_trial_timing.py --participant sub-s1 --check-feedback-windows` commands, using `uv run --locked --no-sync python -B`, both exited 0 without writes. The former rechecked the digital links; the latter reproduced the interval/clock/duration discrepancies and zero native-window geometry flags recorded above. Signal quality and physical timing remain unvalidated. No earlier negative fixtures were rerun.

The enabled Code Integrity Operational log reported 1,347 records. Queries bounded to 2,000 entries found no retained XML/message mentioning this project, Pandas or `vectorized`. `CiTool.exe -lp -json` returned `OperationResult=-2147024891` (access denied), so the enforcing policy was not identified. The historical policy-block error is recorded, but neither Smart App Control specifically nor a package defect is established. Current import/CLI success does not prove the underlying cause has been repaired.

**Prepublication recheck on 2026-11-11:** `import pandas` failed while importing `_cyutility` with the Windows application-control-policy DLL message, both inside and outside the execution sandbox. This recurrence does not invalidate the dated successes above, but current Pandas-dependent linkage replay is not verified. The enforcing policy and root cause remain unidentified. NumPy/SciPy/MNE/Matplotlib imports, ten Stage 5 module imports, data-path and bounded EEG loading checks, and `prepare_eeg_branches.py --verify` passed. `uv --offline --no-cache lock --check` passed outside the sandbox after an in-sandbox temporary-cache access error. No package synchronization, reinstall, security-policy change or research-method change was performed.

If the failure recurs, capture the exact file, timestamp and correlated Code Integrity 3077/3089 records, then have the authorized device-policy owner assess that file and policy or the package publisher's supported artifact. This follows [Microsoft's App Control troubleshooting guidance](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/appcontrol-debugging-and-troubleshooting). Do not disable policy, relocate binaries to evade checks or change research inputs/methods. No exclusion, reinstall, policy modification or permanent workaround was applied in this recheck.

### Single-participant event-triple reconstruction

**Executed on 2026-11-05**, after the participant-cell check, using the same script with an explicit option:

```bash
uv run --locked --no-sync python -B scripts/check_participant_mapping.py --participant sub-s1 --check-trials
```

The participant-cell check runs first. Within each non-overlapping task-start/end interval, a candidate trial begins at a selection marker and ends at its feedback marker, with exactly one intervening expectation marker. This operational definition reconstructs event structure; it does not independently establish stimulus onset, shape identity, practice handling, or behavioral-array trial correspondence. No expected extra-event count is hardcoded.

The parser preserves TSV file order and rejects nonfinite, negative, or non-increasing onsets/sample positions and fractional samples; it does not sort, resample, or convert clocks. Pauses must be balanced, occur outside pending trials, and contain no task-response events. Repeated selections, multiple in-trial expectations, missing required events, wrong-task/unknown markers, overlapping tasks, and events outside task intervals cause failure with no attempted repair. Expectations outside selection-feedback intervals are retained and explicitly reported as unmatched, rather than silently assigned or removed.

| Accounting category | REW | PUN | Total |
| --- | --- | --- | --- |
| Complete selection-expectation-feedback triples | 280 | 280 | 560 |
| Source events in those triples | 840 | 840 | 1,680 |
| Unmatched expectation events | 3 | 3 | 6 |
| Task boundaries | 2 | 2 | 4 |
| Pause boundaries | 4 | 10 | 14 |
| All source events | 849 | 855 | 1,704 |

Every source row belongs to exactly one category. The six unmatched expectations retain these locations in `sub-s1/eeg/sub-s1_task-task_events.tsv`; line numbers are 1-based and include the header:

| Task | TSV line | Raw marker | Onset (stored seconds) | Sample |
| --- | --- | --- | --- | --- |
| REW | 321 | `S 54` | 908.1552734375 | 929951 |
| REW | 649 | `S 54` | 1819.1083984375 | 1862767 |
| REW | 817 | `S 56` | 2282.197265625 | 2336970 |
| PUN | 1200 | `S 76` | 3297.0107421875 | 3376139 |
| PUN | 1338 | `S 74` | 3657.59765625 | 3745380 |
| PUN | 1550 | `S 76` | 4204.9189453125 | 4305837 |

The Git Bash command passed with exit 0 and reported the unmatched events as unresolved. Eighteen in-memory checks passed, covering real-data counts and exact unmatched positions, input immutability/accounting, missing/duplicate/out-of-order trial events, overlapping tasks, invalid pauses, wrong-task/unknown markers, nonfinite/non-increasing timing fields, fractional samples, events outside tasks, and acceptance of a sequence without extra expectations. A fractional-sample test initially failed during fixture construction because Pandas rejected a float in an integer column; explicitly converting that memory-only fixture to float allowed the intended rejection check to pass. The default participant-only CLI also passed without running trial reconstruction. These checks wrote no fixture files and are not a committed test suite.

**Limits:** only event row positions are grouped in memory and a diagnostic summary is printed. No joined behavioral trial table or derived file was created. Onset/sample order checks do not validate clock alignment, physical timing, or recording continuity. Expectation-to-MAT alignment and action identities are not checked by this option; the six extra ratings and prior interval discrepancies remain open (O11). Original data, dependencies, and the execution environment were unchanged; no EEG signals were read. The subsequent [trial-table implementation](#provisional-single-participant-trial-tables) preserves those source values and unmatched events.

### Provisional single-participant trial tables

**Executed on 2026-11-05**, using [scripts/build_trial_table.py](../scripts/build_trial_table.py), which reuses the participant matching and event reconstruction functions. The earlier participant-only and event-only records above describe their own narrower execution scopes; this work adds an ordered behavioral/event join.

The builder identifies the behavioral cell again, checks array lengths and participant-cell counts, and requires both feedback and expectation sequences to match the reconstructed event triples exactly. It joins by within-task order only after those checks. Action codes must remain within the inspected 1/2 representation and expectation codes within 3-6; unexpected/missing values cause failure rather than deletion or recoding. The matched feedback/expectation sequences support the join but do not independently establish the semantic identity of every action or the provenance of the original behavioral extraction.

| Output under the project root | Executed result |
| --- | --- |
| `data/derivatives/sub-s1/trials.tsv` | 560 rows, 36 columns; 280 rows per task, unique participant/task/trial keys |
| `data/derivatives/sub-s1/non_trial_events.tsv` | 24 rows, 10 columns; six unmatched expectations and 18 task/pause markers, without trial assignments |
| Feedback agreement | 280/280 per task, against the matched MAT cell |
| Expectation agreement | 280/280 per task, comparing event codes minus the task offset (50/70) with MAT codes 3-6 |
| Event coverage | All 1,704 source TSV rows represented exactly once across the trial event references and non-trial table |

These are local intermediate derivatives, excluded by the existing `/data/derivatives/` Git rule. They are not scientific result tables, a new BIDS dataset, or analysis-ready model/EEG inputs. No original files were changed, and no array from another MAT file was joined.

Column definitions and provenance:

| Columns | Meaning and limitations |
| --- | --- |
| `participant_id`, `task`, `task_order`, `trial_number` | Participant/task key; task order observed from event boundaries; 1-based reconstructed trial order within task. `trial_number` is assigned by reconstruction, not read from a source trial-ID field. |
| `mat_cell_number_1based`, `mat_cell_index_0based`, `mat_trial_number_1based`, `mat_trial_index_0based` | Explicit MATLAB/Python participant and within-task element positions; cell correspondence is revalidated on every run. |
| `behavioral_source`, `event_source` | Original file paths relative to configured `data_root`; no machine-specific absolute paths in outputs. |
| `mat_action`, `mat_expect`, `mat_feedback`, `mat_rt`, `mat_responseFB_interval` | Unchanged numeric elements from the corresponding `<task>_<suffix>` variable in `RevEx1_behavioralData.mat`. RT and interval units are retained as stored, without correction or normalization. `mat_action` is kept separate from left/right and is not assigned a physical shape identity. |
| `selection_side`, `expectation_level` | Dictionary-derived left/right and 0-3 rating labels; preserve raw markers and MAT codes alongside them. No normalized expectation or prediction error is calculated. |
| `feedback_event_binary`, `feedback_valence`, `feedback_consequence` | Dictionary-derived context-specific labels. PUN 1 means successful noise avoidance; PUN 0 means noise delivery. These describe marker meanings, not independently verified stimulus delivery or chosen model reinforcement coding. |
| `selection_*`, `expectation_*`, `feedback_*` source fields | `tsv_line` is 1-based including the header; `marker_raw`, `onset_s`, `sample`, and `duration_raw` preserve source values. `duration_raw` is not accepted as physical stimulus duration. No time-axis correction or resampling occurs. |
| `linkage_status` | `sequence_matched_timing_unverified` for every row; no usable-trial or scientific inclusion decision is implied. |
| Non-trial table fields | Participant/task/order, relative event source, role, and the same raw event fields. Roles distinguish `unmatched_expectation`, task boundaries, and pause boundaries. No trial number is assigned to these events. |

Run from the project root in Git Bash; the default validates in memory without writing:

```bash
uv run --locked --no-sync python -B scripts/build_trial_table.py --participant sub-s1
```

The following command created the two files after successful checks:

```bash
uv run --locked --no-sync python -B scripts/build_trial_table.py --participant sub-s1 --write
```

`--write` refuses to overwrite either existing target. Outputs must resolve inside the project and outside `data_root`; the checker never writes to source paths. A validation-only rerun succeeds with existing outputs, but does not independently verify those saved files.

**Verification performed:** all ten selected MAT vectors and every exported event value were compared with their inputs, including unmatched-event positions and task-specific feedback meanings. Input memory remained unchanged. Both TSVs were reread and compared exactly to the in-memory tables. In-memory failure checks rejected an expectation mismatch using an otherwise valid code, a shortened action array, action=0, a nonfinite stored interval, and an inconsistent expectation-cell count. Reordering participant cells preserved the correct joined values and changed the reported indices accordingly. Source/output overlap was rejected before writing. A repeated `--write` returned exit 1, leaving both existing files byte-for-byte unchanged; validation-only rerunning returned exit 0 without altering them. These were temporary checks, not a committed test suite. The deprecated Pandas `float_precision` option was removed after its warning; default event parsing was checked against independent CSV/float parsing without loss of source values.

**Remaining limits:** extra-rating meaning, action/shape identity, clock alignment, physical units/durations, original extraction rules and recording discontinuities remain unresolved. Original `mat_responseFB_interval` values are preserved, including the previously identified discrepant trials; no timing comparison or correction was added here. Other participant/file correspondence, EEG exclusions, model fitting and EEG processing are outside this work unit. The subsequent [timing audit](#single-participant-timing-audit) records discrepancies while preserving these source fields.

### Single-participant timing audit

**Executed on 2026-11-05**, using [scripts/check_trial_timing.py](../scripts/check_trial_timing.py). The audit first rebuilds the provisional tables from source and requires the saved `trials.tsv` and `non_trial_events.tsv` to match exactly. It then reads selected variables from `RevEx1_tInterval_Select_Feedback.mat` and EEGLAB event metadata, and uses `mne.read_annotations` on the `.set` file. No `.fdt` signal samples are read, and neither existing table is modified.

Run from the project root in Git Bash:

```bash
uv run --locked --no-sync python -B scripts/check_trial_timing.py --participant sub-s1
```

Adding `--write` created `data/derivatives/sub-s1/timing_trials.tsv` (560 rows, 21 columns) and `timing_segments.tsv` (9 rows, 16 columns). These local diagnostics use the existing derivative Git exclusion. Existing targets are never overwritten. Exit 0 means the diagnostic audit completed, explicitly **with unresolved discrepancies**; it does not certify that timing is suitable for analysis.

**Observed conventions and correspondence:**

- All 1,704 event labels/order agree between TSV, SET, and imported MNE annotations. At 1,024 Hz, `SET latency - 1 = TSV sample` exactly, and both TSV and MNE onsets equal `sample / sfreq` within a 1e-12-second arithmetic comparison tolerance. Samples lie within the recording. This checks digital representations for sub-s1, not physical stimulus latency.
- The timing MAT cell is identified independently of the behavioral-file index: each task's complete RT and response-feedback interval vectors uniquely match cell 1, and both tasks identify the same cell. This is correspondence evidence from supplied arrays, not an embedded participant-ID declaration. Other cells/files are not mapped.
- For all 560 trials, `(feedbacktime - response) / 10` reproduces the stored interval within a 1e-9 stored-unit arithmetic tolerance. Raw timestamp arrays are strictly increasing within each task.
- **Conditional unit interpretation:** comparisons below treat stored intervals as milliseconds and timestamps as 0.1 ms ticks. This interpretation is supported by numerical agreement with EEG intervals but remains unconfirmed by acquisition/export metadata. Every offset/residual is conditional on that interpretation; no physical unit correction is written to source or provisional tables.

The trial audit retains raw response/feedback timestamps, timing-file cell/trial indices and source path, EEG intervals, all interval residuals, and response/feedback clock offsets. Positive residual means EEG interval exceeds the stored interval interpreted as ms. Rows with an immediately preceding unmatched expectation are identified by original TSV line, not by a chosen discrepancy threshold. The alternative extra-rating-to-feedback interval is reported as evidence only; it does not replace the selection-to-feedback interval.

| Task | Trial (1-based) | EEG selection-feedback minus stored interval (ms, conditional units) | Extra-rating-feedback minus stored interval (ms, conditional units) |
| --- | --- | --- | --- |
| REW | 107 | -1405.164063 | 0.109375 |
| REW | 216 | -1296.940625 | -0.065625 |
| REW | 271 | -1019.200000 | 0.331250 |
| PUN | 117 | -514.376563 | -0.704688 |
| PUN | 162 | -992.950000 | 0.214063 |
| PUN | 231 | -481.348437 | 0.096875 |

For the remaining 277 trials per task, maximum absolute residuals are 1.065625 ms (REW) and 0.918750 ms (PUN). These are descriptive bounds, not approved exclusion or timing-acceptance thresholds. The six discrepancies support the inference that stored timing may start at a different button event on those trials; the original extraction mechanism and a justified correction remain unknown.

**Clock discontinuities:** segments are defined by observed task starts and pause ends, without change-point thresholds or fitted clock correction. Under the conditional tick interpretation, feedback clock offset (`EEG onset - behavioral timestamp`) changes across boundaries as follows:

| Task | Segment trial range | Offset step from previous segment's last feedback (seconds) |
| --- | --- | --- |
| REW | 1-218 | n/a |
| REW | 219-271 | -24.000994 |
| REW | 272-280 | -23.001311 |
| PUN | 1-117 | -226.008583 (task transition) |
| PUN | 118-162 | -19.000552 |
| PUN | 163-201 | -19.000489 |
| PUN | 202-231 | -15.001631 |
| PUN | 232-277 | -21.000711 |
| PUN | 278-280 | -21.000181 |

Each segment has one `Start Epoch` entry in SET `urevent` between the preceding segment's last feedback (or recording start) and its first selection. The segment table preserves those zero-based sample positions and each segment's first/last/min/max feedback offsets. Offsets also vary within segments: the first REW segment spans about 64.3 ms. A single global offset is therefore unsupported; even segment-wise constant offsets are not validated corrections. Paused acquisition, removed intervals, clock differences, or other export behavior remain possible explanations, not established causes.

**Duration discrepancy (O12):** all TSV durations are 1.0 under the dictionary's seconds declaration; all SET raw event durations are 1. MNE imports these as `1 / 1024 = 0.0009765625` seconds, so all 1,704 durations disagree with TSV. This confirms an interpretation discrepancy, not actual stimulus duration or proof that either source is physically correct. No automatic conversion or duration-based epoch definition was adopted.

**Verification performed:** the actual audit and Git Bash export succeeded with the above unresolved findings. Temporary memory checks verified all trial arithmetic and source timestamp values, six extra-rating cases, nine segments and original `urevent` references. Off-by-one SET latency, MNE-onset mismatch, incorrect sample rate, ambiguous timing-cell matches, altered timestamp arithmetic, and timestamp length mismatches were rejected. Reordered timing-file cells were correctly matched independently of the behavioral-file index. A stale saved-table fixture was rejected before writing. TSV read-back agreed within `rtol=1e-14, atol=1e-12` for floating-point diagnostics, with nonnumeric fields preserved; these are serialization checks, not scientific timing tolerances. Repeated `--write` returned exit 1 and left diagnostic files unchanged. Both prior trial/event tables remained byte-for-byte unchanged during export. No committed test suite or new dependency was added.

The audit completes this bounded implementation unit, not all linkage validation. Action identity, extra-button meaning, original RT/interval extraction, physical timing/units, discontinuity handling, and cohort inclusion remain unresolved. The following review records supported linkage claims; current use restrictions are maintained under [analysis-specific prerequisites](#analysis-specific-prerequisites).

### Native feedback-window geometry

**Executed on 2026-11-06**, using the new `--check-feedback-windows` option in [scripts/check_trial_timing.py](../scripts/check_trial_timing.py), function `feedback_window_geometry`. This closes a bounded coordinate check identified in the analysis prerequisites; it does not create epochs or establish scientific inclusion.

[P1 section 2.8](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235), rechecked for this work, specifies feedback-relative epochs from -1.5 to +3 seconds. The diagnostic evaluates that published interval on the existing native 1,024 Hz coordinates: first sample = feedback sample - 1,536; last sample = feedback sample + 3,072. Inclusive endpoints yield 4,609 sample positions. This is an explicit diagnostic endpoint convention, not a choice of downstream MNE epoch/resampling implementation; the paper's processed EEG was downsampled. No epoch duration is derived from the conflicting event-duration fields, and no MAT clock conversion is used.

```bash
uv run --locked --no-sync python -B scripts/check_trial_timing.py --participant sub-s1 --check-feedback-windows
```

The existing source rebuild, saved trial/non-trial table comparisons, timing-cell matching and TSV/SET/MNE checks run first. The added calculation checks recording limits, the corresponding task start/end markers, intersection with each paired pause interval, and point overlap with original `Start Epoch` or `boundary` urevents. Intersections include endpoints. Original marker positions retain fractional coordinates if present; noninteger proposed window endpoints fail rather than selecting a rounding policy. Diagnostic marker selection does not establish that these are all physical discontinuities. `--check-feedback-windows` and `--write` are mutually exclusive, so this mode cannot export or replace diagnostic tables.

| Coordinate check | Observed result |
| --- | --- |
| Feedback windows inspected | 560; 280 per task |
| Outside recording sample range | 0 |
| Outside corresponding task markers | 0 |
| Intersection with marked pause intervals | 0 |
| Intersection with inspected original boundary markers | 0 |
| Smallest recording-edge margins | 22,517 samples before the earliest window start; 559 samples after the latest window end |

Original boundary references inspected (1-based urevent number -> zero-based sample) were `boundary` 1 -> 0 and `Start Epoch` 2 -> 0, 669 -> 1896448, 834 -> 2343936, 865 -> 2418688, 1223 -> 3382272, 1364 -> 3753984, 1486 -> 4072448, 1582 -> 4313088, 1725 -> 4677632. They are source references, not newly inferred cut points. The existing event-link table preserves the corresponding original records.

**Verification:** actual Git Bash execution passed. An independent vectorized calculation from the saved trial/control coordinates and selected SET metadata agreed for all windows. Memory fixtures checked exact recording endpoints, out-of-recording/task flags, inclusive pause/marker contacts, fractional original boundary positions, just-outside marker positions and input immutability. Nine negative cases rejected unselected endpoint rounding, fractional recording length, nonfinite/fractional feedback centers, duplicate trial keys, missing task boundaries, unclosed/unmatched pauses and out-of-range boundary candidates. The original timing CLI and original-event linkage CLI still passed; combining window-check and write options exited 2 before reading or writing data. These are executed temporary checks, not a committed test suite.

**Use limitation:** zero geometry flags supports only the tested native-coordinate interval and listed markers. Signal continuity, unmarked cuts, artifact quality, physical cue latency, filtering/wavelet padding and post-crop/resampling coordinates remain unverified. In particular, the recorded edge margins are not a guarantee of sufficient padding. No EEG signal samples, epochs, trial exclusions, timing corrections, model fits or cohort expansion were performed. Existing derivative tables and source data were unchanged. O11-O13 remain open; the model's action/interval questions are independent of this coordinate result.

## Linkage evidence and analysis readiness

**Review date: 2026-11-05.** This synthesis closes the bounded sub-s1 implementation/review work unit. It does not complete the broader [behavioral-data / EEG-event linkage milestone](../ROADMAP.md#4-behavioral-data-and-eeg-event-linkage) or authorize preprocessing, model fitting, exclusions, or cohort expansion. The detailed observations, source references, baseline revisions, and unresolved issues above remain the evidence record.

The review supported source tracing and diagnostic inspection. Detailed participant, trial and timing evidence remains in the execution sections above. Current restrictions for [action/response semantics](#action-practice-and-response-semantics), [timing uses](#timing-information-and-permitted-uses) and [downstream analyses](#prerequisites-by-downstream-analysis) consolidate the former readiness table without changing its conclusions.

**Observed versus inferred:** sequence agreement, event counts, digital coordinate agreement, and the reported numerical discrepancies are observations from the earlier executed checks. A different button event contributing to stored intervals, paused/edited acquisition, clock differences, and an export-unit problem are plausible explanations; their causes are not confirmed. Agreement across files potentially derived from the same source is corroboration, not independent ground truth.

**Decisions retained:** all 560 provisional trials and all non-trial events remain in the local artifacts. No unmatched rating is reassigned, no interval/duration is overwritten, and no participant/trial is declared scientifically usable or excluded. The other 554 trials' small interval residuals are not a quality certificate. `sequence_matched_timing_unverified` remains unchanged: the audit was executed, but physical timing and corrections are unresolved. Numerical equality tolerances in the scripts are implementation/serialization checks, not analytical acceptance thresholds. The bounded scripts support sub-s1 and fail on unsupported structures; they are not a general cohort pipeline. The previously run failure checks are documented, but there is no committed automated test suite.

**Review verification:** the four existing derivative TSVs were read without reopening original dataset files or rerunning the participant, table-builder, timing, or EEG-loading commands. Their recorded dimensions were confirmed (560x36, 24x10, 560x21, 9x16). Trial keys agree between the trial and timing tables, trial keys are unique, event references cover TSV lines 2-1705 exactly once, the six unmatched source lines agree across tables, and the provisional status is retained. This is an artifact-consistency review, not a fresh source-data or signal-quality validation. No source correction or new scientific computation was performed.

**Subsequent work:** the [local source follow-up](#original-event-linkage-and-source-follow-up) and [public provenance search](#public-provenance-search-and-linkage-completion-review) below investigated the proposed extraction questions. Current pending decisions are listed under [analysis-specific prerequisites](#analysis-specific-prerequisites).

## Original-event linkage and source follow-up

**Executed and reviewed on 2026-11-06.** The existing, uncommitted [scripts/link_eeg_events.py](../scripts/link_eeg_events.py) was present before this work and was inspected and used without modification. Its pre-existing contents are not attributed to this investigation. It rebuilds and compares the four earlier tables before linking records; it does not fit models or read `.fdt` signal samples.

```bash
uv run --locked --no-sync python -B scripts/link_eeg_events.py --participant sub-s1
```

The same command with `--write` created two new local derivatives, using exclusive creation and the existing `/data/derivatives/` Git exclusion:

| File under `data/derivatives/sub-s1/` | Result and scope |
| --- | --- |
| `linked_trials.tsv` | 560 rows, 58 columns. Preserves the earlier trial columns and adds SET/MNE indices, original `urevent` indices/markers, imported durations, clock-segment IDs, six unresolved extra-rating flags and observed feedback-code runs. |
| `eeg_event_links.tsv` | 1,737 rows, 19 columns. Preserves every original `urevent`, including 1,704 unique current-event links and 33 entries without a current-event counterpart. |

For each current SET event, its original `urevent` pointer must be an in-range integer, unique, and point to the same latency. All 1,680 trial-event references and the 24 non-trial references are accounted for. The 33 other original entries comprise nine `Start Epoch`, nine `S126`, nine `S  9`, two `S  8`, and one each of `boundary`, `CMS in range`, `ActiveTwo MK2`, and `Speed Mode 4`. They are preserved without assigning trial identities; their absence from the current event list is not evidence for 33 missing trials.

`record_link_status=digital_event_references_verified` describes referential consistency only. `analysis_readiness=pending_methodological_decisions` and the earlier `linkage_status=sequence_matched_timing_unverified` remain distinct and unchanged in meaning. Physical timing, action identity and analytical inclusion are not established by these pointers.

**Observed original-code patterns:**

| Task | Original feedback-code pairs in order | First trial of each new code-pair run |
| --- | --- | --- |
| REW | 11/12, 13/14, 15/16, 17/18 | 83, 151, 226 |
| PUN | 19/20, 21/22, 23/24, 25/26 | 87, 161, 224 |

The run transitions agree with the after-trial reversal schedules for the first and second tasks in [P1 section 2.5](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235), rechecked on this date. Odd/even codes agree with stored positive/negative feedback for all 560 trials. The existing script explicitly checks these sub-s1 patterns against the paper schedule and rejects deviations; it does not alter events to make them agree. These are observed code runs, not independently reconstructed reward contingencies or a recovered experimental marker dictionary.

Original selection codes `S  1` and `S  2` correspond exactly to current left/right markers in both tasks. MAT action=1/2 agrees with left=1/right=2 on only 138/280 REW and 141/280 PUN trials. Every original feedback code occurs with both MAT action values. Thus neither equating action with button side nor assigning a unique shape from a feedback code is supported. Stable option identity remains unresolved even though the paper describes shape-based Q values.

**Source availability and time units:** the scoped local inventory covered `code/` (five MATLAB analysis files and their data/saved arrays), the `stimuli/` filenames (21 images and one audio file), the event dictionary, and selected sub-s1 SET history/comment/event-description fields. No original behavioral-array extraction script, Presentation task/log file, or event-recoding implementation was found in those inspected locations. The MATLAB driver loads precomputed arrays; `Q_learning.m` consumes action indices and uses `alpha * (lambda / t(i))` for the Time candidate. SET history contains checks/UI operations but no recoverable action/marker conversion rule. This is a scoped availability finding, not a claim that such material never existed.

[P1 section 2.6.3](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235) explicitly states that the Time model's action-feedback interval is in milliseconds. This strengthens the intended ms interpretation used in the timing audit. It does not certify which button event generated each exported interval or establish the absolute timestamps' 0.1 ms tick provenance. The six interval discrepancies, clock differences and duration conflict remain unresolved. The publisher Appendix S1 download was retried on 2026-11-06 and again returned HTTP 403; the inspected Goldsmiths record lists the main PDF but no separate supplement. Appendix contents remain unreviewed.

**Verification:** actual Git Bash validation/export passed. Memory checks rejected out-of-range/fractional/duplicate original-event pointers, current/original latency disagreement, duplicate trial references, reordered timing keys, and an unexpected feedback-code transition. Both new TSVs were read back and compared exactly to their in-memory representations. A repeated export returned exit 1 and left the outputs unchanged. All pre-existing scripts, the four earlier derivative tables, lock/configuration files checked during this work remained unchanged. No source data were edited and no EEG epochs, exclusions, clock/duration corrections, fitted models, or cohort expansion were performed.

**Interpretation:** digital record linkage for sub-s1 is now explicit through TSV, SET, `urevent` and MNE references. The original action/response extraction and marker semantics still need source evidence (O13). Further guessing from code patterns would not independently validate the model inputs. Recovering that evidence or deciding a documented, narrower replication scope is pending; no methodological substitution is chosen here.

## Public provenance search and linkage completion review

**Executed on 2026-11-06**, following the local source review. The public [OpenNeuro GitHub mirror](https://github.com/OpenNeuroDatasets/ds004295) was inspected read-only through the GitHub REST API. Its only returned tag, `1.0.0`, points to dataset commit `c7c5d3a164425af3e65cc908ef0d41f01725984c`; this is a source snapshot identifier, not a project implementation or validation commit.

The [tagged code directory](https://github.com/OpenNeuroDatasets/ds004295/tree/1.0.0/code), its Data/Saves listings, and the stimuli listing add no extraction/task/recode source to the previously inspected local inventory. The default-branch history returned 16 commits, including ten touching `code/`. Changed-file metadata for all ten was inspected, including both pages (100 + 78 entries) of initial upload `d14f135e4afb9a4291e93d145c2b55be80b3a9d7`. The five MATLAB analysis files were added and later modified; the identified deletion at `7520015333675d9eb54073a1af00ca6be15cc1dc` concerns `code/Data/sdfsdf.txt`, not an extraction script. No historical extraction or recoding implementation was identified in those code-path change lists. Historical MATLAB bodies, annex payloads, and EEG recordings were not downloaded. This search does not establish absence from private archives or other repositories, nor local-file identity with the snapshot.

Targeted public searches for the dataset, original study, and Appendix filename did not locate an additional accessible extraction source or supplement copy. The earlier publisher HTTP 403 remains the recorded supplement-access result; Appendix S1 was not reviewed. No author was contacted. Local root metadata, the event dictionary and the beginning of `Q_learning.m` were reread: they define feedback consequences and consume action indices, but do not explain how stable options were extracted from randomized button positions.

**Executed recheck:** the existing `link_eeg_events.py --participant sub-s1` command shown above was rerun in Git Bash with `uv run --locked --no-sync python -B`, without `--write`. It passed for 560 trials, 1,704 current events and 1,737 original events, retained six unresolved preselection-extra flags, and wrote no outputs. This recheck does not rerun the earlier negative fixtures or certify physical timing, option identity, or scientific validity. Scripts, all six existing derivative TSVs, README, dependency files and ignore rules were checked for byte preservation around this work. Original data were read-only; no signal processing, model fitting or new cohort linkage was performed.

**Interpretation:** the search did not resolve O2 or O11-O13. The [action/practice review](#action-practice-and-response-semantics), [timing-use assessment](#timing-information-and-permitted-uses) and [downstream prerequisites](#prerequisites-by-downstream-analysis) retain the implications and conditional requirements. No substitute semantics, correction, rejection rule or narrower scientific target was selected.


## Analysis-specific prerequisites

**Documentation and source review, 2026-11-06.** This review reread the existing linkage scripts, preserved non-trial table, event dictionary, C1/C2/C5 source excerpts and P1 sections 2.5-2.6. It did not rerun linkage checks, load EEG signals, construct epochs or fit models. Earlier executed results remain historical evidence. The criteria below distinguish record consistency from scientific use; no unresolved issue is closed by this documentation change.

### Four-domain verification status

**Reviewed on 2026-11-09.** Status applies to each stated claim: **Confirmed** means the cited bounded check or explicit source supports it; **Partially confirmed** means some correspondence is supported but the required meaning/provenance is incomplete; **Unconfirmed** means evidence is insufficient for the proposed use. These labels do not grant scientific inclusion or approve a processing choice.

| Domain / claim | Status | Evidence and analysis impact |
| --- | --- | --- |
| Action: consistency across supplied arrays and saved M5 option rows | Partially confirmed | [Behavioral exports](#additional-behavioral-export-correspondence) and [stored Q/PE correspondence](#saved-model-and-rejection-array-correspondence) agree with the exported indices. Physical option identity and extraction provenance remain unconfirmed; Q-learning and choice-based adjustment measures remain conditional (O13). |
| Practice versus main-task sequence | Partially confirmed | P1 section 2.5 was rechecked: practice uses letters, while the exported main-length sequences and code transitions agree with the paper. Their upstream separation/removal rule is unconfirmed; do not delete initial exported trials or reset learning without a justified interpretation. |
| Missing responses and extra-rating meaning | Unconfirmed | C1 L83-88 describes zero-coded missing/slow actions, with the existing mask-order concern. P1 section 2.5 describes waiting for selection and self-paced ratings but supplies no numeric timeout there. A deadline, upstream omissions and the reason for the six extra ratings cannot be recovered from these statements. Preserve all records; model/rating/interval handling requires judgment (O5/O11). |
| Extra-rating locations and preservation | Confirmed | The six source rows remain inside task boundaries and outside reconstructed trial intervals, with raw values and references preserved. This is not a practice, timeout or EEG-rejection label. |
| Digital event/sample correspondence and native window geometry | Confirmed | Existing linkage and timing/window CLIs were successfully rerun without writes. Coordinates and inspected boundary relationships are supported, not physical cue delay, signal continuity or artifact-free epochs. Remaining scientific EEG checks belong to the EEG milestone. |
| Physical timing, MAT clock mapping and duration meaning | Partially confirmed | Arithmetic conventions and discrepant values are confirmed; causal/extraction explanations and physical interpretations remain unconfirmed. The Time model and duration-dependent uses remain on hold; native EEG-coordinate review does not require a MAT-clock correction (O11-O12). |
| Additional data correspondence | Partially confirmed | Sub-s1 behavioral/timing/auxiliary exports and stored M5 Q/PE sequences have content-based correspondence. Bad-trial first-cell structure is checked but its ID/order is not established. Saved M5 fit parameters do not match metadata at serialization precision. No other participant map or artifact-use approval follows. |

The bounded verification and handoff requested here are complete. The broader linkage milestone remains **in progress / pending research decisions**: a supplied-array or marker-locked analysis contract has not been adopted. Unconfirmed fields stay restricted; their existence does not block independent checks. The [downstream prerequisite table](#prerequisites-by-downstream-analysis) assigns the dependent checks to EEG preparation, model validation and cohort replication instead of requiring those analyses to run within linkage work.

### Preserved linkage completion review

The following criterion-by-criterion assessment is retained from the roadmap's previous completion review. Its unresolved items are dependencies for the uses specified below, not a requirement to solve every issue before any independent work can proceed.

| Existing requirement | Evidence and remaining work |
| --- | --- |
| Reproducible linkage for the inspected participant | Supported by the [cell](#single-participant-behavioral-cell-correspondence), [trial](#provisional-single-participant-trial-tables) and [original-event](#original-event-linkage-and-source-follow-up) checks and subsequent recheck; bounded to sub-s1. |
| Evidenced variable definitions and units | Supported codes and unresolved semantics are separated in the [variable review](#action-practice-and-response-semantics). |
| Trial order and timing conventions | Digital correspondence is verified; physical-time restrictions remain in the [timing assessment](#timing-information-and-permitted-uses). |
| Recorded handling decisions and limits | Original values and unresolved flags remain intact. Analytical inclusion, correction and restricted scientific use have not been adopted. |
| Crosswalk before cohort work | Deferred until the relevant participants or additional artifacts are used; see [downstream prerequisites](#prerequisites-by-downstream-analysis). |

The earlier roadmap also recorded successful environment/import/path/Git-exclusion checks on 2026-11-05 and the setup revision `13d364b` (`chore: initialize research environment`); loading implementation revision `c0138ad` is already retained above. These are historical implementation references, not proof that every check ran at those commits. Detailed loading observations remain in [initial technical checks](validation/initial_checks.md); the source-review baseline and subsequent implementation evidence above are unchanged.

### Action, practice and response semantics

| Topic | Evidence and supported interpretation | Unresolved meaning and use restriction |
| --- | --- | --- |
| Action identity | **Paper:** P1 sections 2.5-2.6 describe shape choices with randomized left/right positions and shape-indexed Q values. **Source:** C2 L32-44 initializes values and indexes them by `a(i)`; C1 loads supplied actions without reconstructing them. **Recorded data:** action and side comparisons are preserved in the [original-event review](#original-event-linkage-and-source-follow-up). | Intended option indices are a reasonable inference, not independent verification of stable identity. Do not substitute button side or approve MAT actions for fitting. Recover extraction/task provenance, or explicitly evaluate reliance on supplied indices as a restricted replication assumption. A global label swap in a symmetric model does not require geometric names; trial-dependent remapping would change the learning history. No such assumption is adopted here (O13). |
| Practice versus main trials | **Paper:** four practice trials use letters; each task has 280 main trials. **Recorded data:** 280 complete triples per task, within task boundaries, match MAT feedback/expectations and paper-consistent code-run transitions. | This supports a main-task interpretation, but does not identify where or how practice records were removed. Do not discard the first four exported trials, identify extra ratings as practice, or reset model state based on counts alone. Provenance or an explicit, justified interpretation of the exported sequence is needed for scientific use (B1). |
| Missing/slow responses | **Source:** C1 L83-88 labels action=0 as missing/too slow and deletes actions before applying a zero mask to feedback; the interval array is not filtered there. **Recorded data:** the sub-s1 builder accepts only 1/2 and rejects unsupported input. | The source is not a validated joint filtering rule; deadline and original extraction behavior are unknown. Absence of zero in the exported cell does not prove no upstream omissions. Before fitting, justify which trials update learning and which enter the likelihood, preserving aligned IDs across any affected arrays. No deletion or repair rule is selected (O5). |
| Six extra ratings | **Existing code and saved rows:** the six [unmatched source rows](#single-participant-event-triple-reconstruction) are inside task start/end boundaries but outside reconstructed selection-to-feedback intervals, immediately before the selections identified in the [timing audit](#single-participant-timing-audit). | They are not outside the tasks. Keep raw values, times and source lines in `non_trial_events.tsv` and flags in linked records; do not merge, delete, or label them practice/missing responses. They can be inspected as unmatched records. Their meaning and consequences for rating/interval analyses remain open; their presence alone is not a validated EEG-trial exclusion rule. |

Task-specific feedback labels, dictionary-derived expectation levels and raw code correspondence are verified for these exported records. This supports record inspection and tracing candidate conditions. It does not certify an artifact-free epoch, a physical reinforcer onset, a fitted model, or reliable subjective-probability estimates. Expectation normalization and self-report PE computation have source definitions in C5 but remain unimplemented scientific transformations.

### Timing information and permitted uses

| Information | Existing evidence | Supported use and remaining prerequisite |
| --- | --- | --- |
| Native feedback-marker sample coordinates | `check_trial_timing.py:check_eeg_events` checks in-range TSV samples, `SET latency - 1`, sample/rate onsets and MNE annotation order/onsets; the original-event linker preserves unique references. | Validated coordinates for locating exported feedback markers in the original recording. They are candidate epoch centers. The [native window geometry](#native-feedback-window-geometry) passes for the published interval and inspected markers; physical cue timing and complete scientific epoch validity remain unverified. Recheck changed windows, transformed coordinates and relevant padding; establish signal continuity and artifact handling before scientific use. An MNE annotation ordinal is not a signal sample index. |
| MAT versus EEG action-feedback intervals | The timing audit retains all residuals. Most are close under the intended ms interpretation; no scientific tolerance was selected. | Inspectable diagnostics only. Use as a Time-model input or interval covariate requires an evidenced response reference, units and a justified discrepancy policy. Small residuals do not certify the other trials. |
| Six extra-rating interval discrepancies | At the six flagged trials, stored intervals agree more closely with the preceding extra rating than with selection; exact results remain in O11 and the timing audit. | Possible extraction-reference problem, not a proven cause. Preserve both candidate intervals. Choosing a response reference, replacing intervals, excluding trials or sensitivity comparisons are research decisions still pending. No automatic EEG rejection follows from this discrepancy. |
| Absolute clocks and pause-related changes | Conditional 0.1 ms tick comparisons produce nine diagnostic segments and offset steps. `Start Epoch` records are preserved. | No global or piecewise offset is validated. Native EEG-coordinate work does not need a MAT-clock conversion; physical continuity near pauses still requires review before filtering or epoching. Diagnostic segments are not independently established continuous signal blocks. |
| Duration fields | The [timing audit](#single-participant-timing-audit) records conflicting duration representations despite matching onsets (O12). | Retain raw fields for audit; neither duration defines stimulus length. Fixed feedback-relative epoch bounds need not use these durations, but must be justified separately from P1/E3. Duration-based windows or physical duration claims remain on hold (O12). |

**Epoch assessment:** digital marker centers are supported for sub-s1. Scientifically usable epochs are not yet established. The [native window check](#native-feedback-window-geometry) now also verifies the published interval against recording/task limits and inspected pause/boundary markers. It does not validate signal continuity, artifacts, physical trigger delay, padding or transformed coordinates. P1 distinguishes feedback cues from later reinforcers; D1 labels feedback codes but does not calibrate their physical delay. Investigate available acquisition/export evidence and state the limitation; if exact calibration is unavailable, using marker-locked timing would require an explicit methodological decision. No offset or timing threshold is chosen here.

### Prerequisites by downstream analysis

| Planned work | Required before the dependent operation | Independent work not blocked by unrelated issues |
| --- | --- | --- |
| Single-participant EEG preparation and epoching ([roadmap](../ROADMAP.md#5-single-participant-eeg-preprocessing-and-quality-review)) | Before preprocessing: verify channels/types/units, reference/positions and acquisition/continuity information; justify filter, resampling, ICA and artifact procedures (E1-E3/O9). Before epochs: establish feedback-marker interpretation and timing claim, window/edge/pause handling, transformed event coordinates and trial retention/QC. Validate supplied bad-trial participant/trial indices before using them, or document a separately justified rejection procedure. Resolve relevant axes/baseline/ROI questions before time-frequency/FMtheta extraction (E4-E5/O7-O8). | Channel/montage/source review and boundary/epoch-window design do not depend on stable action identity, fitted PEs or resolving the Time-model interval. Native sample alignment need not use MAT absolute clocks or raw duration fields. This is a dependency assessment, not approval of a specific preprocessing or exclusion rule. |
| Reinforcement-learning fitting ([roadmap](../ROADMAP.md#6-reinforcement-learning-model-fitting-and-validation)) | Establish stable option coding, task-specific outcomes, trial order and practice/missing-response handling for the fitted input; justify the applicable equations, initialization, bounds and likelihood/score conventions (M1-M5/O3-O6/O13). The Time candidate additionally requires validated interval semantics/units and treatment of discrepancies. Validate saved-fit/PE correspondence before comparison. | Model-source/equation review and validation design need no EEG preprocessing. Models whose equations do not use time do not inherit the Time candidate's interval requirement, but their action/trial semantics remain unresolved; no model is approved for fitting by this review. A reduced candidate set would change the comparison scope and remains a decision. |
| Full-cohort replication ([roadmap](../ROADMAP.md#7-full-cohort-core-replication)) | Validate each used participant's unique ID-to-cell and task correspondence, full sequences, trial lengths/order and exclusions; check sample rates and event structures individually. Independently establish correspondence in each additional MAT artifact actually used, including bad-trial index base and saved-model trial masks. Carry selected EEG/model/statistical checks and retained-count accounting to that cohort. | Define these checks now; do not execute cohort analysis to close the bounded linkage work. Equal cell counts, numeric ID sorting and sub-s1 success do not establish a cohort map. Unsupported structures need review rather than forcing 280 trials or 1,024 Hz. |

**Pending researcher decisions and ownership:** none of the alternatives below is adopted by this review.

| Decision | Alternatives and effect | Required before / owner |
| --- | --- | --- |
| Action/practice/response provenance | Recover source definitions; or explicitly justify a limited replication of supplied arrays with unresolved physical semantics. The latter narrows the claim and cannot establish correct extraction. | Model inputs and choice-based behavioral measures; model-validation milestone (Stage 6), retaining O5/O13. |
| Extra-rating and interval discrepancies | Seek extraction rules; if unavailable, evaluate prespecified sensitivity comparisons or defer interval-dependent analyses. Replacing intervals or excluding trials changes the model input and trial history; no automatic repair is supported. | Time candidate and interval covariates; Stage 6 or the relevant later statistical analysis. |
| Marker timing and rejection lists | Recover physical trigger/artifact provenance; or justify a marker-locked replication and separately documented QC. Do not apply the unmapped bad-trial list. Different timing/rejection choices affect EEG comparability. | Preprocessing/epoch use and time-frequency measures; Stage 5, retaining O7-O9/O11-O12. |
| Stored parameters and cohort artifacts | Establish fit version/ID correspondence before direct parameter comparison; otherwise keep estimates separate with a stated comparison limitation. Validate participant and per-artifact trial mapping for every actually used input. | Saved-fit comparison in Stage 6; cohort expansion in Stage 7 (O2). |

Unrelated channel/source review and validation design remain independent of these pending choices.

The bounded digital linkage work remains verified. The roadmap retains the broader milestone as in progress without making its global status a prerequisite for every later task. A proposed analysis can proceed only when its own relevant evidence and handling decisions are adequate; unresolved fields must retain explicit use restrictions. This documentation review adds no new scientific validation.

## Behavioral and event mapping

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| B1 | Two counterbalanced tasks; 280 trials per task plus four practice trials. Sections 2.2 and 2.5, Figure 1, PDF pp. 3-5. | D1 `task_sequence`; event dictionary has separate REW/PUN start/end markers. | sub-s1: 280 triples per task joined in order to the matched behavioral cell after feedback/expectation agreement; six unmatched expectations and 18 boundary markers preserved separately. | The source-preserving trial table remains provisional. Physical timing, practice handling, missing-response semantics, action identity and other participant/file ordering remain unverified. |
| B2 | Shape contingencies 70/30 versus 30/70; reversals after trials 82/150/225 in the first task and 86/160/223 in the second. Section 2.5, Figure 2. | D1 task-order declaration; C1 refers to action arrays, not a validated event-to-shape map. | sub-s1 original feedback-code runs and transitions recorded; transitions agree with the paper schedule. No independently verified contingency/shape mapping assigned. | Left/right choices are not stable shape identities because positions were randomized. Reversal schedules depend on task order, not a fixed REW/PUN label. |
| B3 | Choice, self-paced positive-feedback expectation (0-3), visual feedback cue, and later reinforcer are distinct events. Section 2.5, Figure 1. | D1 marker dictionary below; C5 L317-326 recodes stored expectation codes 3-6 into 0, 1/3, 2/3, 1. | sub-s1 behavioral/event table implemented with 280/280 expectation-code matches per task and separate raw/derived representations. Six extra ratings retained in the non-trial table; TSV/SET/MNE marker/onset agreement checked by the timing audit. [Feedback epochs and bounded QC](#feedback-epoch-construction-and-quality-review) are now implemented; final scientific retention remains undecided. | Event codes agree with the supplied MAT expectations in order. Extra-rating meaning, behavioral extraction provenance and physical cue/reinforcer timing remain unresolved. |
| B4 | Win-stay/lose-shift, pairwise RT changes around feedback, and perseverative errors after reversal. Section 2.7, PDF p. 7. | D1 participant summary columns; C1/C5 name trial-level behavioral arrays. | Not implemented; published participant summaries have not been independently reproduced. | Specify valid adjacent trials, shape identity, pause/block boundaries, RT units, PES/PCS sign convention, and the paper's more-than-two disadvantageous-choice rule before calculation. |
| B5 | Cue ratings (-4 to +4), consequence/unpleasantness ratings (0-4), and noise titration at 81/84/87/90 dB. Sections 2.3-2.4; footnote 4 reports mean imputation for missing cue ratings in two participants. | D1 declares some consequence ratings, noise intensity, and unpleasantness columns; complete rating/titration data have not been inspected. | Not implemented; no ratings imputed. | Do not equate consequence ratings with cue ratings or reconstruct missing ratings from unrelated columns. Identify original missingness/imputation before replication. |

### Feedback labels: keep experimental meaning separate from numeric coding

The following marker meanings are **dictionary declarations**. The participant check above verifies sub-s1 feedback-code agreement with behavioral arrays, not independent physical stimulus delivery or every marker definition. P1 section 2.5 uses PUN- for successful avoidance and PUN+ for delivered punishment; these signs describe the presence of punishment, not positive/negative feedback valence.

| Task | Feedback valence | Experimental consequence | Paper notation | Declared marker | Paper reinforcement for Q fitting |
| --- | --- | --- | --- | --- | --- |
| Reward | Positive | Monetary gain, +10 cents | REW+ | `S_61` | 1 |
| Reward | Negative | Monetary non-reward, +0 cents | REW- | `S_60` | 0 |
| Punishment | Positive | Successful avoidance, no noise | PUN- | `S_81` | 0 |
| Punishment | Negative | Noise delivered | PUN+ | `S_80` | -1 |

D1 additionally declares `S_51`/`S_52` and `S_71`/`S_72` as left/right selections; `S_53`-`S_56` and `S_73`-`S_76` as expectation levels 0-3; `S100`/`S101` and `S200`/`S201` as task boundaries; and `S150`/`S151` as pause boundaries. Raw spellings remain preserved. The sub-s1 checks verified marker/code correspondence and digital sample indexing; physical timing and extraction semantics remain subject to the restrictions above. The JSON `onset` description refers to an imaging volume, so it is not sufficient evidence of EEG timing conventions.

## Computational modeling mapping

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| M1 | Per-participant, per-task Q learning; selected value updated by learning rate times PE; softmax inverse temperature beta. Sections 2.6.1-2.6.2, PDF pp. 5-6. | C2 initializes REW values at 0 and PUN at -1, computes choice probability before updating, and returns negative LLE. | [Restricted sub-s1 trial fits](#restricted-sub-s1-fitting-and-optimizer-quality-review) executed for M1/M5/M2/M4 with approved supplied-index assumptions; final scientific adoption pending. | Verify action/feedback coding and initialization; implement stable likelihood calculations when fitting is authorized. Distinguish choices, expectations, and PEs. |
| M2 | Five candidates: Vanilla (alpha, beta); DualUpdate (+kappa); Time (+lambda); Decay (+gamma, positive-feedback trials); DecayAll (+gamma, every trial). Section 2.6.3. | C2 model branches; C1 fits models 1-5. P1 section 3.2/Table 2 reports M5 as selected. | M1-M5 synthetic checks passed; M1/M5/M2/M4 [trial fits](#restricted-sub-s1-fitting-and-optimizer-quality-review) completed for sub-s1; M3 actual fitting held and no model selected. D1 `M5_*` columns remain supplied estimates. | Replication of model comparison requires more than loading supplied M5 parameters. Resolve O3-O5 before adopting code or paper equations. |
| M3 | Ten starts; 10,000 iteration cap; beta bounds 0-10 and alpha/gamma/kappa 0-1. Time-model lambda bounds 1 to infinity are specified separately in section 2.6.3. Section 2.6.1. | C1 L37-81 sets maxima, seed via `rng('default')`, starts, and interior-point optimization. | Synthetic validation and restricted sub-s1 fits executed with [explicit quality diagnostics](#restricted-sub-s1-fitting-and-optimizer-quality-review); no MATLAB execution, recovery validation or cohort use. | The generic bounds sentence and the special lambda range must not be conflated. C1 optimizer-bound dimensions require review (O5); MATLAB/Python optimizer behavior is not assumed equivalent. |
| M4 | Model PE = outcome minus pre-update chosen value; self-report PE = feedback minus normalized expectation. Section 2.6.2; footnote 3. | C3 replays fitted models; C5 L317-334 rescales expectation codes and forms self-report PEs. | Synthetic checks passed; [trial-level Q/PE outputs](#restricted-sub-s1-fitting-and-optimizer-quality-review) now preserve sub-s1 IDs under approved restricted input assumptions. Stored M5 Q/PE correspondence was [checked for sub-s1](#saved-model-and-rejection-array-correspondence); other models and scientific validity remain unverified. | C3 uses context 1 for both tasks, unlike C1. A consistent additive shift can preserve PEs/probabilities. The stored M5 0/1 outcome scale supports the context-1 observation; fit-versus-replay equivalence still needs model validation before copying Q values or declaring a bug (O6). |
| M5 | Pseudo-R-squared relative to random choice, AIC and BIC; M5 parameter/fit summary in section 3.2/Table 2. | C4 uses 280 trials and k=2 for M1, k=3 otherwise. C2/C1 objective sign differs from the sign assumed by C4 formulas. | NLL independently checked in restricted trial fits; AIC/BIC, source-score reproduction and model selection remain unexecuted. | Resolve likelihood sign, ranking convention, and effective trial count (O4). Separate source-compatible reported scores from conventional information criteria if both are later reported. |

## RL model specification and implementation gates

**Reviewed 2026-11-11 against project revision `5a14378`. Scope: specification and planning only.** This review reused the dated [action/response evidence](#action-practice-and-response-semantics), [timing assessment](#timing-information-and-permitted-uses) and [saved-artifact comparison](#saved-model-and-rejection-array-correspondence); it did not repeat their data investigations. C1-C4 were read statically. P1 sections 2.5-2.6 were rechecked in the [institutional published-version PDF](https://research.gold.ac.uk/id/eprint/33034/1/Psychophysiology%20-%202022%20-%20Stolz%20-%20Dissociable%20feedback%20valence%20effects%20on%20frontal%20midline%20theta%20during%20reward%20gain%20versus.pdf) text; a fresh PDF screenshot request failed, so the original visual equation check remains the historical evidence for O3. No missing extraction material or Appendix was newly recovered. No model implementation, numerical replay, optimization, simulation, new array inspection or EEG operation was performed.

Stage 5 remains **limited completion**. Final scientific EEG trial adjudication, O7/O8 disposition and the other EEG-use restrictions move to the [cohort/scientific-use gate](#independent-modeling-and-cohort-prerequisites) for Stage 7; they do not block independent model calculations. No issue is closed by this handoff. EEG flags must not delete observations from a model's learning history.

### Input meaning and analysis-specific permission classes

Here **Confirmed** denotes source/previous-check support for a stated claim; **Conditional** denotes a proposed explicit Python reproduction assumption, not yet adopted; **Held** denotes an unsupported scientific use. One item may support a numerical test while its behavioral interpretation remains held. This table records the specification review; the subsequent [restricted sub-s1 approval and execution](#restricted-sub-s1-fitting-and-optimizer-quality-review) supersede the pending status only for the explicitly authorized input/decay assumptions.

| Item | Confirmed support | Conditional route and alternative | Held use / affected analysis |
| --- | --- | --- | --- |
| Actions 1/2 | C2 consumes option indices. Prior sub-s1 checks support ordered correspondence across exports and chosen-Q/option rows. | Use supplied indices unchanged as anonymous options A/B for a restricted reproduction of the arrays. Alternative: defer empirical fitting until extraction provenance is recovered. A constant global relabeling should be tested for invariance under symmetric initialization. | Stable physical shape identity and correctness of trial-dependent recoding are unconfirmed (O13). Button side cannot replace option identity. Simulated-input kernel tests do not need this assumption; empirical parameter interpretation does. |
| Practice and main sequence | P1 describes four letter-cue practice trials and 280 main trials per task; exported sub-s1 sequences have 280 matched trial records. | For restricted empirical replay, treat the supplied ordered sequence as the analysis sequence; no deletion of its first four trials, added practice history or pause/reversal reset. This is an explicit reliance on extraction, not independent verification. | Original removal/initialization provenance remains open. Do not claim recovery of the original practice-handling pipeline. |
| Missing/slow responses | C1 describes action=0 and has the previously recorded mask-order/alignment defect. Prior inspected sub-s1 inputs contain only accepted 1/2 actions. | Sub-s1 can proceed conditionally without deleting observations. The proposed Python contract fails on zero/missing actions pending a joint likelihood/update rule; it does not silently reproduce or repair the driver defect. | Cohort missingness and original no-response learning rules remain unverified. Whether feedback still updates a missing-choice trial requires researcher judgment before such records are used. |
| Extra ratings and expectations | Six unmatched ratings are preserved inside task spans but outside reconstructed selection-feedback triples. C2 uses action/feedback and, only for M3, interval; it does not consume expectation ratings. | Keep those records and their trial flags outside the model input, unchanged. They do not require deleting or merging a choice trial for M1/M2/M4/M5. | Their origin and subjective-rating/Time-model interpretation remain unresolved; no new exclusion or reassignment is justified. |
| Outcomes and contexts | Binary exported feedback: 1=positive and 0=negative. C1 fits REW context 1 and PUN context 2; C2 maps PUN via `R=feedback-1`. | For proposed fitting use C1/C2 contexts; test C3's context-1 replay as a separate coordinate representation. Preserve raw feedback, valence and transformed reinforcement as distinct fields. | Do not equate reward gain and noise delivery, or confuse feedback positivity with the paper's PUN-presence signs. O6 remains pending numerical verification. |
| Time input | P1 specifies action-feedback interval in ms. The existing audit supports a conditional ms interpretation of MAT values and 0.1-ms clock ticks, not verified extraction. | Numerical M3 tests can use explicit positive synthetic intervals. A future supplied-interval replay would be a separate restricted-input assumption; an evidenced selection-based replacement would be a different sensitivity target needing approval. | Empirical M3 fitting/comparison and interval covariates are held pending units/reference/discrepancy policy. Six exceptional intervals and clock/duration issues must not be silently corrected. |
| Saved M5 artifacts | Cell 1 of the saved Q/PE artifact matches sub-s1 feedback and discriminable action rows; the fit file has no row jointly matching the metadata parameters within the recorded serialization tolerance. | Compare independently labeled parameter sources, conditional Q/PE trajectories and objectives; compare saved PUN outputs in their observed 0/1 coordinate system. | The fit row is not an accepted sub-s1 ground truth. Do not pick the nearest row, overwrite metadata, or require exact refit agreement (O2/O6). |
| Runtime | The latest Pandas policy-block observation is recorded [above](#runtime-availability-on-2026-11-09). | Pure array/synthetic technical tests can use the existing NumPy/SciPy environment without altering the data model. | Re-execution of Pandas-dependent extraction remains an environment gate; no reinstall, policy bypass or input alteration is authorized here. |

### Source-faithful calculation contract

The following is a **static specification of C2**, not an implemented or scientifically adopted model. Use two explicit option states for these two-choice tasks; confirm actual input contains only 1/2 and aligned trial IDs. Keep REW and PUN separate. C2 initializes once per task and has no pause/reversal reset. Its `length(unique(a))` allocation assumes complete contiguous option indices; synthetic one-option/empty cases need an explicit failure contract instead of unintended indexing behavior.

Write `a` for the chosen option, `u` for the unchosen option, `f` for raw positive-feedback coding, and `Q^-` for both pre-update values. REW starts at `[0,0]` with `R=f`; PUN starts at `[-1,-1]` with `R=f-1`. Before any update:
- `log p(a) = beta*Q^-_a - logsumexp(beta*Q^-)`;
- `PE = R-Q^-_a`; return chosen Q and both option Q values from this pre-update state;
- sum `NLL = -sum(log p(a))` across the defined likelihood observations.

Log-sum-exp is a proposed numerically stable equivalent to C2's direct exponentials; finite-range equivalence and overflow behavior must be tested. It is not permission to clip Q, PE or probabilities. Inactive parameters must not influence a model's outputs.

| Candidate | C2 update after likelihood/PE | Active parameters |
| --- | --- | --- |
| M1 Vanilla | `Q_a = Q^-_a + alpha*PE`; `Q_u = Q^-_u` | beta, alpha |
| M2 DualUpdate | Same chosen update; `Q_u = Q^-_u + kappa*alpha*(R_f-Q^-_u)` | beta, alpha, kappa |
| M3 Time | `Q_a = Q^-_a + alpha*(lambda/t)*PE`; unchosen unchanged | beta, alpha, lambda |
| M4 Decay | Same chosen update as M1; apply the decay map below only when raw `f=1` | beta, alpha, gamma |
| M5 DecayAll | Same chosen update as M1; apply the decay map every trial | beta, alpha, gamma |

For M2, C2 obtains the two outcomes from `unique(R)` and uses the opposite one: REW `R_f=1-R`; PUN `R_f=-1-R`. Literal source behavior requires both outcomes to occur in the input. Tests of short/single-outcome sequences must distinguish this source precondition from a proposed explicit task-outcome definition, rather than silently extending the source.

For M4/M5, C2 uses `Q_u=(1-gamma)*Q^-_u` in REW and `Q_u=(1-gamma)*(1+Q^-_u)-1` in PUN. **O3:** P1 instead prints REW `(1-gamma)*(1+Q^-_u)`; the punishment expression agrees. The proposed first technical target is the named **C2 code equation**. The printed equation can later be a separately named sensitivity target if approved; never mix them or label either as a resolved typo. The printed reward expression can grow outside the usual reward-value range; numerical checks must expose this instead of clipping it.

**Starts, bounds and scoring:** C1's five-slot order is `[beta,alpha,gamma,kappa,lambda]`. It generates ten start vectors per model, shared across participants of that model: alpha/gamma/kappa in [0,1), beta in [0,10), lambda=1, with MATLAB `rng('default')`. These optimizer starts differ from initial Q values. P1/C1 agree on beta [0,10], alpha/gamma/kappa [0,1]; P1 gives lambda [1,infinity). C1's eight-entry lower-bound vector against five starts/upper bounds does not supply a valid five-dimensional contract (O5). Proposed Python fitting uses active parameters only, explicit model-specific bounds and inactive slots fixed for C2 comparisons. This is a documented driver repair, not a claim that C1 runs unchanged. Exact MATLAB random draws and optimizer trajectories are not reproduced by assigning the same integer seed to NumPy.

C2 returns nonnegative NLL in the usual finite probability case. For proposed conventional reporting use `AIC=2*NLL+2*k`, `BIC=2*NLL+k*log(n)` and random-choice pseudo-R-squared `1-NLL/(n*log(2))`, with actual likelihood count `n`. C4's negative-sign scores and absolute-mean ranking are a separately labeled source-score diagnostic (O4), not conventional AIC/BIC or an approved model-selection rule. Nominal source parameter counts are 2 for M1 and 3 for M2-M5; M3's effective identifiability requires the next review before inferential comparison.

**New algebraic implication, not an executed recovery result:** M3 depends on alpha and lambda only through `eta=alpha*lambda`. With fixed intervals and the source Q initialization, distinct allowed pairs with the same product give identical updates, choice probabilities and likelihood. Variable intervals do not separate them. Thus separate alpha/lambda recovery cannot be required to succeed under this equation; bounds/optimizer convergence do not establish unique estimates. A time-unit rescaling can be absorbed into lambda, with corresponding bound implications. The effective learning factor `eta/t` can exceed 1 and lead to unstable values; no clipping rule exists in C2. The plan is to test this ridge, keep separate M3 parameter interpretation held, and present alternatives (omit empirical M3 for now, or explicitly approve a restricted effective-parameter investigation). No reparameterized/new model or altered information-criterion penalty is adopted.

**O6 test target:** for C2 equations, consistently transforming `Q_PUN+1` and `R_PUN+1` to context-1 coordinates preserves PE and softmax probabilities algebraically, including its decay maps. Test complete trajectories and NLL with identical inputs/parameters before using this equivalence. It does not establish correspondence of a saved fit, and must not be transferred to the conflicting printed reward decay equation.

### Ordered implementation and validation plan

At the specification review all rows were planned. Work unit 1 is [synthetically checked](#executed-synthetic-c2-kernel-validation), and work unit 2 is [executed within its bounded synthetic technical scope](#executed-synthetic-likelihood-and-optimizer-validation), with termination risks recorded. Restricted input freeze/trial fitting in work units 3-4 are now [executed within the approved sub-s1 scope](#restricted-sub-s1-fitting-and-optimizer-quality-review); original saved-fit comparisons remain deferred. Work unit 5 now includes [full synthetic recovery](#full-synthetic-recovery-and-declared-domain-regression); final work-unit 6 adoption/handoff remains pending. December prioritization favors a small, traceable technical kernel and reliable non-Time fits before unsupported full comparison or parameter claims.

| Work unit | Required before starting | Work and completion evidence | What remains gated |
| --- | --- | --- | --- |
| 1. Source-equation kernel and deterministic checks | Confirm C2 is the numerical reference target; use declared synthetic inputs. No physical action identity or empirical exclusion decision is needed. | Implement pre-update Q/PE/log-probability/NLL for M1-M5; hand-worked two-option fixtures, both outcomes, alpha/beta/gamma/kappa limiting cases, global label swap, reset/order tests and shift tests. Compare ordinary finite cases with a separately transcribed literal C2 evaluator. Record tolerances in advance and per-trial deviations. | Until an actual MATLAB runtime/golden trace is available, call this source-equation correspondence, not executed MATLAB cross-language equivalence. No fitted values. |
| 2. Likelihood and optimizer verification | Unit 1 checks pass; approve active bounds, score convention and optimizer configuration before empirical fitting. | Check direct softmax versus stable NLL, beta=0 gives `n*log(2)`, inactive-parameter invariance, finite differences/derivatives if used, and reference objectives. Proposed existing SciPy bounded optimizer: L-BFGS-B, explicit seed/start vectors and 10,000-iteration cap; tolerances and termination diagnostics must be recorded before execution. Validate on synthetic recoverable objectives and repeated starts. | SciPy is not MATLAB interior-point; matching seeds or termination labels is insufficient. M3 ridge/unstable cases need explicit failure diagnostics, not arbitrary finite bounds or penalties. |
| 3. Conditional sub-s1 input freeze and fixed-parameter replay | Approve supplied-index/main-sequence assumptions; existing ID/count/outcome checks remain the baseline, and runtime-dependent extraction must be available if rerun. | Preserve all 280 ordered trials per task, raw/derived outcome fields and unresolved flags. Replay labeled metadata parameters and any unmapped candidate parameters separately for M5, in the appropriate coordinates; compare option Q, chosen Q, PE, NLL and residuals to the supported saved outputs. Preserve input hashes and IDs. | Exact stored-parameter identity is not established. Do not tune inputs/equations to force saved outputs to match. Empirical M3 remains held pending timing and identifiability decisions. |
| 4. Single-participant fitting and stability | Units 1-3 and the approved fitting contract; no EEG exclusion mask applied to learning history. | Begin M1 as a technical fitting smoke check, prioritize M5 as the original selected candidate, then M2/M4 for the non-Time comparison. Use documented multi-starts, check objective/boundary estimates, alternate-start stability, convergence/gradients and predicted-choice summaries. Preserve every start and actual likelihood count. | A partial candidate comparison cannot establish selection over all five original models. If M3 is deferred, label the comparison incomplete. No individual-difference claims from one participant. |
| 5. Simulation-based validation | Kernel and fitting checks pass; declare task schedules, sample sizes, seeds, parameter grid and success criteria before running. | On synthetic 280-trial task-like sequences assess recovery/bias/boundary behavior across interior and near-boundary settings, prediction recovery and observed-versus-simulated behavior. Examine model distinguishability only among the implemented candidates; explicitly demonstrate M3's equal-product ambiguity. Schedule/option mappings are simulation assumptions, not recovered participant contingencies. | Weak recovery narrows usable parameters and later claims; no required recovery rate is invented here. Separate M3 alpha/lambda recovery is structurally unsupported. |
| 6. Cohort-readiness handoff | Supported single-participant numerical/fitting/simulation scope and explicit remaining decisions. | Validate each participant/file crosswalk, action/outcome ranges, missing-trial/update policy, intervals for any M3 use, task ordering and supplied-artifact provenance. Fix shared conventions and participant-specific validation gates before Stage 7. | No cohort execution now. PE-FMtheta work additionally needs Stage 7's approved EEG subset and O7/O8 handling, with the full model learning sequence retained separately. |

### Researcher decisions before implementation or empirical use

1. **First implementation target approved and completed within scope:** the researcher approved C2-equation numerical reproduction on synthetic arrays. The [executed checks](#executed-synthetic-c2-kernel-validation) retain O3 and do not establish physical action semantics. Any paper-equation sensitivity implementation remains a separate decision.
2. **Restricted sub-s1 input assumption approved:** the researcher approved supplied anonymous option indices and all 280 ordered trials per task for [limited C2 trial fitting](#restricted-sub-s1-fitting-and-optimizer-quality-review). This does not approve other participants, missing-response repairs or physical shape/extraction claims.
3. **Trial optimizer review authorized and executed:** the researcher authorized the existing ten-start L-BFGS-B policy with feasible-direction checks and limited restarts for observed stalls. [Results](#restricted-sub-s1-fitting-and-optimizer-quality-review) remain provisional; final fitting-quality/recovery criteria and model-comparison conventions require separate decisions. Source-score diagnostics remain distinct.
4. **M3:** recommended defer empirical fitting and separate alpha/lambda interpretation while verifying its numerical equation and product ridge technically. Alternatives require explicit timing-input policy and acknowledgment of structural identifiability limits; no guessed interval correction or new model is proposed as adopted.
5. **Saved fit comparison:** use separately labeled sources as bounded validation targets, not an exact sub-s1 parameter gold standard. Resolve provenance only if the intended claim needs it; do not repeat the unsuccessful search as a prerequisite for independent kernel tests.

Final scientific EEG trial use and original EEG-method disposition are Stage 7 prerequisites. Scientific behavioral interpretation, model fitting and reliable parameter use retain their own gates here; neither one is a substitute for the other.

### Executed synthetic C2 kernel validation

**Executed 2026-11-11, Stage 6 work unit 1.** The researcher approved C2's actual equations as the numerical reference for synthetic inputs, while retaining O3 and all empirical-input gates. [q_learning.py](../scripts/q_learning.py) implements M1-M5 and returns reinforcement, pre-update option Q, post-update option Q, chosen pre-update Q, signed PE, both choice probabilities/log probabilities and NLL. Rows are trials and Q/probability columns are anonymous supplied option labels 1/2. Initial states and context transforms follow the [contract](#source-faithful-calculation-contract). No trial masks, resets or additional learning rules are introduced.

The five parameter slots remain `beta, alpha, gamma, kappa, lambda`. **C2 itself defines no bounds.** The evaluator therefore requires a finite five-value vector without imposing fitting bounds. The separately reported C1/P1 ranges (beta 0-10, alpha/gamma/kappa 0-1, lambda 1-infinity) remain prospective optimizer constraints, including the unresolved C1 bound-vector defect. Boundary tests use those reported limits; beta=1000 is explicitly outside the fitting range and only tests numerical stability. Inactive parameters do not affect the model.

The validated domain requires nonempty aligned one-dimensional arrays, both action labels 1/2, raw feedback 0/1 and, for M2, both observed outcomes as required by C2's `unique(r)` logic. Only M3 reads intervals, which must be aligned, finite and strictly positive. This is an explicit restricted two-option interface, not a reproduction of all C2 behavior for empty/single-option arrays. Unsupported/missing inputs and nonfinite arithmetic raise errors; nothing is deleted, repaired, clipped or assigned a likelihood penalty. It is not an approved participant-exclusion policy.

**Independent validation:** [validate_q_learning.py](../scripts/validate_q_learning.py) uses a separately transcribed 80-digit Decimal evaluator with direct exponentials, normalization and logarithms, plus hand-derived four-trial Q tables and scalar choice/NLL calculations. It shares no production update or softmax helper. Tolerances fixed in the script are `atol=rtol=1e-12`. All **10 test methods passed**, with **157** model/context/parameter comparisons against Decimal. Maximum absolute errors below combine Q, PE, probabilities, log probabilities and NLL (different numeric quantities, not a physical-unit measure).

| Model | Decimal comparisons | Maximum absolute reference error |
| --- | ---: | ---: |
| M1 | 30 | 1.7763568394002505e-15 |
| M2 | 30 | 7.105427357601002e-15 |
| M3 | 37 | 3.552713678800501e-15 |
| M4 | 30 | 7.105427357601002e-15 |
| M5 | 30 | 8.881784197001252e-16 |

Checks cover initial equal probabilities, chosen-versus-unchosen updates, feedback polarity/contexts, beta=0 chance NLL, alpha/gamma/kappa endpoints, inactive slots, reductions to M1, constant option relabeling, consistent PUN-to-REW Q/outcome shifts, preserved input arrays, fresh initialization per call and exact within-call state continuity. Nineteen malformed-input cases fail explicitly; an additional extreme-arithmetic case raises rather than fabricating finite results. These are deterministic synthetic fixtures, not parameter-recovery simulations or optimizer convergence evidence.

**Stable likelihood difference:** the implementation subtracts a common Q offset before multiplying by beta and uses `logaddexp` to obtain log softmax directly. This is mathematically equivalent to C2 for finite representable calculations; rounding and evaluation order can differ. At beta=1000 in the declared stress fixture, a low-probability choice underflows to zero in ordinary float64 probabilities, as in direct exp normalization. The stable log representation remains finite and gives `NLL=1000+log(2)`; direct log of the underflowed probability would be infinite. No positive probability floor or Q clipping is used. Exact float64 source-expression equality in overflow/underflow regimes is therefore not claimed.

**M3 structural ambiguity verified on synthetic inputs:** full-source inspection finds alpha read at C2 L22 and used in each selected model branch; lambda is read at L25 and used only in the M3 update at L95. Within M3 no other alpha-only or lambda-only dependence occurs. With beta=3, variable positive intervals `[1,2,3,4,5,6]` and identical synthetic action/feedback sequences, pairs `(alpha,lambda)=(0.5,4),(0.25,8),(1,2),(0.125,16)` give exactly equal pre/post Q arrays, PEs, log probabilities and NLL in both contexts. Alpha=0 also makes lambda irrelevant. An overshoot fixture with alpha=1, lambda=4, interval=1 yields Q=4, confirming that the source update is not silently constrained to [0,1]. These tests support the product ridge; they do not identify separate parameters, diagnose an optimizer, change parameterization, or establish an empirical timing interpretation.

**Reproduction and preserved evidence:** run from the project root in Git Bash:
```bash
.venv/Scripts/python.exe -B scripts/validate_q_learning.py
```
The default only tests and prints results. `--write-report` exclusively creates [results/stage6-synthetic/validation.json](../results/stage6-synthetic/validation.json); an existing report is not overwritten. The saved small report records the C2 source SHA-256, LF-normalized hashes of both Python files, tolerances, counts and Python 3.11.17 / NumPy 2.4.6 versions. Execution used only synthetic arrays and the existing environment. No actual MATLAB runtime/golden output comparison occurred: this is a tested Python transcription of source equations, not demonstrated MATLAB/Python runtime equivalence.

**Outcome and next gate:** the approved synthetic kernel scope is complete. Additional likelihood and optimizer validation is next, after documenting the optimizer contract; no optimizer was executed here. Actual behavior use remains unapproved, and no MAT data, participant fit, saved-fit comparison, EEG analysis, new learning rule, package change or cohort expansion occurred. O3/O5/O6/O13 remain scoped as before; the synthetic context-shift result does not establish any saved artifact's fitting provenance.

### Executed synthetic likelihood and optimizer validation

**Executed 2026-11-11, Stage 6 work unit 2, bounded technical scope.** The researcher approved L-BFGS-B fitting of synthetic inputs only. [fit_q_learning.py](../scripts/fit_q_learning.py) reuses the unchanged C2 kernel NLL; [validate_q_learning_optimizer.py](../scripts/validate_q_learning_optimizer.py) exercises its bounds, starts, likelihood and termination paths. Actual-array replay/fitting, saved-fit comparison and EEG work remain unapproved. Source inspection of C1/C2 is static; MATLAB was not executed.

**Contract fixed for this synthetic run:**

| Setting | C1/P1 source observation | Executed Python configuration / difference |
| --- | --- | --- |
| Active order | C2 five slots: beta, alpha, gamma, kappa, lambda; candidates use subsets | M1 `[beta,alpha]`; M2 `[beta,alpha,kappa]`; M3 `[beta,alpha,lambda]`; M4/M5 `[beta,alpha,gamma]`. Inactive C2 slots fixed to zero; 2/3 dimensions, no nuisance optimization. |
| Bounds | C1 supplies five starts/upper bounds but eight lower bounds `[0,0,0,0,0,0,0,1]`. P1 specifies beta 0-10, alpha/gamma/kappa 0-1, lambda 1-infinity. | Explicit active bounds use those reported ranges, including lambda `[1,None]`. This repairs the executable interface, not the original file or its provenance. No artificial M3 upper bound or reparameterization. O5 remains open for source-driver/missing-response claims. |
| Starts/RNG | Ten starts; uniform alpha/gamma/kappa, beta scaled by 10, lambda=1; MATLAB `rng('default')`. C1 generates extra decay draws and shares starts across subjects within model. | Ten five-slot PCG64 rows, beta scaled by 10 and lambda set to 1, then active selection. Seed `20261111 + 10*model + context` for the main fixture. Actual arrays saved. Draw order, RNG and paths are not MATLAB equivalents. |
| Objective | C2 returns negative summed pre-update log choice probability | Same unchanged stable kernel NLL, minimized without trial masks or artificial penalties. Initial, final and reported optimizer objectives checked independently. |
| Algorithm | C1 `fmincon` interior-point, MaxIter=10000; other termination tolerances not explicitly set | Existing SciPy 1.17.1 `minimize(method="L-BFGS-B",jac=None)`; finite forward-difference Jacobian, `eps=1e-8`, `maxiter=10000`, `maxfun=20000`, `maxls=20`, `maxcor=10`, `ftol=1e-10`, `gtol=1e-6`. These are declared Python settings, not recovered MATLAB tolerances. |
| Selection/failure | C1 keeps smaller objectives below a 10000 sentinel without checking exit flags | Select smallest independently checked NLL among SciPy-successful finite in-bound results. Record all runs, including unsuccessful returns. If none qualify, best index/NLL/parameters are null. This is the approved explicit selection rule, not literal C1 sentinel/exit handling. |

Inputs and exactly-ten-start shapes/bounds are validated before optimization; 21 invalid-input/option cases are rejected. Arithmetic failure aborts and records that start instead of clipping values or adding a penalty. A start with nonfinite initial calculation records null NLL, zero optimizer evaluations and the failure phase. Every returned candidate is re-evaluated with the kernel, including unsuccessful runs with finite parameters. Per-start records include initial/full/active parameters, initial/final NLL/change, SciPy success/status/message, iterations, function/Jacobian evaluations, boundary diagnostics, gradient and projected-gradient magnitude. Boundary proximity `1e-7` is a diagnostic label, not a parameter or trial exclusion rule.

**Termination meaning:** the installed SciPy signature and [official L-BFGS-B documentation](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-lbfgsb.html) were checked. The public latest page identified v1.18.0; execution used the installed v1.17.1. Function-reduction `ftol` and projected-gradient `gtol` are alternative stopping conditions. Function-evaluation limits can be exceeded during numerical differentiation. A software-success label, including the report's selection-eligible flag, does not certify stationarity, global optimality or identifiable parameters.

**Main fixture and independent checks:** the report stores all 24 synthetic actions, binary feedback and positive intervals (50-100 in arbitrary declared synthetic units), generated with PCG64 seed 20261112. Arrays are independent technical fixtures, not participant data or a parameter-recovery simulation. M1-M5 each use 10 starts in both contexts. All 100 primary runs terminated with SciPy success; every entire fitting record was exactly reproduced by a second same-process call with the same seed/input/options. Inputs were preserved. Starts and finite returned NLLs were compared with the unchanged kernel and independent 80-digit Decimal evaluator; maximum absolute Decimal NLL discrepancy was **7.105427357601002e-15**, within the declared `atol=1e-9, rtol=1e-11` check. Returned active values satisfy their bounds.

| Model | Software-successful primary starts | Best REW / PUN NLL | Boundary-labeled successes | Largest within-context final-NLL spread |
| --- | ---: | --- | ---: | ---: |
| M1 | 20/20 | 15.946565751676 / 15.946565751676 | 0 | 5.67e-13 |
| M2 | 20/20 | 13.894330482606 / 13.894330482606 | 19 | 2.741202 |
| M3 | 20/20 | 15.963893677923 / 15.963893677923 | 4 | 0.015431 |
| M4 | 20/20 | 15.946565751676 / 15.946565751676 | 20 | 0.688967 |
| M5 | 20/20 | 15.946565751676 / 15.946565751676 | 20 | 0.688967 |

This is not a model-ranking table. Context differences in seeds/finite arithmetic can change paths and termination; agreement of selected NLLs does not establish recovery or source equivalence.

**Controls and observed limits:**
- For M1 with `a=[1,2], f=[1,0]` in REW, analytically `NLL=log(2)+log(1+exp(beta*alpha))>=2*log(2)`. The bounded fit attained **1.3862943611198906**, with boundary solutions. The optimum is nonunique; no true-parameter recovery claim follows.
- A fixed ten-start `maxiter=0` fixture gave 10 status-1 failures and no selected best. A mixed fixture returned five initially stationary software successes and five iteration-limit failures; selection used only the former. These are deliberate termination controls, not ordinary-run failures.
- Valid positive but extreme M3 intervals `[1e-308,1]` with ten explicit `[beta,alpha,lambda]=[10,1,1]` starts caused initial arithmetic failures; all ten were recorded and no best was fabricated. No penalty, finite lambda cap or input replacement was introduced.
- **Premature-stopping risk observed:** M2/PUN start 4 (zero-based) stopped on relative reduction at NLL 16.285708336768 with projected-gradient magnitude 3.82462; M3/REW start 0 stopped likewise at NLL 15.979325151435 with magnitude 0.224457. Both were worse than the selected runs. A read-only follow-up used independent Decimal feasible finite differences with `h=1e-6*max(1,abs(parameter))` and a beta step of magnitude 0.001 opposite the derivative. NLL decreased by **1.03324e-6** and **2.23393e-4**, respectively, confirming feasible descent at those software-successful stops. These outcomes were retained honestly; no extra fitting, threshold adjustment or alternative optimizer was used. Before empirical adoption, researcher review must address acceptance of stationarity/ftol diagnostics rather than treating all success flags as equally strong.
- Four same-product M3 pairs from unit 1 gave identical NLL within each context on this fixture as well (maximum difference **0**). The fitted alpha/lambda pairs remain non-identifiable. No individual parameter inference or covariance claim is supported.

**Saved records and reproduction:** [validation.json](../results/stage6-optimizer-synthetic/validation.json) contains actual start arrays, every primary run, controls, repeatability, versions and LF-normalized code hashes (about 201 kB). [termination_checks.json](../results/stage6-optimizer-synthetic/termination_checks.json) preserves the source report hash, the two inspected parameter vectors, independent gradients, exact feasible-step rule and objective changes. This latter check evaluated saved parameters only; it is not another optimizer run. The detailed procedure above specifies how to reproduce those scalar checks from the saved fixture.

Git Bash from the project root:
```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/validate_q_learning_optimizer.py
```
Default execution tests and prints, without saving. `--write-report` creates the main report exclusively and refuses an existing report. Neither command consumes a local data configuration, MAT file or participant array.

**Outcome:** the approved synthetic wrapper/likelihood/termination-handling scope is complete with documented early-stopping and boundary risks; this is not validation of all returned parameter estimates or final approval of an empirical fitting policy. The next gate is researcher approval of supplied-action/main-sequence assumptions and the empirical optimizer-quality policy, followed by separately authorized sub-s1 replay/fitting and later recovery checks. O3, empirical O5/O6/O13, M3 timing/identifiability and saved-fit provenance remain open. Stage 5 and its data/settings were not revisited; no dependency, raw/prior derivative, EEG or cohort operation was performed.

### Restricted sub-s1 fitting and optimizer-quality review

**Executed 2026-11-11, authorized single-participant trial scope.** The researcher approved supplied `mat_action` 1/2 as anonymous A/B option indices and each task's complete 280-trial order, without asserting verified physical shape identity or extraction provenance. C2's actual decay equations were approved; O3 remains open. No practice/missing-response rule, trial removal, EEG mask or model-state reset was added. M3 actual fitting remains withheld. Stored original fits and participant metadata parameters were not loaded or used as target values.

[fit_sub_s1_trial.py](../scripts/fit_sub_s1_trial.py) uses the unchanged kernel/ten-start optimizer and runs M1, then M5, then M2/M4 with numerical/quality gates. Only four action/feedback variables were loaded from `code/Data/RevEx1_behavioralData.mat`; selected cell 1 was checked against existing sub-s1 trial/linked tables. All participant/task/trial keys, counts, ordered actions and raw feedback matched, with no zero/missing action or coding discrepancy. Only the selected cell was analyzed. M3 intervals, other MAT variables, saved fits, original EEG and participant metadata parameters were not consumed. A frozen [input_trials.tsv](../results/stage6-sub-s1-trial-v2/input_trials.tsv) retains all 560 keys, raw actions/feedback and extra-rating flags; known unmatched ratings remain in their existing source-preserving tables.

**Execution interruption and preservation:** the first run completed and saved M1 REW's baseline, but its Decimal reference check rejected a NumPy float action index. The wrapper now passes the already-validated integral values as integer indices; numeric values, model equations and optimizer settings were unchanged. The partial `results/stage6-sub-s1-trial/` files were preserved, and no completed-run status is claimed for them. Execution continued in [stage6-sub-s1-trial-v2](../results/stage6-sub-s1-trial-v2/), reusing the saved M1 REW baseline only after exact input and unchanged kernel/optimizer hash checks. Independent checks then passed. The corrected runner hash and partial-run provenance are in [manifest.json](../results/stage6-sub-s1-trial-v2/manifest.json).

**Recorded quality policy:** baseline seeds remain `20261111+10*model+context` and all ten starts/options are saved. Every start's finite returned point is reviewed separately from software success:
- compare NLL with both a separately transcribed scalar C2 exp/sum/log evaluator and the existing 80-digit Decimal evaluator (`atol=1e-9, rtol=1e-11`);
- retain raw optimizer gradient, its original projected-gradient diagnostic, independent feasible differences at scales `1e-5`/`1e-6` times `max(1,abs(parameter))`, and unit-step projected-gradient mappings `x-project(x-g)`;
- evaluate feasible plus/minus coordinate steps and projected-gradient directions without treating outward boundary gradients as failures;
- distinguish small objective changes from the stated floating-point comparison resolution `64*eps*max(1,abs(NLL representations))`. This is an explicit numerical resolution convention, not a validated research quality threshold or statistical test.

“No resolvable descent” means only the evaluated finite probes; it does not certify a global optimum, sufficient precision, identified parameters or scientific adoption. Up to two runs per model/task with observed descent could receive a separate restart from the returned parameters, with `ftol=1e-13, gtol=1e-7` and otherwise unchanged L-BFGS-B settings. The baseline-selected run had priority if affected, then the lowest-NLL affected run. There were **seven** such restarts overall; no new random starts or optimizer families were introduced. Improvements relative to their own restart sources were approximately 1.34e-12 to 7.55e-11 NLL, and none displaced the already selected baseline minimum. Three restarted non-selected points still showed tiny resolvable descent; they remain diagnostic limitations, not adopted results. The baseline minimum and every restart remain separately preserved.

All 80 baseline starts returned SciPy success, but their quality differed. The eight baseline-selected minima passed independent NLL/bound checks and had no descent beyond the declared resolution in the tested directions. Trial-level Q/PE/log-probability outputs retain every original task/trial key. Their summed chosen negative log probabilities reproduce selected NLLs. M1 passed these gates before M5, and M5 before M2/M4. No numerical inconsistency or selected-result gate failure halted the sequence.

| Model/task | beta | alpha | Additional parameter | Selected NLL | Baseline max-minus-min NLL | Boundary-labeled baseline starts |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| M1 REW | 3.471928414 | 0.828442775 | — | 107.438908480350 | 8.17e-12 | 0/10 |
| M1 PUN | 5.044674919 | 0.523334442 | — | 88.592899458786 | 3.43e-11 | 0/10 |
| M5 REW | 3.901320776 | 0.876602400 | gamma=0.748514296 | 99.222837307862 | 9.92e-10 | 0/10 |
| M5 PUN | 4.899915765 | 0.629215446 | gamma=0.219074083 | 83.974719949840 | 1.71e-12 | 0/10 |
| M2 REW | 4.111817649 | 0.691772441 | kappa=0.275835397 | 97.667930780814 | 96.413280 | 1/10 |
| M2 PUN | 6.983243421 | 0.391856005 | kappa=0.312899296 | 80.282588215136 | 0.659067 | 2/10 |
| M4 REW | 3.718815706 | 0.852610830 | gamma=1 | 99.172556584242 | 94.908654 | 10/10 |
| M4 PUN | 4.830908315 | 0.620895009 | gamma=0.370173831 | 82.745723574558 | 4.75e-11 | 0/10 |

These are restricted trial computations, not recovered traits or a model-ranking/selection result. Full start-wise parameter vectors, NLLs, iterations, function counts and messages are in the per-model baseline JSONs. The M1 PUN minimum stopped on projected gradient; the other selected minima stopped on relative function reduction. Raw finite-difference gradients at near-stationary points can differ at floating-point scale; exact gtol compliance is not claimed for every selected result.

**Boundary/flat-point evidence:** [boundary_checks.json](../results/stage6-sub-s1-trial-v2/boundary_checks.json) distinguishes two material cases.
- Selected M4 REW has gamma=1 with raw gamma gradient about **-1.50447**. Increasing gamma is infeasible; its large outward component does not imply a feasible improvement. The reported projected-gradient maximum is about **1.42e-6** and the independent feasible probes found no resolvable decrease. It was not rejected solely for the raw gradient.
- Unselected worst M2/M4 REW starts had beta=alpha=0, raw and projected gradients zero, and NLL **194.081210556785** (random-choice level). Jointly increasing beta and alpha by 0.001 lowered NLL by **1.40086e-5** and **6.21592e-4**; increases of 0.01 lowered it by **0.00900457** and **0.0576432**. Coordinate/first-order checks alone missed this joint descent. Those points were already far worse than the selected minima; the follow-up did not refit or change selection. This directly limits any “gradient is zero therefore optimal” claim.

**Scope relative to source artifacts:** no tuning against the original M5 fit or metadata was performed. The earlier saved-output/parameter provenance discrepancy remains unchanged. Only same-equation, same-input objective values were independently recomputed here; no MATLAB runtime/optimizer path comparison occurred. Python PCG64/L-BFGS-B, explicit active bounds and declared stopping criteria remain deviations from the original RNG/interior-point driver. The failed initial reference invocation was an interface type error, not evidence of altered action values or a corrected extraction rule.

**Artifacts and reproduction:** [summary.json](../results/stage6-sub-s1-trial-v2/summary.json) summarizes the eight trial-fit results; files are named `M<model>_<task>_baseline.json`, `_diagnostics.json`, `_review.json` and `_trials.tsv` in the same folder. The manifest records input/MAT/C1/C2 hashes, software versions, seeds/options and executed script hashes. The saved boundary check records exact parameter changes, source hashes and the independent evaluator path, making the read-only joint-probe calculation reproducible. Main run:
```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/fit_sub_s1_trial.py --run
```
It refuses an existing v2 output directory. It checks prior files by size/mtime; original MAT and all previous source-derived files remained unchanged. The initial partial baseline is reused only when its exact input/kernel hashes match, otherwise a fresh checkout computes M1 normally.

**Post-run verification:** all 80 baseline NLLs agreed with the independent Decimal values (maximum absolute difference 1.4210854715202004e-14); selected trial Q/PE arrays and summed likelihoods matched readback, all 280 IDs per task were retained, the reused M1 baseline was identical, prior kernel/optimizer hashes were unchanged, and the existing-output refusal and 218 local document links/anchors passed. No optimizer rerun was needed for these checks.

**Handoff:** the authorized M1/M5/M2/M4 trial fits and bounded quality review are complete; final scientific adoption is undecided. A parameter-recovery/model-distinguishability study can be designed next using the unchanged supported equations, declared simulation schedules/true parameter grid/seeds/repetitions, and a predeclared handling of failed/stalled/boundary fits. The simulation task must retain the same optimizer and explicitly test quality failures rather than counting success flags as recovery. Its success criteria and scale require approval before execution. M3 remains excluded from actual-data fitting and separate alpha/lambda interpretation. Cohort correspondence, physical action/extraction claims, original fit provenance, and final PE-FMtheta use remain gated. No model selection, EEG work, new model or cohort analysis was performed.


### Forty-sequence parameter and model recovery pilot

**Executed 2026-11-11, researcher-approved pilot scope.** [recovery_pilot.py](../scripts/recovery_pilot.py) generates only M1/M2/M4/M5 at the eight saved sub-s1 model/task anchors, five independent histories each. The [manifest](../results/stage6-recovery-pilot/manifest.json) hashes the anchor summary and unchanged kernel, fitting and reference/quality scripts. No original dataset, EEG, saved MATLAB fit or new participant data are loaded. This is conditional source-code recovery under synthetic task assumptions, not full reconstruction of the experiment or reliable individual-difference estimation.

**Generation contract:** each history has 280 choices. Anonymous A/B start at positive-feedback probabilities 0.7/0.3, exchanged after trials 82/150/225 for REW and 86/160/223 for PUN, following the sub-s1 order supported by the existing linkage record and P1 section 2.5. A/B physical identities remain unverified. Independent Bernoulli feedback is a declared assumption: the original randomization/quota procedure is unavailable. Softmax choices precede outcomes and C2 updates; raw positive feedback is coded 1, with reinforcement raw for REW and raw-1 for PUN. There is no reversal reset. M2's opposite-outcome belief update does not imply perfectly coupled environmental outcomes.

Seeds use NumPy SeedSequence keys [20261111,6,generating_model,context,point=0,repeat,stream,fitting_model], with streams 1/2 for choice/feedback and stream 3 producing each fitting seed. Every draw, probability, Q/PE trace, ordered trial, seed and all ten optimizer starts are saved under each sequence folder. Sequence generation was exactly reproduced in reverse execution order; one full ten-start baseline was reexecuted exactly ([record](../results/stage6-recovery-pilot/fit_reexecution.json)). This does not claim all 160 fits were rerun.

**Generator/kernel agreement:** all 40 histories passed replay. Q before/after, reinforcement, PE, choice and log probabilities matched exactly; the maximum NLL discrepancy was 1.4210854715202004e-13 from summation order. Eight additional beta=alpha=0 model/context fixtures checked uniform choice, unchanged Q and reversal endpoints. [Boundary/domain diagnostics](../results/stage6-recovery-pilot/boundary_and_domain_checks.json) checked exact M1 equivalence for M2 kappa=0 and M4/M5 gamma=0 in both contexts. The maximum Q/NLL discrepancy across all six comparisons was 1.1102230246251565e-16 (floating-point roundoff).

The current kernel requires both observed action labels, and M2 both outcomes. These source-compatible input restrictions can reject mathematically valid histories when the two-option/outcome domain is externally known. Synthetic one-action and one-feedback fixtures demonstrate the limitation with finite independent scalar NLLs. No production history hit either restriction, no history was discarded/redrawn, and no kernel edit was made. An optional explicit declared-domain contract could initialize both options and define opposite outcomes even when unobserved; it would be a documented extension beyond C2 unique-based behavior and needs approval before affected recovery is run. Do not silently alter the legacy contract or condition simulations on passing it.

**Fitting and quality:** 40 histories were fitted to all four candidates (160 fits, 1600 baseline starts), using unchanged bounds/options and ten starts. All 1600 starts returned software success; all 160 selected estimates passed independent scalar/Decimal NLL, feasible-gradient/directional and boundary checks. Selected estimates were checked against their generating NLL for the same model and against the nested M1 NLL for extended models. No selected violation or resolvable descent required restart; zero quality-pending histories and zero redraws occurred. Raw/projected gradients and start-wise outcomes remain in baseline/review files. The known beta=alpha=0 joint-descent probe is included when a selected estimate hits that corner. Finite probes do not prove global optima.

All 1600 saved baseline NLLs and all selected NLL/AIC/BIC values were recomputed on readback; script hashes matched. The generating parameters were never supplied as optimizer starts. They are diagnostic benchmarks only. AIC=2*NLL+2*k and BIC=2*NLL+k*ln(280), with k=2 for M1 and 3 otherwise, including boundary estimates. C4's sign/ranking mismatch remains O4. A comparison requires all four models to pass; numerical ties retain multiple winners. None occurred in this pilot.

**Descriptive parameter recovery, five histories per anchor:** parameter RMSE below is sqrt(mean((estimate-true)^2)). Bias, MAE and Q/PE/probability errors are in [aggregate.json](../results/stage6-recovery-pilot/aggregate.json). Repeated histories at one anchor do not support a parameter-correlation or population-identifiability claim.

| Generator/task | beta RMSE | alpha RMSE | kappa/gamma RMSE |
| --- | ---: | ---: | ---: |
| M1 REW | 0.5139 | 0.0835 | — |
| M1 PUN | 0.7819 | 0.0751 | — |
| M2 REW | 0.3262 | 0.1017 | 0.1099 |
| M2 PUN | 0.6216 | 0.0856 | 0.3324 |
| M4 REW | 0.5686 | 0.0216 | 0.0893 |
| M4 PUN | 0.6971 | 0.0451 | 0.3862 |
| M5 REW | 0.4517 | 0.1062 | 0.2311 |
| M5 PUN | 2.2708 | 0.1058 | 0.1163 |

Mean Q-trace RMSE across the five histories ranges from 0.00944 to 0.05244 across anchors; corresponding PE RMSE ranges from 0.01033 to 0.06096 and choice-probability RMSE from 0.02183 to 0.04715. These are same-history replay errors, not out-of-sample predictive accuracy. M5 PUN beta and M4 PUN gamma show sizeable parameter variation despite modest prediction errors. Five repeats cannot establish dependable recovery.

**Model recovery counts:** each row contains ten histories (five per task); columns are fitted winners. Task-specific histories/results remain in [summary.json](../results/stage6-recovery-pilot/summary.json). Equal generator counts here are a simulation design, not population model prevalence.

| Generating model | AIC: M1 / M2 / M4 / M5 | BIC: M1 / M2 / M4 / M5 |
| --- | --- | --- |
| M1 | 8 / 1 / 0 / 1 | 10 / 0 / 0 / 0 |
| M2 | 0 / 10 / 0 / 0 | 0 / 10 / 0 / 0 |
| M4 | 1 / 0 / 8 / 1 | 1 / 0 / 8 / 1 |
| M5 | 2 / 0 / 2 / 6 | 4 / 0 / 1 / 5 |

All 40 comparisons were evaluable, with no unresolved or tied winner. These counts describe only the chosen fitted anchors and schedules; they do not select a model for sub-s1 or reproduce the original five-model comparison. M3 is excluded for existing interval/structural alpha-lambda restrictions. Exact nested boundary cases are separately diagnosed rather than counted as general model discrimination evidence. AIC/BIC remain heuristic comparisons in overlapping/boundary settings.

**Boundary and cost:** 43/160 selected cross-fits have at least one boundary label (existing 1e-7 diagnostic convention). Parameter-wise counts overlap: M4 gamma 17, M5 gamma 9, M2 kappa 13; M1/M2/M5 alpha one each; M1/M2/M4 beta one each. Boundary status alone did not trigger failure. The pilot took 199.66 s, including the single reproducibility refit; summed fitting times were 197.80 s. Linear scaling to 1600 histories is about 7986 s (2.22 h), not a runtime guarantee: other generating regions, stalls/restarts, hardware and I/O can change cost. The pilot used 1600 baseline starts; the proposed full design would use 64000 before limited restarts.

**Execution and handoff:** source and previous result files were preserved; the run checks previous results by size/mtime. Output is exclusive and refuses an existing pilot directory:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/recovery_pilot.py --run
```

The approved pilot is technically complete. The 1600-history study was not run and remains gated by review of these descriptive limitations and explicit approval. Before expansion, decide the declared-domain policy if one-option/outcome histories occur; retain failed/pending denominators and the bounded restart policy, and freeze the approved multi-point design. No new optimizer, model, empirical trial exclusion, cohort fitting, EEG operation or final scientific parameter/model adoption was performed.


### Full synthetic recovery and declared-domain regression

**Executed 2026-11-12 under explicit researcher approval.** All 1600 histories and 6400 four-model cross-fits were completed. This is limited synthetic recovery under anonymous A/B and independent chosen-option Bernoulli feedback, not reconstruction of the full original generator or validation of participant traits. M3 remains excluded.

**Input contract:** [q_learning.py](../scripts/q_learning.py) now permits any nonempty observed subset of allowed actions {1,2} and raw feedback {0,1}. Both option states and possible outcomes are properties of the task. Only observed-uniqueness rejection was removed; the numerical update body, reinforcement conversion, likelihood, bounds and optimizer are unchanged. This explicitly extends literal MATLAB unique-based initialization/outcome extraction to mathematically valid two-option histories with unobserved values; it does not assert the distributed MATLAB handles these cases unchanged. Empty/misaligned/nonfinite/out-of-domain inputs remain invalid. PUN still receives raw binary feedback and shifts it internally.

[Regression evidence](../results/stage6-domain-regression/verification.json) archives the pre-change kernel and records an identical update body, 11 synthetic test methods with 247 Decimal comparisons, the existing optimizer suite and 160 exactly identical before/after pilot traces (40 histories x four models). The independent Decimal evaluator uses the declared binary domain for M2; its update equations are unchanged. Sixteen additional subset-input optimizer fixtures passed in both contexts. Prior validation/pilot outputs were preserved.

**Frozen design:** [manifest.json](../results/stage6-recovery-full/manifest.json) specifies four models x two tasks x ten points x twenty repeats. Point0 is the saved sub-s1 anchor; nine dispersed points use beta {0.5,4,9}, alpha {0.1,0.5,0.9} and kappa/gamma {0.05,0.5,0.95}. For level indices i,j of beta/alpha, the third level is (i+j) mod 3. This is pairwise coverage, not all 27 triples. No levels were changed after results. Schedules remain REW after 82/150/225 and PUN after 86/160/223, without Q resets. Positive feedback probabilities start at A=.7/B=.3.

Seeds use [20261111,6,generating_model,context,point,repeat,stream,fitting_model], separating choice, outcome and optimizer streams. Point0 repeats0-4 exactly match the original 40 pilot histories; their seeds/options and all baseline/selected NLLs were checked before reuse by hashed references. There were 1560 new histories, no redraws or exclusions. None happened to contain only one action/feedback, although those supported cases were independently tested.

**Execution and resumption:** [recovery_full.py](../scripts/recovery_full.py) runs eight 200-history batches with twelve workers on the current 24-logical-CPU host. Use one orchestrator; workers own disjoint directories. Pilot helpers gained optional point-aware seed routing (default point0 unchanged), durable exclusive JSON publication, and baseline/restart checkpoint reuse. Frozen source/design hashes are checked on resume. Completed sequences are skipped; incomplete final JSONs are not published. An interrupted optimizer call without a completed checkpoint may need rerunning. [Resume checks](../results/stage6-domain-regression/resume_checks.json) confirmed reuse without another optimizer call and unchanged completed sequence/batch outputs.

**Numerical audit and quality:** [audit_recovery_full.py](../scripts/audit_recovery_full.py) regenerated all histories, replayed kernels, checked pilot hashes, counted all 64000 baseline starts and recomputed selected NLL/AIC/BIC. Maximum replay NLL summation difference was 2.8421709430404007e-13; Q/PE/probability agreement held and selected-NLL readback error was zero. [audit.json](../results/stage6-recovery-full/audit.json) lists all abnormal starts and pending fits. No MATLAB runtime comparison occurred.

Of 64000 baseline starts, 63983 returned successful eligible results and 17 stopped ABNORMAL. Every cross-fit had a software-success candidate. Quality assessment is separate: 6302/6400 selected results passed bounded diagnostics and 98 remain pending. There were 986 separately recorded limited restarts, at most two per fit; no generating parameter was provided as a start. Of 1600 histories, 1527 were comparable and 73 (4.5625%) remain pending for main model recovery. All remain in denominators and saved files.

Among the 98 pending fits, 89 retain finite-probe descent; the median best probe delta is -5.87e-12 and the largest decrease about -1.47e-7. Ten exceed same-model generating NLL (maximum gap 5.396), and fourteen exceed the nested M1 benchmark (maximum 5.073); categories overlap. The inequalities establish optimization inadequacy, while tiny probe decreases alone do not imply substantive parameter failure. Finite probes do not certify global optima, and the numerical-resolution convention is not a scientific quality standard. No tolerance relaxation or unbounded search was performed.

There are 3341/6400 boundary-labeled selected cross-fits under the existing descriptive 1e-7 convention; boundary status alone is not failure. Overlapping parameter-wise counts are in [aggregate.json](../results/stage6-recovery-full/aggregate.json). Exact M1 nesting at kappa=0 or gamma=0 retains the prior evidence; near-nesting and fitted boundaries can cause ambiguity independently of optimizer failure.

**Parameter recovery:** below are quality-passed same-model RMSEs; n is out of 200 histories per model/task. Aggregate.json also preserves all-finite-fit summaries, bias, MAE, estimate/error quantiles, point-specific results, boundary counts and within-point co-error matrices. These are conditional descriptions of the chosen grid, not population distributions. Zero-variance correlations are undefined; zero placeholders in the numerical matrix must not be interpreted as evidence of no trade-off.

| Model/task | Quality n | beta RMSE | alpha RMSE | kappa/gamma RMSE | Mean Q / PE / choice-probability RMSE |
| --- | ---: | ---: | ---: | ---: | --- |
| M1 REW | 196 | 0.834 | 0.197 | — | 0.070 / 0.071 / 0.029 |
| M1 PUN | 196 | 1.175 | 0.195 | — | 0.071 / 0.072 / 0.028 |
| M2 REW | 197 | 0.655 | 0.221 | 0.330 | 0.102 / 0.104 / 0.033 |
| M2 PUN | 198 | 1.169 | 0.165 | 0.356 | 0.086 / 0.086 / 0.031 |
| M4 REW | 196 | 0.937 | 0.184 | 0.367 | 0.084 / 0.087 / 0.033 |
| M4 PUN | 198 | 0.956 | 0.177 | 0.311 | 0.083 / 0.087 / 0.034 |
| M5 REW | 194 | 1.178 | 0.218 | 0.258 | 0.089 / 0.095 / 0.033 |
| M5 PUN | 196 | 1.193 | 0.196 | 0.289 | 0.088 / 0.094 / 0.035 |

At beta=.5, quality-passed alpha RMSE across tasks is .323-.377 across models, versus .057-.095 at beta=4 and .048-.107 at beta=9. M2 kappa RMSE at beta=.5 is .488. Weak choice sensitivity limits parameter interpretation even after quality checks. Within-point pooled beta/alpha error correlations are approximately -.08 to -.36, suggesting descriptive estimation trade-offs, not identification proof. [Parameter plots](../results/stage6-recovery-full/parameter_recovery.png) show distributions and mark pending own-model fits.

Anchor-specific results are preserved separately: M4 REW gamma=1 yields 14/20 same-model boundary estimates. M5 PUN is selected in only 9/20 AIC and 7/20 BIC anchor histories. These local simulations are not confidence intervals for the actual participant or evidence of their true generating model.

**Model recovery:** each row has 400 generated histories; columns are fitted winners. Quality-pending cases remain in the denominator, while numerical ties retain multiple winners. AIC has five tied comparisons and BIC two, separate from the 73 quality-pending histories. Conventional AIC=2*NLL+2*k and BIC=2*NLL+k*ln(280), k=2/3, including boundary fits, are retained; O4 remains open for original artifacts.

| Generator | AIC M1 / M2 / M4 / M5 | BIC M1 / M2 / M4 / M5 | Pending | AIC/BIC ties |
| --- | --- | --- | ---: | --- |
| M1 | 331 / 29 / 8 / 12 | 375 / 5 / 0 / 1 | 19 | 1 / 0 |
| M2 | 91 / 278 / 9 / 9 | 187 / 198 / 1 / 2 | 12 | 1 / 0 |
| M4 | 131 / 26 / 174 / 52 | 207 / 8 / 139 / 29 | 15 | 2 / 2 |
| M5 | 102 / 17 / 66 / 187 | 187 / 4 / 35 / 147 | 27 | 1 / 0 |

Full REW/PUN and per-point matrices are saved in aggregate.json and the [model recovery figure](../results/stage6-recovery-full/model_recovery.png). Correct-generator counts are 970/1600 for AIC and 859/1600 for BIC; these are design-weighted counts, not universal recovery probabilities. BIC more often chooses simpler M1 for extended generators. M4/M5 confusion and M1 selection persist in quality-passed comparisons, so better termination labels alone cannot establish distinguishability. Task differences reflect schedules and anchor settings as well as reinforcement coding, not demonstrated psychological effects.

**Cost and reproduction:** batch wall times sum to 630.45 s (about 10.5 min) with twelve workers; audit/plot time is additional. Generation histories, seeds, all starts/results and quality decisions are retained. Raw data were not loaded or modified. Fresh result publication is exclusive; completed batch calls do not refit:

```bash
for batch in {0..7}; do
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/recovery_full.py --batch "$batch" --workers 12 || break
done
.venv/Scripts/python.exe -B scripts/recovery_full.py --summarize
.venv/Scripts/python.exe -B scripts/audit_recovery_full.py
```

Aggregate/audit publication refuses existing targets rather than replacing reports. Sources/design must match the manifest to resume. No participant expansion, EEG work, model-rule changes, M3 fitting, trial exclusion or Git commit/push occurred.

**Stage 6 handoff:** the approved recovery execution is complete with unresolved optimizer-quality and identification limits. Before final milestone review, decide supported model/parameter regions and trial-level prediction uses, how pending cases constrain comparison, and the necessary observed-versus-simulated behavioral adequacy checks (not performed here). Retain O3/O4, action/extraction limits and saved-fit provenance; cohort correspondence remains a Stage 7 gate. No final actual-participant model selection or reliable-trait interpretation is established by this study.

## Single-participant channel, unit and reference review

**Executed and reviewed on 2026-11-09**, against project revision `eeb70a8`. This bounded first EEG-preparation task compared sub-s1's EEG JSON and channel TSV with selected SET fields, the installed MNE 1.13.2 reader, and a lazy `read_raw_eeglab` import. P1 section 2.8 and the [MNE reader documentation](https://mne.tools/stable/generated/mne.io.read_raw_eeglab.html) were rechecked. No FDT samples were read, channel types/positions changed, reference applied, or preprocessing performed.

**Sources and method:** external `sub-s1/eeg/sub-s1_task-task_{eeg.json,channels.tsv,eeg.set}`; `scipy.io.whosmat` for SET structure and `loadmat(..., variable_names=..., simplify_cells=True)` for selected metadata. Installed source under `.venv/Lib/site-packages/mne/` was inspected: `io/eeglab/eeglab.py` (`CAL`, `_get_info`, `_get_montage_information`, `_handle_montage_units`, `RawEEGLAB`), `_fiff/meas_info.py` (Info defaults), and `_fiff/_digitization.py` (`_ensure_fiducials_head`). Library interpretation is distinguished below from acquisition evidence. These were in-memory inspection commands, not a new analysis script or automated test suite.

| Topic | Confirmed observation | Interpretation and use restriction |
| --- | --- | --- |
| Channel names/order | All 66 TSV names equal SET `chanlocs.labels` and MNE names in order. The first 64 have scalp-style labels; the last two are `EOG1`, `EOG2`. All six paper FMtheta ROI names are present. | **Partially confirmed roles:** a 64-scalp + 2-ocular interpretation is supported by names and the paper's 64-channel description. Physical EOG placement, polarity and whether either channel is a bipolar derivation remain unconfirmed. Names alone do not establish electrode wiring. |
| Channel types | TSV `type` is `n/a` throughout; all SET channel `type` fields are empty. JSON declares 66 EEG and zero EOG. With unchanged reader defaults (`eog=()`), MNE classifies all 66 as EEG. | This is a consequential metadata/default mismatch, not verified evidence that EOG1/EOG2 are scalp EEG. Selecting all MNE EEG channels would currently include them in an average reference or ICA input. Explicit role selection must be justified before these operations; no reassignment was made. |
| Signal units | TSV `units` is `n/a` throughout. MNE creates voltage-unit channels (FIFF unit 107) and assigns `cal=1e-6` to all 66. The installed reader uses this calibration when reading external samples. | **Confirmed reader convention; unconfirmed export calibration:** the reader treats stored values as microvolts and scales to volts. This does not independently verify the source values' physical scale. Recover conversion provenance or justify a documented EEGLAB-unit assumption before quantitative amplitude thresholds; signal magnitude alone cannot certify calibration. |
| Channel positions | SET has finite XYZ values for 64 channels; EOG1/EOG2 positions are empty. `chaninfo.filename` ends in EEGLAB DIPFIT `standard_BEM/elec/standard_1005.elc`; `nosedir` is `+X`. Mean raw coordinate radius is 97.82553575955173. No electrode/coordinate sidecar is present in the inspected sub-s1 EEG directory. | **Partially confirmed provenance:** the filename supports a standard-template origin, not individual digitization or proof of cap placement. JSON says `10-20`, which does not specify the exported coordinates. Source coordinate units are not independently declared. Do not replace or describe these positions as measured individual anatomy. |
| Imported coordinates/fiducials | Installed signature uses `montage_units='auto'`. All 64 imported positions equal SET `(-Y, X, Z) * 0.001`; EOG positions remain NaN. `nodatchans` is empty. MNE creates three cardinal points at radius 0.09782553575955173 m and reports head coordinates: nasion `(0, r, 0)`, LPA `(-r, 0, 0)`, RPA `(r, 0, 0)`. | **Confirmed import behavior:** the three fiducials are generated by `_ensure_fiducials_head`, not measured source landmarks. The 69 digitization entries comprise 66 channel entries (including the two missing positions) and three generated landmarks. Imported scale/orientation agrees with reader code; anatomical correctness remains unverified. The API signature/source resolves the documentation's stale sentence suggesting a default of mm. |
| Reference | SET `ref` and JSON `EEGReference` both say `common`; all per-channel reference fields are empty. MNE reports `custom_ref_applied=0`, with no projectors. P1 section 2.8 describes later average re-referencing. | **Unconfirmed original reference:** `common` does not identify a physical reference electrode, a CMS/DRL relationship, or an already-applied average reference. MNE's flag is an Info default; it does not establish acquisition/reference history. Decide reference and channel membership explicitly before re-referencing. |
| Filtering and prior processing | JSON software-filter description is `n/a`. Imported Info says highpass 0 Hz and lowpass 512 Hz, matching `create_info` defaults at 1,024 Hz. SET comments name an upstream `1_revex_Raw Data.dat` file; history contains EEGLAB 2022.1 checks/UI operations, without a recoverable filtering/reference/export pipeline. | **Unconfirmed processing history:** neither default cutoffs nor the upstream filename proves untouched or unfiltered acquisition. Physical continuity and recording cuts remain for the next review. |
| Existing ICA/artifact information | SET `icaweights`, `icasphere`, `icawinv`, `icachansind`, `urchanlocs` and `chaninfo.removedchans` are empty. Inspected rejection-mask fields are empty; configuration/color fields exist. MNE `bads=[]` and `projs=[]`. | No usable ICA solution or applied rejection list was recovered from these fields. Empty masks/default bad lists do not establish clean data or absence of earlier rejection. The separate bad-trial MAT remains unmapped (O2). |

**Verification and limits:** the completed metadata comparison and lazy import exited 0. Names/order, empty type/reference fields, finite coordinate counts, coordinate transformation and ROI-name presence were checked directly. `preload=False` was retained and the Raw object closed without `get_data`. No source metadata was corrected and no output data was created. An earlier inspection-print attempt stopped on indexing empty `urchanlocs`; its emptiness was retained and the remaining fields were inspected in a corrected read-only command. It was an inspection error, not a dataset validation failure.

**Decisions still open:** (1) corroborate EOG roles/placement, then explicitly select channel types and the scalp reference/ICA set; (2) recover physical unit/reference provenance, or document the evidence and consequences of restricted format-based assumptions; (3) retain the imported template representation with stated limits or justify an alternative montage before any operation that depends on geometry. These choices affect reference signals, ICA, amplitude thresholds and spatial interpretation; none was applied. Basic source and continuity review can proceed independently. This completes the metadata review unit, not channel calibration, EEG preprocessing or scientific inclusion. O9 retains these issues; O11/O12 continue to govern timing and continuity.

## Single-participant continuity and boundary review

**Executed on 2026-11-09**, using project revision `eeb70a8` plus the preceding uncommitted channel-review documentation. Inputs: sub-s1 SET `event`, `urevent`, `history`, dimensions; original events TSV; existing timing-segment evidence; and bounded external FDT reads through MNE 1.13.2. Source data and all existing derivatives remained read-only. This is a boundary investigation, not whole-recording QC or preprocessing.

### Boundary provenance and current annotation coverage

**Confirmed:** nine original `Start Epoch` records exist, including recording start. Each has `code='Comment'`, raw duration 1 and empty `bvtime`. The only original `boundary` is urevent 1 at zero-based sample 0, with `code='New Segment'`, raw duration 1 and `bvtime=2128395008`; its time encoding was not interpreted. The eight internal Start Epoch coordinates are integer-second positions. Seven lie between paired pause-start/end markers, and one lies between REW end and PUN start. Their relation to the previously observed conditional MAT-clock steps is retained in the [timing audit](#single-participant-timing-audit); no clock conversion or missing-time estimate was introduced here.

| Zero-based candidate sample | Enclosing TSV lines (1-based, header included) | Recorded enclosing interval (s) | Distance from previous feedback-window end (samples) | Distance to next feedback-window start (samples) |
| --- | --- | --- | --- | --- |
| 1896448 | 659-660, pause | 0.861328125 | 853 | 5359 |
| 2343936 | 821-822, pause | 1.394531250 | 802 | 4775 |
| 2418688 | 850-851, task transition | 1.652343750 | 939 | 27472 |
| 3382272 | 1204-1205, pause | 0.685546875 | 424 | 5351 |
| 3753984 | 1342-1343, pause | 0.819335938 | 323 | 4084 |
| 4072448 | 1461-1462, pause | 1.412109375 | 1042 | 4570 |
| 4313088 | 1554-1555, pause | 1.319335938 | 1013 | 4116 |
| 4677632 | 1694-1695, pause | 0.304687500 | 170 | 4002 |

The enclosing intervals use TSV sample differences / 1024, not behavioral-clock elapsed time. Window distances use the existing inclusive native [-1.5, +3] s convention: `b - (previous_feedback + 3072)` and `(next_feedback - 1536) - b`. All are positive; the smallest left distance is 170 samples (0.166015625 s). They do not establish sufficient filtering/wavelet support. The earlier zero-overlap result is preserved, not upgraded to signal-valid epochs.

**Confirmed import limitation:** none of the Start Epoch or boundary records appears in the 1,704 current SET events or MNE annotations. No imported annotation description begins with `edge`, `bad_acq_skip`, or `bad`, or contains `boundary`/`epoch`. The installed MNE `_annotations_starts_stops(raw, ('edge', 'bad_acq_skip'), invert=True)` returned one span `[0, 4702208)` without filtering. Thus the current annotation-based default does not separate these candidate locations. [MNE Raw.filter documentation](https://mne.tools/stable/generated/mne.io.Raw.html#mne.io.Raw.filter) and installed `filter.py`/`annotations.py` confirm that splitting depends on matching annotation descriptions. A future implementation must explicitly represent its justified boundary policy; a source `urevent` alone does not protect filtering.

[EEGLAB's boundary documentation](https://eeglab.org/tutorials/ConceptsGuide/Data_Structures.html#event-boundaries) describes conventions for deletion/concatenation markers, but does not identify this dataset's custom Start Epoch comments. Their raw duration 1 is not accepted as removed time, and the recording-start boundary does not establish a one-sample deletion. SET history contains checks/UI operations without the upstream extraction or segment-joining procedure. **Unconfirmed:** acquisition pauses versus later removal/concatenation, physical elapsed gaps, exact junction convention and completeness of the marker list.

### Bounded signal observations

For each internal candidate `b`, `raw.get_data(start=b-1024, stop=b+1024)` read one second on either side across all 66 channels: eight windows, each `(66, 2048)`, all finite. This retains the previous channel/unit limitations and does not classify EEG/EOG or select artifact thresholds. No signal visualization, spectrum, filtering, ICA or trial rejection was performed.

For each channel, the straddling change was `abs(x[b] - x[b-1])`. Its descriptive ratio used the median absolute adjacent-sample difference among the other 2,046 differences in that two-second window (excluding the straddling pair). Values below summarize channels, not trials or participants. Reported microvolt-equivalent values are MNE-scaled volts multiplied by 1e6; physical calibration remains unverified (O9).

| Candidate sample | Median straddling change (microvolt-equivalent) | Maximum change (microvolt-equivalent) | Median within-channel ratio | Channels whose straddling change exceeds every other local difference |
| --- | --- | --- | --- | --- |
| 1896448 | 50.593506 | 455.279907 | 3.531549 | 23/66 |
| 2343936 | 63.264893 | 829.967285 | 7.366809 | 30/66 |
| 2418688 | 151.140625 | 3778.243164 | 7.410764 | 47/66 |
| 3382272 | 70.390617 | 976.061035 | 5.074602 | 30/66 |
| 3753984 | 52.719048 | 708.874023 | 2.487112 | 3/66 |
| 4072448 | 30.812744 | 1368.310043 | 2.812646 | 1/66 |
| 4313088 | 65.281555 | 491.687012 | 4.781071 | 11/66 |
| 4677632 | 33.390991 | 2978.712952 | 2.746853 | 12/66 |

**Verification:** all windows passed shape/finiteness checks. The 66-channel pairs at `[b-1, b+1)` were independently read with read-only file seeks at `(b-1)*66*4` bytes, decoded as little-endian float32 with channel-fast storage, and multiplied by the reader's 1e-6 calibration. They exactly matched MNE for all eight locations. This checks the sampled stored values and reader agreement, not physical units or dataset-wide integrity. Default filter-span inspection and direct-read comparisons exited 0. These were temporary in-memory commands; no new script, test fixture, signal output or annotation file was created.

**Partially confirmed continuity concern:** marker locations, conditional clock steps and local signal changes together support treating these positions as candidate discontinuities requiring explicit handling. A large adjacent difference can also reflect movement or another artifact; the numbers do not prove deletion or determine which samples should be excluded. Small changes likewise cannot certify continuity. No search for unmarked cuts elsewhere was performed, and nine diagnostic segments are not yet certified continuous signal blocks.

### Pending boundary decisions

| Option requiring researcher judgment | Effect and required evidence |
| --- | --- |
| Use documented candidate junctions to separate processing blocks | Avoids processing across these candidates, but adopts a segment interpretation. Confirm the split coordinate convention, padding and support on each side; preserve global event/trial coordinates and assess boundary-adjacent epochs. |
| Exclude justified uncertain intervals and process retained blocks separately | Changes retained samples/trials and available filter support. Define interval extent from evidence and the chosen processing method; preserve exclusion reasons. Removing only the pause markers is not an adequate policy by itself. |
| Seek upstream acquisition/export records before affected processing | Can resolve boundary meaning and missing-time provenance if available. Meanwhile, source review and bounded raw-quality inspection can continue; no whole-recording continuity assumption is justified by current evidence. |

No option, interval width, threshold, synthetic annotation, offset correction or exclusion was adopted. Before filtering/resampling, define the boundary policy and verify resulting coordinate mappings and edge behavior. Before scientific epochs/time-frequency analysis, assess the actual processing support and retained trials, not only geometric non-overlap. The bounded review is complete; physical continuity and processing decisions remain open in O11, with unit/reference issues in O9 and duration semantics in O12.

## Single-participant raw-quality baseline

**Executed and visually reviewed on 2026-11-09**, against `eeb70a8` with the preceding channel/boundary documentation pending. This bounded descriptive inspection establishes a pre-processing baseline for sub-s1. It does not certify whole-recording quality or define channel/trial exclusions. MNE 1.13.2, NumPy 2.4.6, SciPy 1.17.1 and Matplotlib 3.11.2 were used without environment changes.

**Selection fixed before signal inspection:** use each existing timing segment's first selection sample `a` and last feedback sample `b`. For all nine segments select fraction `q=0.5`; for the two longest segments (1 and 4) additionally select `q=0.25, 0.75`. Each zero-based, half-open window is `[a + int((b-a)*q) - 5120, a + int((b-a)*q) + 5120)`. All windows fit inside their selected task spans, away from the inspected segment boundaries. They are marker-defined sampling strata, not independently certified continuous blocks. Thirteen non-overlapping 10-second windows cover 130 seconds (133,120 samples/channel), 2.831% of the recording. They were not selected for clean signals, feedback valence or artifact amplitude; this is neither random sampling nor a condition-balanced design.

**Inputs and processing:** original `sub-s1/eeg/sub-s1_task-task_eeg.set` and companion FDT, with `timing_segments.tsv` used only to define sample ranges. Lazy MNE reads retained all 66 source channels and the original exported reference. For diagnostic reporting only, MNE-returned volts were multiplied by 1e6 and labeled *microvolt-equivalent*, because physical calibration remains unverified. No filtering, notch, resampling, re-reference, channel reassignment, ICA, interpolation, epochs or rejection was applied.

Per window/channel, the saved metrics are arithmetic mean, population SD (`ddof=0`), peak-to-peak range, 99th-minus-1st percentile range (NumPy default linear interpolation), maximum absolute value, exact flatness (`ptp == 0`), fraction of exactly equal adjacent values, and the 50 Hz PSD ratio below. Mean/absolute values preserve exported offsets rather than hiding them in display centering. The first 64 labels are a descriptive grouping; their physical role is subject to the channel review.

PSD used `scipy.signal.welch(x, fs=1024, window='hann', nperseg=2048, noverlap=1024, detrend='constant', scaling='density', axis=-1)`: default `nfft=2048`, one-sided output and mean averaging of nine overlapping segments, giving 0.5 Hz bins. Constant detrending applies only within PSD estimation; it does not change retained source signals. The [SciPy Welch documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html) describes these conventions; the current website identifies a later release, whereas execution used the installed version above with explicit settings. The descriptive line ratio is PSD at 50 Hz divided by the median PSD in the inclusive 45-48 and 52-55 Hz bins. It is a dimensionless local peak contrast, not an SNR estimate for neural activity or an exclusion threshold. Overview spectra show each channel's pointwise median across the 13 window PSDs, plotted from 0.5 to 150 Hz; no task comparison or FMtheta measure is computed.

| Window | Task | Source sample interval [start, stop) | Median SD across first 64 labels (microvolt-equivalent) | Median 50 Hz neighbor ratio across first 64 labels |
| --- | --- | --- | --- | --- |
| S1-25 | REW | [483292, 493532) | 57.769783 | 18856.896 |
| S1-50 | REW | [951329, 961569) | 43.642709 | 4477.944 |
| S1-75 | REW | [1419366, 1429606) | 53.409193 | 15721.546 |
| S2-50 | REW | [2115044, 2125284) | 56.432521 | 24970.046 |
| S3-50 | REW | [2376192, 2386432) | 57.631318 | 26320.204 |
| S4-25 | PUN | [2672633, 2682873) | 57.056105 | 16720.964 |
| S4-50 | PUN | [2906307, 2916547) | 56.660605 | 13532.973 |
| S4-75 | PUN | [3139981, 3150221) | 57.344883 | 17286.491 |
| S5-50 | PUN | [3563853, 3574093) | 56.727034 | 17419.518 |
| S6-50 | PUN | [3907867, 3918107) | 61.828639 | 19996.538 |
| S7-50 | PUN | [4187786, 4198026) | 60.667886 | 17855.227 |
| S8-50 | PUN | [4490589, 4500829) | 58.382696 | 16492.923 |
| S9-50 | PUN | [4684920, 4695160) | 58.626677 | 22738.504 |

**Observed findings and limits:**

- **Confirmed sampled numerical validity:** all 13 arrays have shape `(66, 10240)` and finite values. None of the 858 channel-window combinations is exactly flat. The largest equal-adjacent fraction is 0.001074324. This checks neither intermittent flat segments outside the windows nor hardware clipping; no ADC range or saturation criterion was established.
- **Confirmed spectral peaks:** a strong 50 Hz peak appears across the sampled windows; the overview also shows peaks at 100 Hz and the upper plotted edge near 150 Hz. The 50 Hz pattern is consistent with the metadata's 50 Hz power-line declaration, but the physical coupling mechanism is not identified. Line handling and subsequent residual-noise review belong to the pending preprocessing specification; no notch choice was applied.
- **Channel variation:** the across-channel median SD ranges from 43.642709 to 61.828639 microvolt-equivalent across windows. PO4 has the largest SD among the first 64 labels in 11/13 windows (its SD range: 89.763042-149.455363). Fp1 leads in the other two. The PO4 short excerpt contains prominent periodic oscillations, also supported by its line-frequency spectrum; SD ranking alone does not establish an electrode failure. Frontal channels show slower excursions as well. These are inspection candidates, not bad-channel decisions.
- **Ocular-label ambiguity remains:** EOG1 SD is 182.569118-261.056514, and EOG2 SD is 86.979476-113.947776 microvolt-equivalent. EOG1 shows repeated sharp transients in the plotted windows; EOG2 has broad high-frequency content in the overview. Neither appearance nor label verifies blink origin, bipolar wiring or polarity. Do not automatically use EOG1/EOG2 as validated blink detectors or assign a cardiac/muscle source from these plots. Confirm wiring/provenance and relevant signal relationships before artifact-specific ICA judgments.
- **Offsets and broadband content:** P5 has a large negative exported offset (window means -25205.744956 to -21645.731046 microvolt-equivalent) despite nonzero variation. This motivates calibration/reference and baseline review, not an amplitude-based exclusion. T8 has the largest mean 30-45 Hz density among the first 64 labels when computed from the median-window spectra; muscle activity is only one possible explanation. No muscle-artifact label or rejection is assigned.

**Local review artifacts:** all are under `data/derivatives/sub-s1/`, excluded by the existing Git rule. `raw_quality_windows.tsv` contains 13 window definitions (8 columns); `raw_quality_metrics.tsv` contains 858 channel-window records (10 columns); `raw_quality_overview.png` shows SD, median-window spectra and a fixed first-window 0.25 s excerpt; `raw_quality_traces.png` shows all 13 ten-second excerpts for Fp1/Fpz/Fz/Cz/PO4/EOG1/EOG2. These are technical QC artifacts, not final research figures. Trace selection covers frontal/central sites, the conspicuous posterior channel and the two ocular labels; numeric metrics cover every channel. Per-window median centering and vertical offsets (700 microvolt-equivalent in the multiwindow plot; 800 in the short excerpt) are display-only. No figure-based source subtraction or filtering occurred. Full waveforms of all remaining channels were not visually assessed.

**Verification:** window bounds, shape/finiteness, unique channel-window keys and total inspected samples were checked. Both TSVs were read back and all serialized fields compared with their in-memory records. Both PNGs were opened and visually inspected. The initial read-only pass and subsequent artifact-generation command agreed on the window metrics. Output creation refused pre-existing target paths; source files and earlier derivatives were not modified. The work used temporary in-memory Python commands rather than a new pipeline script/test suite; the formula, exact ranges, metrics and estimator settings above record the procedure. No dataset-wide scan/hash or additional participant analysis was performed.

**Next decision:** use these observations together with the channel and boundary reviews to specify reference/channel roles, line-noise handling, filtering/resampling, boundary support and artifact/ICA review. Do not derive rejection thresholds from this small set of samples or equate numerical validity with clean data. A retained-trial assessment and post-processing comparison remain future work. This bounded baseline inspection is complete; the preprocessing method and scientific inclusion remain unapproved.

## Preprocessing specification and pending decisions

**Initial specification review on 2026-11-10 (coefficient-only):** P1 section 2.8, the preceding channel/boundary/raw-QC evidence, installed MNE 1.13.2 source and its official API documentation were compared. That review calculated only coefficients and theoretical responses, without filtering waveforms or creating derivatives. The subsequently authorized [synthetic candidate validation](#synthetic-preprocessing-candidate-validation) is recorded separately below. Scientific settings remain unadopted.

### Source targets and proposed implementation contract

The source-supported targets remain E2/E3: 512 Hz, an ICA preparation branch with 1 Hz high-pass and 50 Hz notch, average reference, manual muscle screening and infomax blink-component review; a separate 0.1-100 Hz analysis branch receiving the compatible ICA solution/artifact decisions; feedback epochs -1.5 to +3 s. The original digital designs, precise notch treatment in the analysis branch, reference membership and human decisions are not recovered. Targets are not evidence that a library default reproduces BrainVision Analyzer.

The following contract is a **proposal for a documented Python method-level replication**, conditional on researcher acceptance. It neither claims recovered acquisition settings nor authorizes applying all choices automatically.

| Decision area | Concrete candidate / alternatives | Required before use |
| --- | --- | --- |
| Channels and calibration | Candidate: use the 64 scalp-style labels as the provisional EEG set, retaining EOG1/EOG2 separately as unverified auxiliary signals outside the scalp reference/ICA fit. Retain MNE's EEGLAB unit conversion as an explicitly unverified format assumption; do not apply another scaling factor or physical-amplitude rejection threshold. Alternative: obtain source calibration/wiring before dependent operations. | Accept or corroborate the role/unit assumptions; retain original labels and raw metadata. No EOG physiology or polarity is established. |
| Reference and montage | Candidate: apply average reference explicitly to the agreed retained scalp set, with identical channel ordering/membership in both branches. Keep exported template-linked coordinates for qualified sensor displays, not individual anatomical claims. | Review suspected bad channels before fixing membership. No PO4/P5 exclusion follows from the sampled SD/offset. A channel/reference change after fitting requires reassessing ICA compatibility; interpolation remains undecided. |
| Candidate discontinuities | Candidate: process nine native half-open blocks `[b_i,b_(i+1))` using the eight original internal Start Epoch positions plus recording ends, with `b_i` assigned to the next block. Retain all samples initially; carry original sample/trial keys. Alternative: recover upstream segmentation, or define evidenced uncertain intervals before exclusion. | Accept the split convention as a processing assumption, not recovered acquisition truth. Check edge support for the selected operations. Do not fit a MAT-clock correction, insert guessed elapsed time, or treat a raw duration of 1 as a gap length. |
| Resampling | Candidate: independently resample each accepted block from 1,024 to 512 Hz using polyphase processing with `window=('kaiser', 5.0)`, `pad='reflect'`, before branch-specific filters. Installed MNE source supports this explicit candidate. FFT resampling or recovered original settings remain alternatives. | Validate anti-alias response, edge behavior, lengths, joins and event mapping before use. Native event/sample references remain immutable; save block-local and output coordinates plus rounding residuals. A nearest-grid rule at 512 Hz can shift an odd native sample by 1/1024 s; tie handling and duplicate-event checks must be explicit. The initial specification had no resampling test; see the subsequent [candidate validation](#synthetic-preprocessing-candidate-validation). |
| Two branches and line noise | Fork from the same agreed resampled/source-reference state. ICA branch targets 1 Hz high-pass; analysis branch targets 0.1-100 Hz. Both must retain compatible channel/reference definitions. Candidate: retain a documented 50 Hz notch in both branches, marking the analysis-branch interpretation as unresolved in the original description. | Filter family, cutoff convention, order/transition widths, notch width/phase/padding must be settled after the design comparison below. Do not cascade the 1 Hz ICA high-pass onto the 0.1 Hz branch. Do not automatically add 100/150 Hz notches from raw-QC peaks; reassess residual noise and intended passband first. |
| Artifact screening | Plan manual review of relevant continuous data before and after ICA, preserving intervals, channel involvement, rationale and trial impacts. Sampled QC supplies inspection leads only. | Define a reproducible review protocol and responsible human review before rejection. Keep extra ratings and all trial IDs; do not reuse the unmapped supplied bad-trial list or infer exclusions from the 13 sampled windows. |
| ICA candidate | Explicit `method='infomax'`; standard (`extended=False`) and extended Infomax remain alternatives because the paper does not specify the variant. Candidate scope is one participant-level fit across retained blocks/tasks, with common channels/reference; separate task fits would require a different justification. Use a recorded RNG seed, iteration limit and convergence check. | Agree on variant, fit scope and numerical settings before fitting. Determine numerical rank after actual reference/channel decisions; 64-channel average-referenced data have at most rank 63, not necessarily exactly 63. Do not silently retain 66 components or use an arbitrary variance threshold. |
| ICA transfer and epochs | Transfer only after matching channels/order, reference, scaling and relevant spatial rank. Blink removal needs component evidence and human judgment; keep EOG-derived scores provisional. Preserve source trial IDs through transformed coordinates and later epochs. | No automatic component deletion from EOG names or default scores. Confirm filter/resampler/wavelet support near boundaries and record retention by task/feedback. Physical timing claims remain marker-locked and qualified unless independently calibrated. TFR baseline/frequency/ROI choices remain the later E4/E5 review. |

The [MNE ICA API](https://mne.tools/stable/generated/mne.preprocessing.ICA.html) and installed `preprocessing/ica.py` were checked for algorithm selection and rank behavior. Its default is FastICA, which is not the paper's stated algorithm. The current environment has no `sklearn` module; the installed fit path requires it for FastICA, while Infomax uses MNE's implementation. This is not evidence that Infomax fitting has been tested, and no package was added. The [Raw API](https://mne.tools/stable/generated/mne.io.Raw.html) and installed `filter.py`/`io/base.py` informed the resampling candidate; resampling must be performed per accepted block rather than assuming ordinary annotations isolate every operation.

### Executed filter-design comparison

Two illustrative families were designed at 512 Hz to expose the cutoff/support tradeoff, **not to select a filter**. FIR candidates use `create_filter(None, 512, l_freq, h_freq, method='fir', phase='zero', filter_length='auto', fir_window='hamming', fir_design='firwin', l_trans_bandwidth=..., h_trans_bandwidth=...)`. For the ICA candidate, `(l_freq, h_freq, l_trans_bandwidth, h_trans_bandwidth)=(1, None, 1, 'auto')`; for analysis, `(0.1, 100, 0.1, 25)`.

| Candidate | Actual coefficients | Centered half-support | Selected theoretical gain |
| --- | --- | --- | --- |
| ICA FIR | 1,691 | 1.650390625 s | -6.0722 dB at 0.5 Hz; -0.0319 dB at 1 Hz |
| Analysis FIR | 16,897 | 16.5 s | -6.0725 dB at 0.05 Hz; -0.0318 dB at 0.1 Hz; -0.0283 dB at 100 Hz; -6.0327 dB at 112.5 Hz |
| ICA IIR comparison | Fourth-order Butterworth high-pass, SOS, forward/backward interpretation | No finite FIR-style support; transients were not tested in this initial coefficient comparison | -6.0206 dB at the specified 1 Hz corner after two passes |
| Analysis IIR comparison | Fourth-order Butterworth band-pass prototype, SOS, forward/backward interpretation | Band-pass transformation and two passes change effective order/response; no safe margin inferred | -6.0206 dB at each specified 0.1/100 Hz corner after two passes |

IIR coefficients used `create_filter(None, 512, l_freq, h_freq, method='iir', phase='zero', iir_params=dict(order=4, ftype='butter', output='sos'))`. Response calculation used SciPy `freqz` for FIR and `sosfreqz` for IIR: `20*log10(abs(H))` and `40*log10(abs(H))`, respectively, the latter representing forward/backward amplitude. Both FIR arrays were symmetric within `rtol=0, atol=1e-15`. Design/response commands exited 0 without reading recordings or filtering waveforms. Notch, resampler and cascaded responses were not evaluated.

**New implementation constraint:** the candidate blocks have durations 1852, 437, 73, 941, 363, 311, 235, 356 and 24 seconds. The analysis FIR spans 33 seconds (`(N-1)/512`), longer than the last block; every sample of that block is within 16.5 seconds of an edge. The previously recorded 0.166-second epoch-to-boundary distance is also much smaller than this support. Padding cannot reconstruct unavailable neighboring signal. This does not by itself justify rejecting the block or selecting IIR; it requires explicit design/edge-effect evaluation. Notch/resampling and later wavelets may add further support requirements. FIR half-support is not an adopted epoch exclusion margin.

**Cutoff interpretation matters:** MNE's [filter-design documentation](https://mne.tools/stable/generated/mne.filter.create_filter.html) distinguishes FIR passband edges from transition-center attenuation and IIR corner parameters. Thus simply passing the paper's numbers as `l_freq`/`h_freq` does not establish matched transfer functions. A different transition width or IIR design can change temporal smearing, attenuation and boundary effects. Recover original filter specifications when possible; otherwise compare responses, transients and relevant retention consequences as explicit Python deviations before adoption. The present designs establish these differences, not equivalence or suitability.

### Decision gate and verification requirements

The initial authorization covered synthetic candidate validation; a later authorization permitted [bounded actual-signal diagnostics](#bounded-real-signal-candidate-diagnostics), **not final adoption or a full EEG pipeline**. Evidence and recommendations follow below. Final choices must still specify channels/reference, calibration assumptions, block convention, exact resampling/filter/notch settings, padding and treatment of short/edge regions. The initial coefficient-only review created no script or derivative; the later diagnostic script does not implement a production EEG pipeline.

Constant/impulse/tone, short-context, resampling and event-coordinate diagnostics have now run within the scope below. Combined-chain and actual-signal diagnostics were subsequently tested within the [bounded scope](#bounded-real-signal-candidate-diagnostics). Final branch/reference compatibility, scientific epoch support and ICA rank/convergence/component decisions remain unvalidated. Neither candidate success nor an unresolved provenance question automatically decides these dependent gates.

## Synthetic preprocessing candidate validation

**Executed on 2026-11-10:** [scripts/validate_preprocessing_candidates.py](../scripts/validate_preprocessing_candidates.py), against `eeb70a8` plus the uncommitted preparation reviews and this new diagnostic script. Environment: MNE 1.13.2, NumPy 2.4.6, SciPy 1.17.1. Inputs are generated waveforms and sub-s1 SET fields `urevent`, `event`, `pnts`, `srate`, `chanlocs`, `ref`, plus the events TSV. No FDT samples or whole-recording EEG were read in this task. Earlier raw-QC observations remain historical evidence.

```bash
uv run --locked python -B scripts/validate_preprocessing_candidates.py
# Optional local artifacts; refuses to overwrite either existing output:
uv run --locked python -B scripts/validate_preprocessing_candidates.py --write
```

Execution used the existing `.venv/Scripts/python.exe -B` directly, without environment synchronization or dependency changes. The default command prints results without writing files. The successful `--write` run created ignored local `data/derivatives/sub-s1/preprocessing_candidates.json` (design settings, coefficient-count/padding summaries, measurements and source-coordinate checks) and `preprocessing_candidates.png` (response/error diagnostics). The script and the numeric summaries below preserve reproducibility without committing local artifacts. All thresholds in this diagnostic are comparison tolerances, not artifact/trial rejection rules.

### Filter responses and short-block behavior

The earlier four designs were supplemented by a second-order Butterworth analysis prototype and two 50 Hz notch candidates. All use MNE `filter_data(..., phase='zero', pad='reflect_limited')` at 512 Hz. FIR uses Hamming/firwin; IIR uses SOS forward/backward filtering. The notch FIR uses `l_freq=[51]`, `h_freq=[49]`, transition widths 0.5 Hz each (stopband 49.5-50.5 Hz); it has 3,381 taps and 3.30078125 s half-support. The IIR notch uses a second-order Butterworth band-stop prototype with corners 49/51 Hz. These have different bandwidth/corner interpretations, not matched transfer functions.

For a known 240 s signal, the central 24 s were filtered independently and compared with the same portion filtered with its long context. The input combines 0.05/0.2/6/50 Hz components and a linear trend; 6 Hz amplitude is 1 arbitrary unit. Doubling reference context to 480 s changed results by at most 2.67e-12 RMS. This reference is known synthetic context, not a claim about unavailable EEG outside a block.

| Candidate | RMS difference, entire 24 s | RMS difference, central 12 s | Unit-step residual exceeds 0.01 up to |
| --- | ---: | ---: | ---: |
| ICA FIR, 1 Hz | 0.026158 | 4.32e-16 | 1.252 s |
| ICA IIR, order-4 prototype | 0.016887 | 7.84e-9 | 1.207 s |
| Analysis FIR, 0.1-100 Hz | 0.222984 | 0.021497 | 12.518 s |
| Analysis IIR, order-4 prototype | 0.072951 | 0.026665 | 12.080 s |
| Analysis IIR, order-2 prototype | 0.104188 | 0.015399 | 8.389 s |
| 50 Hz FIR notch | 0.011640 | 4.81e-16 | No exceedance in this test |
| 49-51 Hz IIR notch, order-2 prototype | 0.009550 | 2.43e-14 | 0.156 s |

The step measure is the maximum absolute distance from a unit step for which `abs(filtered_step - DC_gain * input_step) > 0.01`. It is not a validated settling criterion for EEG. An impulse-relative threshold alone concealed small-amplitude slow tails, so both impulse and step measurements are retained. No notch-step exceedance does not imply no notch ringing. IIR's estimated padding lengths (491, 821, 993 and 399 samples for ICA, analysis order 4/order 2, and notch) are implementation choices, **not safe edge margins**; the installed MNE `_iir_pad_apply_unpad` explicitly pads then calls SciPy with internal `padlen=0`.

**Confirmed numerical behavior:** all synthetic outputs were finite with preserved length; all impulse peaks stayed at zero delay. Center-compensated FIR and forward/backward IIR phase at 4-8 Hz was within 1e-8 rad of zero; independently fitted 6 Hz gain agreed with coefficient response within 1e-5. Zero phase still permits influence before a transient and around both block edges. The analysis FIR's 33 s span exceeds the last block's 24 s, leaving no point outside its 16.5 s edge support. Its relatively large short-context error supports withholding it as the default short-block choice. IIR reduces whole-window error in this example but does not consistently improve central-window error or eliminate slow tails. Shortening FIR or changing cutoff widths would change the intended response; the lower-order IIR is an explicit alternative, not a recovered original setting.

At 0.1 Hz the FIR analysis candidate is about -0.032 dB, whereas both IIR candidates are -6.021 dB after two passes. Their low-frequency differences therefore cannot be attributed solely to numerical quality. At 50 Hz the FIR notch is -52.41 dB and IIR notch -164.79 dB, but at 49/51 Hz their attenuation is approximately -0.02 versus -6.02 dB. These point measurements do not certify attenuation across drifting line noise. No 100/150 Hz notches were added. The [MNE filter API](https://mne.tools/stable/generated/mne.filter.filter_data.html) and installed code define the tested phase/padding semantics; the original BrainVision designs remain unknown.

### Boundary interpretation and resampling diagnostics

The metadata recheck reproduced nine proposed blocks and the eight internal Start Epoch records; their source rows, sample positions and earlier signal observations remain in the [boundary review](#boundary-provenance-and-current-annotation-coverage). Seven are pause-enclosed and one separates the task markers. Empty `bvtime`, Comment codes and raw duration 1 do not establish physical gaps, removed samples or complete detection of all discontinuities. The proposed half-open block convention is still a processing assumption. A synthetic 100-unit jump produced joined-versus-separate filter differences of approximately 50-59 units near the join for the high-/band-pass candidates. Separating known candidates prevents this cross-junction mixing, but replaces missing context with padding and does not certify continuity inside each block.

Three 1024-to-512 Hz candidates were evaluated independently on 32 s unit tones, a nonperiodic analytic waveform, a two-block unit step and impulses at even/odd native samples:

| Candidate | Explicit anti-alias design/padding | Gain at 260 Hz (alias 252 Hz) | Gain at 506 Hz (alias 6 Hz) | Join-difference extent above 1e-6 on the unit step |
| --- | --- | ---: | ---: | ---: |
| Default polyphase candidate | Kaiser 5, 41 taps, 256 Hz cutoff; `pad='reflect'` | -7.63 dB | -68.53 dB | 0.01758 s |
| Longer polyphase alternative | `firwin(161, 230, fs=1024, window=('kaiser', 8.6))`; `pad='reflect'` | -92.92 dB | -109.02 dB | 0.078125 s |
| FFT comparison | `window='boxcar'`, `npad='auto'`, `pad='reflect_limited'` | -112.85 dB | -171.81 dB | 24 s (entire tested half-recording) |

Tone amplitude/phase were fitted over the central 24 s, avoiding 4 s at each end. All tested 4/6/8/50/100 Hz gains were within 0.003 dB of unity. These are sampled frequencies, not a certified minimum stopband attenuation. The 260 Hz example concerns the upper retained/ICA spectrum; its 252 Hz alias is outside the later 100 Hz analysis passband. The 506 Hz example addresses possible theta aliasing. Whether any residual alias is consequential depends on source high-frequency amplitude, which this task did not measure. The longer filter's 230 Hz cutoff is an explicit additional bandwidth restriction, not a paper parameter.

For `sin(2*pi*6.13*t + 0.2) + 0.01*t`, interior RMS error versus exact output-grid values was 1.05e-4, 8.69e-6 and 1.81e-5, respectively; maximum first/last approximately 0.1 s error was 0.01149, 0.01379 and 0.0000563. FFT was better at this example's endpoints while its step influence was nonlocal: neither metric alone ranks all signals. Finite polyphase support provides an interpretable neighborhood (20 or 80 native samples per side); reflection still assumes an unobserved continuation. All output lengths were 16,384 for 32 s input, with finite values; impulse peaks were within half an output sample of the expected coordinate. See the [MNE resampling API](https://mne.tools/stable/generated/mne.filter.resample.html) and installed `_prep_polyphase` for the tested implementation.

**Digital event transform confirmed for the inspected data:** every proposed block start and length is even at 1024 Hz. The block-local candidate rule is `round_to_even((native_sample - block_start)/2) + block_start/2`; it retains immutable native keys and assigns a junction sample to the next block. All 1,704 TSV samples equal SET event latency minus one. Their transformed coordinates were in their corresponding block, strictly ordered and collision-free; residuals were -1/1024 s (437), zero (858), +1/1024 s (409). Expected total length is 2,351,104 samples. Synthetic counterexamples show that adjacent events can collide and a last odd sample can round out of a block; these must be checked, not silently clamped. No source event was rewritten. Earlier TSV/SET/MNE agreement is retained; this task rechecked TSV/SET and synthetic resampling rather than loading MNE EEG again. Physical marker latency, MAT-clock differences and duration semantics remain O11/O12.

### Channel assumptions and recommendation awaiting adoption

**Additional metadata fact:** the first 64 exported labels equal the installed `biosemi64` standard montage name set; the final labels remain EOG1/EOG2 and all SET types remain empty. This corroborates a provisional scalp/auxiliary split, not wiring or electrode geometry. The [earlier channel review](#single-participant-channel-unit-and-reference-review) remains the evidence for the reader's 1e-6 conversion and template-linked coordinates. BioSemi's [CMS/DRL explanation](https://www.biosemi.com/faq/cms&drl.htm) supports distinguishing the acquisition feedback loop from a later software reference; it does not identify the reference or physical scaling of this converted export.

| Basis | Recommended candidate or unresolved choice | Impact before adoption |
| --- | --- | --- |
| Paper targets | Retain 512 Hz, separate 1 Hz ICA / 0.1-100 Hz analysis branches, 50 Hz ICA notch and average reference. | Nominal targets are supported; the exact transfer functions, analysis-branch notch and processing history are not. |
| Python filter candidates | Prioritize the order-4 SOS analysis alternative for further chain/edge evaluation; retain order 2 as a sensitivity alternative and the long FIR as a response comparator. The 1,691-tap ICA FIR and 3,381-tap FIR notch are bounded-support candidates. | This prioritization follows synthetic behavior, not proof of source equivalence. Decide cutoff meaning and notch bandwidth first; IIR's lower whole-window error is not universal superiority. Do not turn measured tails into automatic exclusions or discard the 24 s block. |
| Python resampling candidate | Prefer evaluating the 161-tap polyphase alternative for localized support with stronger measured suppression above the new Nyquist frequency. | Accept its 230 Hz cutoff assumption and longer boundary neighborhood, or retain another justified anti-alias design. Default polyphase and FFT remain documented alternatives; no universal attenuation requirement has been adopted. |
| Roles, units and boundaries | If explicitly accepted, use 64 provisional scalp channels for reference/ICA, preserve the two auxiliaries separately, retain the reader's conversion without extra scaling, and process nine candidate blocks independently. | Physical calibration/EOG wiring and boundary provenance remain unresolved. No amplitude threshold, channel exclusion, interval correction or auxiliary component rejection follows from this proposal. |

**Status at the end of the synthetic-only review:** actual-signal chain/order/QC and output-coordinate checks were pending authorization. Those checks were subsequently performed within the [bounded real-signal scope](#bounded-real-signal-candidate-diagnostics). Final setting agreement, branch/reference/scaling compatibility, scientific epoch and wavelet support (including the previously recorded 0.166 s clearance), actual rank, ICA convergence, component review and trial retention remain separate downstream requirements.

**Execution verification:** a fresh default read-only run reproduced the entire saved JSON exactly. A repeated `--write` exited nonzero with the intended overwrite refusal and left both generated artifacts unchanged. Script syntax, 100 local links/anchors across this mapping and the roadmap, retained B/M/E/S/O identifiers and Git whitespace checks passed. The generated figure was visually inspected. No dataset-wide integrity check was performed.

The candidate behavior checks are complete within their synthetic/metadata scope; scientific suitability and Stage 5 are not complete. No original/previous derivative data, environment, reference, EEG samples or trial decisions were changed. Researcher choices above remain pending final adoption.

## Bounded real-signal candidate diagnostics

**Executed on 2026-11-10, after separate researcher authorization for bounded actual-signal diagnostics.** [scripts/diagnose_eeg_candidates.py](../scripts/diagnose_eeg_candidates.py) reuses the preceding candidate specifications; this is not adoption of a preprocessing pipeline. Working tree: `eeb70a8` plus the preceding uncommitted reviews/synthetic diagnostic and this script. Installed Python, MNE, NumPy and SciPy versions are recorded in the local JSON. All 66 channels were retained in their imported reference. No re-reference, ICA fit/application, channel/trial exclusion, event correction or analysis-ready EEG export occurred.

### Read scope and diagnostic definitions

The script opens sub-s1 lazily and reads bounded arrays; all candidate signal processing stays in memory. Inputs are the existing raw-quality window table, linked-trial table, original event/SET metadata and external FDT. Three earlier representative-window centers were rounded to whole native seconds and expanded to 96 s within their proposed blocks. The entire last 24 s and 24 s on each side of each of the eight candidate junctions were also inspected. Unique coverage was **672 s / 4592 s (14.634%)**; this is not a full-recording QC certificate. Supplemental checks and the deterministic rerun revisited the same samples.

| Diagnostic window | Zero-based native interval, stop exclusive | Duration | Events in window |
| --- | --- | ---: | ---: |
| S1-50, REW | [907264, 1005568) | 96 s | 34 |
| S4-50, PUN | [2862080, 2960384) | 96 s | 36 |
| S8-50, PUN | [4446208, 4544512) | 96 s | 37 |
| Last block | [4677632, 4702208) | 24 s | 11 |

Boundary windows are `[b-24576, b+24576)` at the eight positions already preserved in the [boundary provenance table](#boundary-provenance-and-current-annotation-coverage). They are diagnostic crops, not certified continuous records. Existing source and derived inputs were not overwritten.

```bash
uv run --locked python -B scripts/diagnose_eeg_candidates.py
# Optional metrics/figure only; refuses to overwrite either existing output:
uv run --locked python -B scripts/diagnose_eeg_candidates.py --write
```

Execution used the existing `.venv/Scripts/python.exe -B` directly, without syncing/changing the environment. New ignored `data/derivatives/sub-s1/real_signal_candidates.json` contains channel-wise distribution/spectral summaries, candidate differences, coordinates and read scope; `real_signal_candidates.png` contains diagnostic spectra/envelopes/differences. **Neither stores EEG waveform arrays or an analysis-ready derivative.** The default command only prints measurements.

The complete comparison is 3 branches x 3 resamplers x 2 orders in each of the four windows: ICA FIR, analysis IIR4 and IIR2; default polyphase, 161-tap polyphase and FFT; resample-then-filter versus filter-at-1024-then-resample. Each branch includes the previously defined FIR 50 Hz notch after its high-/band-pass. Analysis-branch notch placement is still a Python assumption. No average reference was introduced to make a candidate look cleaner.

Channel quantiles, median, MAD, SD, extrema, repeated adjacent values and flatness use each entire diagnostic window. Spectral comparisons use its central half, with 4 s Hann Welch windows, 50% overlap, constant detrending and density scaling. Integrals use trapezoidal integration over 4-8, 49.5-50.5, 99.5-100.5 and 200-250 Hz; the 50 Hz flank comparison uses mean density over 47-49 and 51-53 Hz. The central-half choice is a comparison convention, **not an approved edge margin**.

Temporal diagnostics use [SciPy spectrogram](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.spectrogram.html) with explicit 2 s Hann windows, 0.125 s hop, constant detrending and density scaling, without added boundary samples. The 4-8 Hz integral is averaged across Fz/F1/F2/FCz/FC1/FC2. This smooth diagnostic cannot validate the paper's Morlet transform, -300/-200 ms baseline or 250-500 ms FMtheta measurement. No feedback-condition average, scientific FMtheta estimate or statistical test was produced. All comparisons are between candidate procedures, not errors against physiological ground truth.

### Voltage, channel and interference observations

**Confirmed reader behavior; physical calibration still unconfirmed:** direct read-only little-endian float32 FDT reads (16 samples x 66 channels at each window start), scaled by 1e-6, exactly matched MNE values. This corroborates decoding/scaling, not the export's physical voltage calibration. Values below are **microvolt-equivalent**. Large DC offsets alone neither establish a unit error nor justify excluding a channel. A shared scaling factor cancels in within-channel power ratios; physical and channel-specific calibration remain outside that observation.

All sampled channels were finite and non-flat. Maximum adjacent-repeat fraction was 0.000611; low repetition and absence of flat traces do not rule out brief saturation or other artifacts. Largest scalp SD varied with context: F7 508.9 (S1-50), PO4 170.3 (S4-50), FC5 289.7 (S8-50), PO4 131.8 (last24). Thus the earlier 10 s leads did not identify every channel needing review. P5 medians were -21666.5, -23335.2, -24991.8 and -25231.2 microvolt-equivalent, respectively. EOG1 SD ranged 211.9-272.5 and EOG2 97.2-133.2. These observations do not establish their physiological roles, polarity, wiring or suitability for automatic blink detection. No channel classification or exclusion changed.

Median scalp 50 Hz band/flank contrasts were 35.51, 28.57, 40.73 and 42.38 dB across the four windows. The 161-tap/resample-first chains reduced central-half integrated 50 Hz power by approximately 48.58-52.39 dB (median across scalp channels), while the 100 Hz peak remained: ICA FIR changed its median power by approximately 0 dB and analysis IIR4/IIR2 by approximately -6.0 dB, consistent with their specified upper corner. This is not comprehensive line-noise removal and does not authorize adding harmonic notches.

**New in-block transient requiring later artifact review:** within S4-50, a supplemental read-only adjacent-difference check found the largest median scalp change at zero-based sample **2925867 (2857.2919921875 s)**. Across the 64 scalp-style channels, all changes had the same negative sign; median magnitude was 9267.701 and maximum across all 66 channels 9570.451 microvolt-equivalent. Nearby samples included opposite-signed large changes, so this is described as a short simultaneous transient, not a verified step, acquisition cut or new boundary. The ordinary median of the scalp-median adjacent change in that window was 22.437 microvolt-equivalent. Seven-sample direct FDT reads around this location exactly matched MNE, ruling out a reader-only artifact at those samples.

This point is not one of the eight Start Epoch positions. It is 2.6416015625 s after PUN trial 60 feedback (TSV line 1031, sample 2923162, `S 80`), inside that trial's nominal [-1.5,+3] s window. The next event is TSV line 1032, `S 71`, 3.13671875 s after the transient. This temporal proximity does not identify its cause. In the representative central-half 4 s/2 s-hop Welch frames, the frame at relative [60,64) s had 504-508 Hz ROI power 58.6325 microvolt-equivalent squared; [62,66) had 0.17015. The separate [38,42) frame had 0.40111, so the largest transient is not proof that all other frames are clean. No samples/trials were removed or corrected. The supplement used `diff(x, axis=1)`, median absolute differences across the first 64 channels, source-row lookup and framewise Welch within the same S4-50 interval; it created no additional file.

### Candidate behavior on actual signals

| Comparison | Observed behavior | Interpretation / limit |
| --- | --- | --- |
| ICA FIR plus FIR notch | With polyphase161, order-dependent central ROI RMS difference was 0.00135-0.00194 microvolt-equivalent. A central 24 s crop versus its 96 s context agreed in the central 12 s to about 1e-12 RMS, but first/last-second scalp median differences were 12.36-23.54. | Bounded FIR support makes interior agreement interpretable; it does not protect edges or establish clean ICA training input. |
| Analysis IIR4 plus FIR notch | Crop-versus-context central ROI RMS differences were 2.621, 2.868 and 3.020 microvolt-equivalent in the three 96 s windows. | Short-window effects remain inside a 24 s crop; zero phase does not eliminate them. Stronger upper-band attenuation is a design property, not source equivalence. |
| Analysis IIR2 plus FIR notch | Corresponding differences were 0.701, 1.713 and 1.303 microvolt-equivalent. | Smaller central crop sensitivity in these examples, but not uniformly smaller junction effects; its weaker rolloff remains a different method. |
| Resamplers without branch filters | Default polyphase versus polyphase161 central ROI RMS differences were 1.259, 11.984, 1.383 and 1.251 microvolt-equivalent; FFT versus polyphase161 gave 1.975, 12.353, 2.200 and 1.977. | These include deliberately different retained high-frequency bandwidth and endpoint behavior; they are not pure aliasing estimates. Polyphase161 is a comparator, not a ground-truth signal. |
| S4-50 high-frequency sensitivity | Native central 504-508 Hz ROI power was 2.577 microvolt-equivalent squared, versus 0.000903-0.001654 in the other windows. After the ICA branch, 200-250 Hz ROI power was 435.14 / 246.81 / 444.37 for default polyphase / polyphase161 / FFT. | The observed transient materially affects broad-band diagnostics. The 230 Hz cutoff reduces retained upper-band content; do not equate a smoother result with proven artifact correction. |

For polyphase161, **resample-first versus filter-first** central ROI RMS differences were 0.113/0.798/0.131/1.943 microvolt-equivalent for IIR4 and 0.339/1.504/0.430/0.557 for IIR2 (S1-50, S4-50, S8-50, last24). First/last-second scalp median differences were approximately 4.53-16.89 across all three branches/windows. These are comparisons of finite implementations: filtering at different rates changes the digital design and padding, so they do not demonstrate an intrinsic failure of ideal linear filters to commute.

A coefficient follow-up confirmed that IIR4's estimated pad length is 1591/1024 = 1.5537 s at native rate versus 821/512 = 1.6035 s after resampling; IIR2 gives 1831/1024 = 1.7881 s versus 993/512 = 1.9395 s. At 200 Hz the IIR4 two-pass response is -55.58 versus -95.83 dB and IIR2 -28.13 versus -47.95 dB, despite identical nominal 0.1/100 Hz corners. These are neither safe margins nor identical transfer functions. Exact order, sample-rate-specific designs and padding must be selected together.

### Boundary, event and theta timing checks

Joined versus separate processing was compared for all eight 48 s boundary crops, using polyphase161 and each of the three branches. Separate processing uses two independent 24 s halves. **Neither policy is established as physical truth.** Differences can reflect both cross-junction mixing and padding/crop support, including outer-window effects. No gap duration, offset correction, new boundary annotation or excluded interval was inferred.

Across the eight boundaries, joined/separate differences in the preceding feedback's nominal [-1.5,+3] s window had mean ROI-channel RMS ranges of 0.532-3.423 microvolt-equivalent (ICA FIR), 4.803-27.594 (IIR4), and 6.954-27.602 (IIR2). The last boundary's corresponding values were 2.466, 10.441 and 12.330, for PUN trial 277 with the previously established 0.166015625 s window-end clearance. These in-memory slices are comparisons, not retained/rejected Epochs objects. At distances 12-20 s from the junction, ROI RMS differences remained approximately 0.218-1.009 for IIR4 and 0.026-0.133 for IIR2; FIR differences beyond 6 s were at numerical precision. No fixed exclusion margin follows from these values.

The JSON's boundary theta-envelope comparison intentionally includes all diagnostic windows centered within 12 s of the junction, including those that span it. A supplemental comparison using the same `chain` and `theta_time` functions retained only centers with `1 <= abs(t-24) <= 12`, so the 2 s Hann windows lie on one side. Relative envelope RMS differences then ranged **1.82e-5 to 2.38e-4** across boundaries/branches. At the task-transition junction 2418688, the IIR4 value changed from 1.36286 with crossing windows to 0.000134486 without them. The crossing-window result therefore must not be presented as a change in usable within-block FMtheta. This diagnostic mask did not exclude any original data or trial. The supplementary calculation was in memory and is not an added field in the original JSON report.

Across the four representative windows with polyphase161/resample-first, central diagnostic theta-envelope power ratios versus native signal were 0.999932-1.000129, correlations at least 0.99999966, and the best tested envelope lag was zero on the 0.125 s grid. Central Welch 4-8 Hz ROI power ratios across all resample-first candidates were approximately 0.99987-1.00033. These findings support limited passband/time-grid preservation. They do **not** establish millisecond neural timing, artifact-free theta, the paper's wavelet support, valid baselines or unchanged task/feedback effects. A shared artifact can be preserved just as faithfully as neural signal, and 2 s diagnostic windows cannot resolve the paper's 250 ms measurement interval independently.

All actual output arrays had half the input sample count, finite values and 1/512 s spacing: 49,152 samples for 96 s and 12,288 for 24 s. Using half-open durations preserves 96/24 s; the last output sample is one 512 Hz interval before the exclusive stop, as expected. For the 34/36/37/11 events in these windows, block/window-local rounding agreed with the global candidate rule, with no collision/out-of-bounds value and maximum error 1/1024 s. Lazy MNE annotation onsets converted back to native indices matched all 1,704 TSV samples. This extends the existing digital-coordinate check to actual bounded processing; physical event latency, MAT-clock and duration questions remain unchanged (O11/O12).

### Interpretation, verification and remaining decisions

The actual-signal tests support keeping the ICA FIR, IIR4/IIR2 alternatives and the three resamplers as characterized candidates; they do not justify a final pipeline. FIR offers finite support; IIR2 showed less short-crop sensitivity here while IIR4 suppresses upper frequencies more strongly; polyphase161 provides local support and a narrower upper band, while default polyphase and FFT preserve different upper-band content. No candidate dominates every metric or recovers the original unpublished settings.

Researcher decisions remain: exact sample-rate-specific designs/order and analysis notch; whether to accept provisional 64-scalp/2-auxiliary roles, voltage conversion and nine-block interpretation; reference membership and handling of observed channel/transient issues; and a justified boundary/artifact review policy before scientific epochs. The simultaneous in-block transient means the eight marker locations cannot serve as a complete artifact inventory. ICA and later Morlet/baseline/ROI validation still require their own evidence. No automatic high-frequency notch, re-reference, new discontinuity or rejection was introduced.

**Verification:** the first run completed numerical diagnostics and created reports but failed its final JSON round-trip assertion because interval tuples decode as lists. The script now builds interval lists; a fresh read-only run exited 0 and exactly reproduced the entire saved JSON without overwriting either report. Syntax, finite/shape checks, input-array fingerprints, direct FDT comparisons, event/time coordinates, source/existing-artifact size and modification-time preservation, and early `--write` refusal passed. The figure was visually inspected. Final checks passed for 106 local document links/anchors, preserved B/M/E/S/O identifiers, Git whitespace and exclusion of the two diagnostic reports. Size/mtime checks are not a dataset integrity hash. Synthetic diagnostics, existing EEG/behavior derivatives and raw data were preserved; no package or environment change, commit or push occurred. **Bounded diagnostic work is complete; scientific preprocessing and Stage 5 remain incomplete.**

## Focused transient and preprocessing decision review

**Executed/reviewed on 2026-11-10**, following the bounded diagnostics above. The researcher requested a focused investigation and a narrower recommendation, not another broad candidate search or pipeline adoption. [scripts/inspect_eeg_transient.py](../scripts/inspect_eeg_transient.py) reads only the already inspected S4-50 interval `[2862080, 2960384)` (96 s), reuses the existing candidate functions, and leaves every channel/sample/trial intact. Its new ignored local reports are `data/derivatives/sub-s1/transient_2925867.json` and `.png`; no EEG array is exported. Existing source/derived files and the earlier diagnostic reports are preserved.

```bash
uv run --locked python -B scripts/inspect_eeg_transient.py
# Optional exclusive QC report creation, never replacement:
uv run --locked python -B scripts/inspect_eeg_transient.py --write
```

### Transient morphology and trial relationship

**Confirmed stored-signal observation:** 103 native samples around 2925867 across all 66 channels agreed with direct read-only FDT values within floating-point rescaling tolerance (`rtol=1e-14`, `atol=1e-10` in microvolt-equivalent). This extends the earlier seven-sample agreement. The sample is at 2857.2919921875 s; it indexes the large negative adjacent change, not an established physical event onset.

For shape description only, each channel's median at -200 to -50 ms relative to that sample was subtracted. In the +/-20 ms core, scalp peak-to-peak magnitudes ranged from **7454.5 (O2) to 13323.9 (P5)**, median **12830.4 microvolt-equivalent**. Frontal and central examples were approximately 12602-13062; occipital O1/Oz were 11728/11709. EOG1/EOG2 were 11755/11517. The effect is widespread, not confined to one scalp region or the two auxiliary channels.

Within +/-10 native samples, 62/66 largest adjacent changes occurred at 2925867; FT7, T7, O1 and O2 peaked one sample earlier. Across the 64 scalp waveforms, pairwise core correlation had median **0.994735**, minimum **0.408104**: highly shared does not mean identical. The equal-weight spatial-mean component accounted for **94.981%** of baseline-adjusted core squared amplitude, computed as `64 * sum(mean_across_channels(x)**2) / sum(x**2)`. EOG correlations with that common waveform were 0.993995 and 0.942006. These are descriptive projections, not ICA, physiological EOG validation or applied average re-referencing.

The scalp-median waveform exceeded 10% of its own local absolute peak from -1.953 to +2.930 ms (6 samples, 5.859 ms including sample widths); the 5% criterion covered 7 samples / 6.836 ms. The 1% exceedances were scattered across an 84.961 ms span, where background oscillations matter. There is no single verified artifact duration: these relative thresholds describe the dominant pulse and are **not exclusion bounds**. Pre/post mean differences (-200/-50 versus +50/+200 ms) ranged -41.85 to +19.93 microvolt-equivalent across scalp channels, median -18.66, much smaller than the pulse. There was no sustained equal-value plateau in the inspected 100 ms: only F3 and PO8 each had one equal adjacent pair. This supports a brief multiphasic transient over a persistent large DC step, but does not certify absence of saturation, missing time or upstream processing.

**Event relationship:** PUN trial 60 feedback is sample 2923162 (`S 80`, original urevent 1048 `S 20`), so the large change is **+2.6416015625 s** after its marker. The nominal inclusive [-1.5,+3] s window is `[2921626,2926234]`; the change lies inside it but outside the direct 250-500 ms scoring interval. Original urevents within +/-5 s contain choice/rating/feedback markers only; none identifies a new boundary or independently measured audio onset.

P1 section 2.5 and SET `BIDS.gInfo.TaskDescription` describe 2 s of feedback followed by a 1 s reinforcer. For this negative PUN feedback, the nominal noise period would be `[2925210,2926234]`; the transient is about 0.642 s into it. This is **protocol-based timing**, not acoustic measurement. The embedded metadata repeats the protocol rather than supplying independent acquisition evidence. It makes noise-related electrical or movement effects plausible possibilities, but does not identify their cause. The existing duration/MAT-clock limitations remain in force. A late transient also cannot be dismissed solely because the final ROI is earlier: acausal processing and wavelet support require review before declaring an epoch unaffected.

### Evidence for possible causes

| Possibility | Evidence and limit | Current status |
| --- | --- | --- |
| Shared reference/common electrical path | Widespread synchrony, same-sign dominant change, high common-component fraction and both auxiliaries involved are consistent with a shared contribution. BioSemi's [CMS/DRL documentation](https://www.biosemi.com/faq/cms&drl.htm) explains common-mode signal and software referencing, but identifies neither this export's reference nor a fault. | Shared signal structure confirmed; physical reference/CMS/DRL or other electrical cause unconfirmed. |
| Isolated scalp electrode problem | All scalp regions and both auxiliaries participate; a simple isolated-channel disturbance is less consistent with that pattern. Individual waveform differences remain, including O2 and several one-sample offsets. | A single local electrode is not supported as a sufficient explanation. Shared-contact or amplifier effects cannot be distinguished. |
| Movement/startle/muscle activity | The protocol places it in the nominal noise-delivery period; no movement, EMG, video or audio-monitor channel was recovered from the inspected files. Pulse shape and timing alone do not identify a physiological response. | Unconfirmed; no muscle/blink label assigned. |
| Recording discontinuity/export operation | No Start Epoch/boundary marker occurs here; the dominant waveform is brief and returns near its preceding level. Existing unknown upstream conversion remains. | Neither demonstrated nor ruled out; no new split, gap duration or clock correction introduced. |
| Reader-only corruption or simple flat clipping | Direct FDT agreement rules out a reader-only origin at the tested values. No sustained exact plateau was found in the local core. Hardware range/calibration and upstream data history are unknown. | Stored transient confirmed; hardware clipping or conversion mechanism unconfirmed. |

The investigation stops at these distinctions. No expanding search across participants or speculative cause assignment is required to document the limitation.

### Focused processing effects and line noise

Only three resampling-only outputs and the three established branches with polyphase161 were computed on this one window. No filter family, order or grid was added. Peak-to-peak values below are scalp medians in the +/-20 ms core; widths use each output's own scalp-median 5%-of-peak criterion in +/-50 ms. They are descriptions at different sampling bandwidths, not calibrated artifact-removal scores.

| Existing candidate | Median peak-to-peak (microvolt-equivalent) | 5% span, including sample widths |
| --- | ---: | ---: |
| Native 1024 Hz | 12830.4 | 6.84 ms |
| Default polyphase only | 7635.7 | 11.72 ms |
| Polyphase161 only | 6382.6 | 29.30 ms |
| FFT only | 7647.6 | 11.72 ms |
| Polyphase161 + ICA FIR + FIR notch | 6382.9 | 29.30 ms |
| Polyphase161 + IIR4 analysis + FIR notch | 2167.4 | 33.20 ms |
| Polyphase161 + IIR2 analysis + FIR notch | 2175.7 | 25.39 ms |

The longer resampling FIR introduces visible oscillation before and after the narrow pulse; the analysis low-pass broadens/attenuates it further. Its disappearance from high frequencies or smaller peak does not demonstrate restoration of the underlying EEG. Background and low-frequency changes preclude inferring the full affected interval from these pulse widths. The prior long-context/short-block evidence remains the relevant warning about longer tails; it was not rerun here.

Within the same S4-50 central 48 s, the spectrum of the equal-weight mean of 64 scalp channels accounts for **91.52% of mean channel power at 49.5-50.5 Hz** and **96.94% at 99.5-100.5 Hz**, using identical Welch settings. This is an algebraic common-component assessment; no re-referenced output was created. It supports evaluating the intended reference before deciding whether another notch is necessary, but does not prove that all shared power is interference or predict a final bad-channel/reference set. Earlier measurements already showed strong 50 Hz attenuation and only approximately 6 dB attenuation at the 100 Hz IIR corner.

### Metadata limits and narrowed configuration proposal

The additional read-only inspection covered root README/CHANGES, sub-s1 EEG JSON/channel TSV, SET `comments`, `history`, `etc`, `ref`, `chaninfo`, relevant `chanlocs`, `BIDS`, and event descriptions. The inspected participant EEG directory has no acquisition BDF, DAT header, wiring/calibration log or measured-coordinate sidecar. The SET references an upstream `1_revex_Raw Data.dat`; history contains EEGLAB checks/UI operations rather than its conversion chain. `BIDS.tInfo` repeats `common`, BioSemi ActiveTwo and unavailable software-filter details; the embedding is not independent corroboration of the sidecars. Per-channel types/references remain empty, EOG positions missing, TSV units unavailable, and event descriptions empty. P1 section 2.8 specifies later average reference but supplies no EOG wiring/polarity or export calibration. The [earlier channel review](#single-participant-channel-unit-and-reference-review) therefore remains unresolved in physical interpretation; source inspection is complete for this bounded scope.

**Established facts/targets:** stored 1024 Hz sampling and channel labels; tested reader conversion; digitally checked event positions; paper targets of 512 Hz, separate 1 Hz ICA and 0.1-100 Hz analysis branches, 50 Hz notch and average reference. **Explicit assumptions still required:** physical microvolt calibration; 64-scalp/2-auxiliary functional roles; which channels enter the reference; nine-block interpretation; exact digital filters/resampling and analysis-notch interpretation. EOG physiology and polarity remain unknown. This distinction permits a documented method-level replication if accepted; it does not justify claiming exact original preprocessing recovery.

The following is the **recommended configuration for researcher review**, narrowing the earlier menus without executing or adopting it:

| Operation | Primary proposal | Alternative / reason to change |
| --- | --- | --- |
| Inputs and boundaries | Preserve source units/labels/native trial keys; provisionally separate 64 scalp-style channels from EOG1/EOG2. Process the nine candidate half-open blocks independently and retain uncertainty around their edges. | Recover missing provenance first if these assumptions are unacceptable. Do not add a boundary at the new pulse; an artifact review decision is separate from a discontinuity decision. |
| Resampling | 1024 to 512 Hz, polyphase with the existing 161-tap Kaiser 8.6 / 230 Hz design, reflect padding, before branch-specific filters. | Default polyphase retains more near-Nyquist content but has weaker measured rejection; FFT has nonlocal support. Prefer the finite, explicitly bounded candidate for traceable edge handling, while accepting its additional bandwidth restriction and pulse ringing. |
| ICA preparation | Existing 1691-tap 1 Hz Hamming FIR, zero phase, 1 Hz transition; existing 3381-tap FIR 50 Hz notch, 49/51 Hz passband edges with 0.5 Hz transitions; reflect-limited padding. | Exact source settings, if recovered, take precedence. Do not choose this because the transient peak is smaller; it is a source-target-compatible, finite-support Python assumption. |
| Analysis copy | Separate 0.1-100 Hz Butterworth order-4 prototype in SOS, forward/backward, plus the same FIR notch as an explicit reading of the source's shared preparation steps. Do not cascade the ICA high-pass into it. | Order 2 is the retained sensitivity alternative if its weaker attenuation is accepted in exchange for the observed lower short-crop sensitivity. The 33 s analysis FIR is not the primary candidate for the 24 s block. Nominal IIR corners have -6 dB two-pass gain, not recovered BrainVision transfer functions. |
| Reference and artifact handling | Apply the same agreed scalp-only average-reference membership/order to both branches before ICA transfer. Review channels/intervals and the known transient before fixing the ICA training mask; retain auxiliaries outside that scalp average and fit. | No channel or trial is automatically removed. Common-component reduction alone would not certify the transient as corrected. Bad-channel/interpolation and training/rejection decisions need explicit evidence and human review. |
| 100 Hz / harmonics | Start the proposed design with the evidenced 50 Hz notch only; assess residual 100 Hz after the agreed reference and passband, including its possible effect on ICA. | A 100 Hz notch is a named additional deviation requiring evidence of consequential residual noise; less removed signal or more removed signal alone is not a selection criterion. Do not reduce the low-pass below the paper's intended range simply to hide a peak. |

Resample-first follows the paper's stated sequence and avoids changing the sample-rate-specific designs already evaluated; finite padding still makes order consequential. None of these choices resolves absolute calibration, source filter recovery or artifact origin. Exact ICA variant/rank/numerical settings are a later explicit decision, not silently supplied by MNE defaults.

### Decisions and remaining single-participant work

Before execution, the researcher must decide whether to accept the documented channel/unit/boundary assumptions; approve the primary filter/resampling/order proposal or the stated alternatives; define scalp reference membership and the channel/artifact review protocol; and determine how to handle the known transient and boundary-adjacent intervals for ICA training and eventual epochs. Options include retaining data pending review versus marking an evidenced interval for later rejection; they affect trial counts and the ICA training distribution. Neither choice is made here, and the pulse's 5% span is not a proposed rejection interval. Additional provenance is required only if the intended claim depends on recovering physical acquisition details rather than accepting a qualified implementation assumption.

Stage 5 still requires an approved, recorded configuration; reproducible single-participant two-branch implementation with coordinate/edge checks; authorized continuous QC and artifact decisions; rank/convergence checks and human Infomax component review/compatible transfer; feedback epoch construction with accounted retained/rejected trials; and the planned Morlet/baseline/frequency/ROI verification before FMtheta use. These are downstream tasks, not reasons to continue the present candidate search. Stage 6 model fitting and full-cohort execution are outside this work.

**Verification:** the focused run completed, and a fresh read-only rerun exactly matched the saved JSON. Syntax, finite/shape checks, bounded direct FDT agreement, unchanged input-array fingerprint, source/existing-report size/mtime checks, and refusal to overwrite either new report passed. The figure was visually inspected. No metadata correction, reference application, gap insertion, trial/channel exclusion, ICA, full pipeline, dependency change, commit or push occurred. The bounded investigation is complete; the cause and final preprocessing choices remain open.

## Provisionally approved two-branch trial implementation

**Authorization:** the researcher provisionally approved this configuration for sub-s1 trial processing after reviewing the synthetic, bounded real-signal and focused transient evidence. Work unit 4 is complete for trial configuration approval, **not final scientific settings**. At this two-branch implementation checkpoint, work unit 5 was authorized and work unit 6 (ICA) was not. The subsequent limited ICA authorization and execution are recorded [below](#limited-technical-ica-and-component-review). The original eleven-unit structure is retained in the [roadmap](../ROADMAP.md#stage-5-work-units).

### Execution contract fixed before implementation

1. Read the external SET/FDT lazily with the existing EEGLAB conversion (`stored values * 1e-6` to reader-scaled volts). Physical calibration and original reference remain unknown. Preserve all 66 channel names/order and all native samples.
2. Use the nine existing half-open native intervals, assigning a junction sample to the following interval. This is an approved trial **assumption**, not proof of acquisition discontinuities or complete artifact detection. Do not introduce a boundary at sample 2925867, infer gaps, or alter source annotations.
3. Within each interval, independently resample 1024 to 512 Hz with `firwin(161, 230, fs=1024, window=('kaiser', 8.6))`, polyphase and `pad='reflect'`. Keep the per-interval output length exactly half its even native length. No padding is borrowed from neighboring intervals.
4. Fork this resampled input into independent ICA-preparation and analysis copies. ICA preparation: 1 Hz Hamming/firwin FIR, 1 Hz lower transition, 1691 taps at 512 Hz, `phase='zero'`. Analysis: 0.1-100 Hz Butterworth order-4 prototype, SOS, forward/backward (`phase='zero'`). The analysis branch never receives the 1 Hz high-pass.
5. Apply the existing FIR 50 Hz notch separately to each copy: passband edges 49/51 Hz, 0.5 Hz transitions, Hamming/firwin, 3381 taps. Both temporal filters use `pad='reflect_limited'` and run independently within each whole candidate interval. Analysis-branch notch is the explicitly accepted trial interpretation of shared preparation, not recovered BrainVision design. No 100 Hz notch is added.
6. After temporal processing, subtract the instantaneous mean of the first 64 scalp-style channels from those same channels, separately in both branches. The provisional role/reference membership is an approved trial assumption. Keep EOG1/EOG2 with their branch-specific temporal processing but outside the scalp mean; physical roles and polarity remain unknown. No channel is excluded or interpolated.
7. Transform events with block-local nearest-grid ties-to-even rounding: `output_start + rint((native_sample-native_start)/2)`. Retain native samples/source rows and signed timing residuals. Require ordered, in-bounds, collision-free coordinates; never silently clamp or merge records. Preserve every existing event, including extra ratings. Both branches use one common block/event table and identical channel ordering/time grid.
8. Track the known transient as an unresolved artifact candidate with native/output coordinates and PUN trial 60 identity. Do not create an automatic BAD interval, new boundary, ICA training mask or rejected trial. No physical-amplitude threshold, ICA, component removal, epoch selection, TFR or FMtheta calculation is authorized in this unit.

This order matches the evaluated resample-first candidates and paper sequence through the later average reference. It deliberately adds the now-authorized scalp reference to the previously unreferenced diagnostics; signal differences must therefore distinguish reference effects from temporal filters. The two branches share spatial membership/reference, but their temporal spectra differ by design. The 24 s final interval remains retained with unresolved edge support; successful output construction does not certify boundary-adjacent epochs.

### Executed trial branches and technical validation

**Executed on 2026-11-10:** [scripts/prepare_eeg_branches.py](../scripts/prepare_eeg_branches.py), using the existing Python 3.11.17 / MNE 1.13.2 / NumPy 2.4.6 / SciPy 1.17.1 environment. The contract above was recorded before implementation. This is the first full sub-s1 trial branch processing, distinct from earlier bounded diagnostic crops. No other participant was processed. The source remains external/read-only; existing derivatives were preserved. No IIR2 comparison was needed or rerun.

```bash
# Creates a new trial directory exclusively; refuses an existing directory:
uv run --locked python -B scripts/prepare_eeg_branches.py --run
# Read-only verification of the already generated outputs:
uv run --locked python -B scripts/prepare_eeg_branches.py --verify
```

The actual execution used `.venv/Scripts/python.exe -B` directly, without package/environment synchronization. All outputs are under ignored `data/derivatives/sub-s1/preprocessing_trial_v1/`, totaling about 2.314 GiB:

| Output | Purpose and limitation |
| --- | --- |
| `ica_input.npy`, `analysis_input.npy` | Separate float64 arrays, shape `(66, 2351104)`, assumed reader-scaled volts. Both are provisional trial preparations, not cleaned/final analysis data. |
| `manifest.json` | Explicit parameters/order, resampler coefficients, channels/reference, blocks, units/provenance restrictions, package versions, Git HEAD and script/lock hashes. Completion requires a successful `validation.json`; partial files alone are not a successful run. |
| `blocks.tsv`, `events.tsv`, `trial_coordinates.tsv` | Common native/output coordinate system, original event fields/source rows, residuals and all feedback trial identities. The block table must accompany subsequent use; concatenated storage is not evidence of physical continuity. |
| `validation.json` | Executed technical checks; explicitly records `final_analysis_ready=false`, no ICA and no exclusions. |
| `window_qc.tsv`, `qc_summary.json`, `qc.png` | Before/after sampled signal evidence, bounded numerical rank checks, ranked pre-ICA review candidates and a diagnostic figure. |
| `artifact_screen.tsv`, `artifact_candidates.json` | Full-coverage numerical review windows and the explicitly tracked known transient. No automatic BAD annotation, training mask or exclusion list. |
| `boundary_qc.json` | Supplemental comparison of stored whole-block results against independent 24 s boundary-side crops under the same contract; not an alternative pipeline or safe-margin decision. |

Channel batches of eight retain **each entire temporal block**, avoiding artificial temporal chunk boundaries. The memory-mapped arrays are newly created outputs. Reference subtraction is performed in small time chunks only after the temporal operations; this pointwise operation does not introduce temporal padding. Auxiliary-channel hashes before/after this reference step matched for both branches in all nine blocks (18 checks). The [MNE filter API](https://mne.tools/stable/generated/mne.filter.filter_data.html) and installed implementation define phase/padding; NumPy memory mapping is only a storage choice.

| Executed check | Result |
| --- | --- |
| Filter contract | FIR lengths 1691/3381 and symmetry matched earlier designs; IIR estimated pad length remained 821 samples. This is not a safe EEG edge margin. |
| Full output shape/dtype/finiteness | Both arrays `(66,2351104)`, float64, all values finite over all samples. They are independent and numerically distinct. |
| Shared coordinates | Nine blocks; 4592 s half-open duration; spacing 1/512 s. All 1704 events and 560 feedback trials (280/task) preserved, ordered and in bounds, with no event collision. Maximum rounding residual 1/1024 s. |
| Source/MNE correspondence | Lazy MNE annotation onsets rounded to native indices matched all original event samples. Source/native references were retained rather than overwritten. |
| Average-reference invariant | Maximum absolute scalp mean over the full outputs: 6.912e-19 V (ICA), 1.313e-19 V (analysis), against a numerical zero-sum tolerance of 1e-12 V. This tolerance is not an amplitude rejection rule. |
| Auxiliary membership | EOG1/EOG2 retained; reference step left their branch-specific temporally filtered samples exactly unchanged. Roles/polarity remain unverified. |
| Independent final-block recomputation | Processing the full final 24 s again with all channels at once matched both stored outputs exactly. This also checks channel batching/reference and retention of the shortest block. |
| Bounded numerical rank | All six tests (two branches at S1-50/S4-50/S9-50) yielded scalp rank 63 using `s_max * max(shape) * eps` tolerance. Final ICA training rank is not fixed by these samples. |
| Preservation and execution controls | Source/existing-input size/mtime and output preservation checks passed. A fresh `--verify` process reproduced stored validation fields; repeating `--run` failed before data reads, as intended. No source-wide integrity hash was performed. |

### Pre-ICA candidate review and boundary limits

The original 13 ten-second QC windows were compared as raw imported signals, raw signals with the trial scalp reference only, and both stored branches. Native windows and rounded output starts can differ by at most one native sample. Spectral summaries use two-second Hann Welch windows with constant detrending and half overlap; 4-8 Hz power here is **generic per-channel QC**, not trial-locked FMtheta or TFR. The reference-only comparison prevents attributing all changes to filters.

For example, median scalp 49.5-50.5 Hz power in S1-50 was 1091.925 microvolt-equivalent squared before processing, 7.473 with reference alone, 0.01262 in the ICA branch and 0.01257 in analysis. Its 99.5-100.5 Hz values were 89.949, 0.30858, 0.30859 and 0.07742, respectively. S4-50 and S9-50 show the same qualitative separation of reference and filter effects. This does not certify physiological calibration, universal noise removal or a scientifically optimal reference; no harmonic notch was added.

A numerical pre-ICA screen covered the complete record with **575 block-contained windows**, nominally 8 s (short end fragments merged to avoid windows shorter than 4 s). It measured 30-45 plus 55-90 Hz power, avoiding the main line-noise bins, and recorded per-window scalp median and highest-channel power. The highest-channel window from each block was selected for visual review by rank, **without an amplitude threshold or rejection decision**:

| Block | Stored-time interval (s) | Highest-HF channel | Review observation |
| --- | --- | --- | --- |
| 1 | 1472-1480 | FT8 | Sustained fast activity increasing within the window. |
| 2 | 2180-2188 | FT7 | Fast bursts and sharp changes, including near 2186 s. |
| 3 | 2329-2337 | FT7 | Repeated fast fluctuation. |
| 4 | 2850-2858 | O2 | The known simultaneous transient remains prominent after reference. |
| 5 | 3575-3583 | FT7 | Fast fluctuating activity. |
| 6 | 3730-3738 | FT7 | Fast activity with branch-dependent slow variation. |
| 7 | 4137-4145 | T7 | An abrupt change near 4140 s and subsequent fast activity. |
| 8 | 4484-4492 | T8 | Fast fluctuation and isolated sharp changes. |
| 9 | 4584-4592 | T7 | Fast activity with slow/edge-dependent branch differences at recording end. |

The figure was visually inspected. Fronto-temporal fast activity is a muscle-artifact review lead, not a confirmed muscle diagnosis: electrode, movement, electrical and residual line-noise contributions are not distinguished by this ranking. A complete trained-rater continuous muscle review has **not** been reproduced. All intervals remain present; ICA training eligibility must be decided separately before fitting.

The known transient maps from native sample 2925867 to output sample **1462934**, with +1/1024 s rounding residual, block 4 and PUN trial 60 retained. In the 21-output-sample vicinity, scalp peak-to-peak values were median/max **662.4/5943.2 microvolt-equivalent** (ICA) and **434.5/3335.5** (analysis). Average referencing therefore did not establish that the event was corrected. Its JSON record explicitly leaves both ICA-training and final-epoch eligibility undecided and sets `new_boundary=false`.

**Supplemental boundary verification:** for each existing junction, a read-only command using the same script's `reference`, `filtered`, `RESAMPLER` and `coordinate` functions processed each adjacent 24 s side independently, then compared it with the stored whole-block slice. No joined-across-boundary candidate or new setting was used. The resulting `boundary_qc.json` records source/output junctions, preceding trial keys and differences. Within 3 s of the shared junction, mean six-channel ROI waveform RMS differences ranged 0 to 8.84e-13 microvolt-equivalent for ICA and 0 to 0.04893 for analysis. In the preceding nominal [-1.5,+3] s feedback windows, ranges were 5.52e-13 to 8.52e-13 and 0.01571-0.04933, respectively. Final-block comparisons were exactly zero.

These small near-junction differences compare **two methods already using the same split**, unlike the earlier joined-versus-split diagnostics. They show local-crop sensitivity, not validation against continuous physiological truth. Differences at the artificial outer crop edge remained large (for example, last junction's left crop maximum 287.15/235.26 microvolt-equivalent in ICA/analysis). The original uncertain junction meaning, 24 s support limitation and 0.166 s feedback-window clearance remain unresolved for scientific epochs/wavelets. No fixed safe interval or excluded trial is inferred.

### Work-unit outcome and ICA handoff gate

Work unit 4 is complete for provisional trial settings; final scientific settings, artifact rules and ICA decisions are not finalized. Work unit 5's **two-branch implementation, technical validation and selected pre-ICA candidate review are complete within the authorized trial scope**. This does not mean that all recording segments are cleared for ICA or that the original human screening has been replicated.

At the work-unit-5 handoff, ICA training selection, variant, seed, convergence settings and selected-input rank were pending; no ICA or exclusions had been executed. The researcher subsequently authorized the [limited technical ICA trial](#limited-technical-ica-and-component-review), which resolves that bounded execution gate without finalizing the scientific training mask or removal decisions. Work units 7-11 retain their order and are not advanced automatically.


## Limited technical ICA and component review

**Executed/reviewed on 2026-11-10 (work unit 6):** the researcher accepted work unit 5's trial implementation/technical checks and authorized a limited ICA fit and component review, explicitly withholding component removal and analysis-branch application. [scripts/fit_ica_trial.py](../scripts/fit_ica_trial.py) uses the existing ICA preparation. One fit was executed; the saved solution was then projected for bounded review, without refitting. Work unit 6 is complete for this technical trial and review only, not for final ICA adoption or trained-rater component adjudication.

**Paper versus implementation:** P1 section 2.8 specifies Infomax and trained-rater blink removal, but the inspected sources do not recover its variant, component count, seed, training mask or convergence settings. This trial uses standard Infomax (`extended=False`), not an asserted exact BrainVision reproduction. Extended Infomax remains an unexecuted alternative that changes the source-distribution model; a broader, reviewed training set is a separate alternative to the bounded sample below. Neither alternative was silently selected. The [MNE ICA API](https://mne.tools/stable/generated/mne.preprocessing.ICA.html), [Infomax API](https://mne.tools/stable/generated/mne.preprocessing.infomax.html) and installed MNE 1.13.2 `preprocessing/ica.py` / `infomax_.py` were reviewed. The ICA wrapper defaults to standard Infomax when that method is selected; the standalone Infomax function defaults to extended. The explicit argument avoids relying on this difference. FastICA is not the stated replication target.

### Trial training selection and rank

- Input: `data/derivatives/sub-s1/preprocessing_trial_v1/ica_input.npy`, read-only memory map, `(66, 2351104)` at 512 Hz. Fit only the first 64 scalp-style channels, in their saved order and average reference; retain EOG1/EOG2 as unverified auxiliary diagnostic signals outside the fit. Inherit the [approved trial preparation](#execution-contract-fixed-before-implementation) and its unresolved unit, reference, montage and nine-block assumptions.
- Select up to four evenly spaced eligible entries from the existing nominal 8 s QC windows per block (`rint(linspace(0, n-1, min(4,n)))`). Require whole windows to be at least 6 s inside a block and not overlap any of the nine previously flagged high-frequency windows expanded by 6 s, or the known transient at output sample 1462934 expanded by 6 s. This conservative **trial sampling** guard exceeds the approximately 5.03 s combined finite preparation half-support; it is not a validated physiological boundary or final epoch rejection margin.
- The preflight found no eligible window in the final 24 s block. Rather than relax the guard, the trial uses four windows from each of blocks 1-8: **32 windows, 256 s, 131072 samples** (REW 96 s; PUN 160 s). Block 9 is absent only from ICA training. All original channels, events and 560 trial identities remain in the preparation. No BAD annotation or final trial exclusion was created. Equal window counts per block do not represent their unequal durations or establish adequate coverage of all signal states.
- Concatenate already filtered windows solely as observations for instantaneous ICA; do not filter across the artificial joins or claim a continuous training time axis. `training_windows.tsv` retains native/output half-open coordinates and concatenated training indices. No decimation, amplitude rejection or task/outcome-based selection is added.
- Every selected EEG/auxiliary value was finite. Selected-channel SD min/median/max was **7.028/12.848/35.793 microvolt-equivalent**, not calibrated physical amplitude. Maximum absolute scalp mean was **5.87e-20 reader-scaled V**. Centered SVD with tolerance `largest_singular_value * max(shape) * float64_eps` (**9.06e-13**) gave **rank 63**; the largest/smallest retained variance ratio was **4018.11**. Thus use 63 components, explicitly omitting the average-reference null dimension rather than a variance-percentage rule. These checks establish numerical usability, not artifact-free or sufficient training data.

**Artifact leverage:** for each held-out high-frequency window, compute squared amplitude about the selected-training mean and compare it with the selected training total. The 2850-2858 s window containing the known transient has **3.060 times** the training per-sample energy and would contribute **8.728%** of the combined squared amplitude if appended to the 256 s sample. The nine held-out windows span **0.807-3.060 times** training per-sample energy. This is a potential-leverage diagnostic, not a measured change in ICA weights: no second fit with the transient was run. The maximum per-block screen does not find every artifact, and its rank alone is not grounds for deletion.

### Trial algorithm and executed checks

| Setting or check | Recorded result and interpretation |
| --- | --- |
| Algorithm / components | `ICA(method='infomax', n_components=63)`, `extended=False`; one participant-level trial across the selected blocks/tasks. |
| Randomness / numerical settings | `rng=np.random.default_rng(20261110)` (PCG64); `max_iter=500`; `w_change=1e-12`; `n_small_angle=None`; `anneal_deg=60`, `anneal_step=0.9`; learning rate `0.01/log(63**2)=0.0012068156915463755`; block size `floor(sqrt(131072/3))=209`; `blowup=1e4`, `blowup_fac=0.5`, `use_bias=True`. Other implementation behavior is tied to the recorded MNE version. |
| Input / runtime | No extra filtering or decimation for fitting, no reject threshold and no annotation-based rejection. Process-local BLAS thread settings were 1. Python 3.11.17, MNE 1.13.2, NumPy 2.4.6, SciPy 1.17.1; no dependency changes. |
| Numerical stopping | **136 actual logged steps**, final squared weight change **8.043209886235605e-13**, no restart; 141.0 s reported by MNE. The criterion was met, but annealing reduced the learning rate to **9.905917435090361e-10**; small updates alone do not demonstrate a stable physiological decomposition. No seed/mask stability sweep was performed. |
| Iteration-counter caveat | MNE reports `n_iter_=500` because this implementation sets `step=max_iter` when the weight-change stop rule fires. Full-precision logger arguments in `iteration_trace.json`, together with the inspected stopping code, distinguish actual numerical convergence from exhaustion. Rounded text-log zeros alone were not used. |
| Matrix / serialization checks | Mixing/unmixing matrices finite; PCA retained-variance ratio agrees with centered SVD. Manual source projection agrees with `ICA.get_sources` on 4096 samples (`rtol=atol=1e-12`). Reloaded FIF projections agree with the in-memory solution (`rtol=1e-5`, `atol=1e-7`). `ica.exclude=[]` before/after saving and reload. |
| Preservation | Training-array SHA-256 unchanged across fit. Original inputs and all prior preparation files retained their recorded sizes/mtime. These are scoped preservation checks, not a dataset integrity audit. No cleaning, channel/trial exclusion or analysis-branch application. |

### Component evidence and removal uncertainty

All **63 zero-based component IDs** have spatial maps and diagnostic scores; the three full-map figures and selected temporal/PSD review figures were visually inspected. Positions remain template-linked, not participant-measured anatomy. Scores are review aids: per-window Welch spectra (2 s Hann, 50% overlap, constant detrend) are averaged; high-frequency fraction is `(30-45 + 55-90 Hz power) / 1-100 Hz power`. EOG Pearson correlations use separately 1-10 Hz FIR-filtered 8 s windows with 2 s removed from each edge, pooled only after filtering. No filtering crosses artificial training joins. Spatial-energy fractions use the recorded frontal or temporal label subsets, not anatomical source localization.

| Review lead | Observed evidence | Status / use restriction |
| --- | --- | --- |
| IC00, IC01 | Broad anterior maps, frontal spatial-energy fractions **0.716/0.687**, low HF fractions **0.031/0.058** and slow excursions in selected traces. Pooled maximum absolute EOG correlations only **0.157/0.138**. | Plausible ocular/blink review candidates, **not confirmed blink components**. EOG wiring/polarity and repeated blink correspondence remain unverified; anterior topography alone does not authorize removal. |
| IC04, IC05, IC07, IC15 | Focal temporal maps (largest loading T8/T7/FT7/FT8); HF fractions **0.590/0.554/0.535/0.611**, temporal spatial-energy fractions **0.949/0.925/0.847/0.712**; broad fast activity in reviewed spectra/traces. | Muscle/electrode-artifact removal candidates for human review. These diagnostics do not distinguish physiological muscle from electrode/movement/electrical sources or justify deleting mixed neural activity. IC15 was added by map/PSD review rather than the initial three-score shortlist. |
| IC28, IC08, IC19 | Largest pooled absolute EOG correlations **0.373/0.366/0.257**, but largest map loadings are Iz/POz/CPz rather than a typical anterior blink map. | EOG-score leads only; **do not label/remove as blinks from this ranking**. Auxiliary signal origin remains unknown. |
| IC03, IC11, IC41 | Additional anterior-map leads were checked in their largest-amplitude selected windows; IC03/IC11 are focal rather than broad and have pooled EOG correlations at most **0.046/0.023**; IC41 at most **0.080**. | Retain as unresolved review observations, not an expanded automatic removal list. |
| IC33, IC46 and the known transient | Projection of the held-out **2850-2864 s** interval peaks at **519.97/419.21 training SD** in IC33/IC46. **53/63** components exceed 20 training SD somewhere in this interval (descriptive count only). The plotted largest deflections coincide with the known transient near 2857.292 s. | The event projects broadly into this trial solution; there is no evidence that removing a small component set corrects it. The cause, PUN trial 60 eligibility and artifact interval policy remain open. No new boundary or trial rejection. |

The initial `review_shortlist.json` ranks EOG, temporal-HF and transient leads; it is not the human-adjudicated exclusion list. `focused_component_review.json/png` adds bounded frontal/temporal and transient review using the saved solution, without refitting. Component signs/scales are arbitrary and IDs belong only to this solution. No trained-rater agreement or final component classification has been established.

### Reproducibility, outputs and next decision

New results are isolated under ignored `data/derivatives/sub-s1/ica_trial_v1/`: `settings.json`, `training_windows.tsv`, `training_holds.json`, `fit.log`, `iteration_trace.json`, `trial-ica.fif`, `components.tsv`, `heldout_component_diagnostics.json`, `review_shortlist.json`, three full-map PNGs, `candidate_review.png`, `focused_component_review.json/png`, and `validation.json`. Existing outputs are not overwritten. The fit script was uncommitted against Git HEAD `eeb70a8d77290eed1783e763b2f2bad2b4baf8c6`; `settings.json` preserves the executed fit-script SHA-256 `bd4998e1ae9daa829fc35b1206d5e4278d7019614c83d096c4b0a4a646ea0c0d`. The subsequent saved-model review entry point has its own script hash in its JSON; the fit was not repeated after that addition. No commit is claimed as proof of execution.

Git Bash execution, using the existing environment (not a request to rerun):

```bash
OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/fit_ica_trial.py --run
# Project the saved solution for the bounded follow-up; never refits:
OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/fit_ica_trial.py --review-saved
```

Both entry points refuse to overwrite their existing output targets. No second fit was needed after the earlier tool-usage interruption; the first run had completed and its saved validation was recovered. Final checks passed for script syntax, unchanged executed fitting code reconstructed against its recorded hash, saved-model channel order and empty exclusion list, all selected-window guards, both overwrite-refusal paths without output changes, source/prior-file size/mtime preservation, 113 local document links/anchors, all eleven roadmap units, Git whitespace checks and ignored ICA output paths. These checks did not rerun the fit or synchronize the environment.

**Historical work-unit-6 handoff (subsequently addressed for the authorized four-component copy below):** the researcher needed to decide whether this limited sample/standard-Infomax solution is suitable for a further trial or whether a specifically justified broader reviewed training set or alternative variant is needed. The present sample omits block 9, underrepresents some long blocks and retains unreviewed signal states; it is not a final training mask. Keep the transient out of this trial's training only; final epoch treatment is a separate unresolved decision. Choose explicit component IDs only after reviewing the evidence and uncertain/mixed sources; no IDs are approved here. Before any authorized transfer, recheck channel membership/order, scaling, scalp reference and spatial rank compatibility of the two branches, preserve EOG auxiliaries, and verify intended-removal effects and residual artifacts on a new analysis copy. Changing reference/channels invalidates an assumption of straightforward transfer. Epoch/window/trial decisions remain work unit 8, and TFR/FMtheta remains work units 9-10. Numerical convergence does not complete Stage 5.

## Saved-ICA physiology review and temporary removal comparison

**Executed/reviewed on 2026-11-10:** at the researcher's request, [scripts/review_ica_components.py](../scripts/review_ica_components.py) reused the saved ICA solution for visual review and **separate single-component ablations in memory**. No refit, combined-removal experiment, final cleaned signal, new trial rule or scientific FMtheta result was produced. This is additional decision support after work unit 6; it does not complete work unit 7. The [training selection, rank and convergence evidence](#trial-training-selection-and-rank) remains unchanged and is not duplicated here.

### Figures and comparison design

Outputs are isolated under `data/derivatives/sub-s1/ica_component_review_v1/` (ignored). All PNGs were visually inspected; current-task draft axes were refined for readability and the transient panel extended to show its actual feedback-relative position. These presentation changes did not replace the numerical result table. The original fit and preprocessing outputs are preserved.

| File(s) | What to inspect |
| --- | --- |
| `all_63_topomaps.png` | All 63 zero-based components in one 7x9 grid. Each map is divided by its own absolute peak; signs/scales are arbitrary. Colors compare within-map morphology, not between-component amplitude. Positions remain template-linked. |
| `IC00_review.png`, `IC01_review.png`, `IC04_review.png`, `IC05_review.png`, `IC07_review.png`, `IC15_review.png` | Each includes topomap, strongest-PTP training-window source trace, mean within-window Welch PSD, 1-10 Hz EOG/source traces with prior pooled correlations, anterior signal before/after removal, and median diagnostic feedback theta. The selected source trace highlights an excursion and is not claimed to be a typical random window. Exact coordinates are in `representative_windows.tsv`. |
| `training_distribution.png` | Actual 32 training-window locations and candidate holds, on nine separately scaled time axes. It makes the lack of block-9 training and unequal duration coverage visible. |
| `feedback_theta_changes.png` | Per-window, single-component removal changes; panels have different vertical scales. Do not rely only on the median overlay in the dossiers. |
| `transient_projection_and_residual.png` | All-component transient projection, largest source traces, residual scalp peak after each separate removal, and PUN trial 60 theta through +3 s. |
| `feedback_review_selection.tsv`, `removal_effects.tsv`, `review_metrics.json` | Trial IDs/coordinates, all numerical before/after results, settings and reconstruction/preservation checks. |
| `component_assessments.tsv` | Review classifications and limitations for all 63 IDs. Only the six requested components received detailed removal comparisons; the other 57 are explicitly not adjudicated. |

**Temporary transfer checks:** the two saved arrays retain identical 66-channel order, sample count and source scaling convention; their first 64 channels share the stipulated average reference. The sampled analysis-copy rank is 63, and the scalp mean remains numerically zero. Single-component removal subtracts its sensor-space back-projection, including the fitted pre-whitening scale, while preserving the residual PCA dimension and PCA mean. Agreement with [MNE `ICA.apply`](https://mne.tools/stable/generated/mne.preprocessing.ICA.html#mne.preprocessing.ICA.apply) on independent memory copies was checked for all six IDs using `n_pca_components=64`; maximum absolute difference was **7.05e-19 reader-scaled V**. No-removal reconstruction differed by at most **5.69e-19 V**. EOG channels were never modified. This validates the implemented projection, not the scientific appropriateness of removal.

**Feedback sampling:** choose 16 evenly spaced eligible trial rows per task, with eligibility based only on fitting a +/-8 s diagnostic crop inside the same block with a further 6 s block-edge guard; add PUN trial 60 as a separate known-transient case. There are **32 time-distributed windows plus one special case**. Store every selected task/trial/sample coordinate. These are inspection windows, not a retained-trial set; no excluded trial list or outcome-based selection was introduced. They do not cover every trial, boundary or physiological state.

**Theta proxy:** diagnostic fourth-order Butterworth 4-8 Hz SOS forward/backward filtering (`sosfiltfilt`, odd default padding), Hilbert squared magnitude, then mean across Fz/F1/F2/FCz/FC1/FC2 and **[250,500) ms** from the digital feedback sample. The [SciPy API](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfiltfilt.html) and installed implementation informed this diagnostic. No Morlet transform, baseline division/dB normalization, valence contrast or hypothesis test was performed; this is **not the paper's FMtheta estimator**. Reducing the diagnostic crop from +/-8 s to +/-6 s changed central power by at most **0.0141% before / 0.0165% after** removal across these cases. This bounds this particular crop sensitivity, not the original boundary-policy uncertainty.

### Per-component judgment and signal changes

Power change is `100 * (after/before - 1)`, calculated per time-distributed window; the table reports median and range across 32 windows. The anterior removed-RMS ratio uses the eight Fp/AF channels over [-1.5,+3) s and compares the RMS of the removed contribution with the original signal RMS. It is **not a percentage of independent variance explained**; components can cancel, and removing one can increase observed power. Signal changes alone cannot identify neural versus artifactual energy.

| Component / recommendation | Physiological evidence and uncertainty | Theta power change: median [min, max] | Median anterior removed-RMS ratio |
| --- | --- | --- | --- |
| IC00: **Further review** | Broad anterior map and slow excursions support an ocular possibility; pooled max absolute EOG r=0.157 does not corroborate a confirmed blink source. Substantial frontal and window-specific theta changes leave mixed-source loss unresolved. | **-0.35% [-63.50%, +23.93%]** | **63.95%** |
| IC01: **Further review** | Anterior low-frequency pattern, but pooled max absolute EOG r=0.138 and uncertain correspondence. Removing frontal excursions is visible, but cannot establish that only artifact was removed. | **-3.46% [-48.45%, +20.81%]** | **56.29%** |
| IC04: **Recommend removal, provisionally** | T8-focused map, sustained fast activity, HF fraction 0.590; max absolute EOG r=0.134. Converging spatial/spectral evidence favors a muscle/electrode artifact, with small sampled frontal effects. Exact origin and mixed activity remain uncertain. | **+0.10% [-2.04%, +2.75%]** | **0.79%** |
| IC05: **Recommend removal, provisionally** | T7-focused map, fast activity, HF fraction 0.554; max absolute EOG r=0.045. Same qualified artifact interpretation; not proven physiologically pure. | **+0.20% [-1.99%, +1.40%]** | **0.35%** |
| IC07: **Recommend removal, provisionally** | FT7-focused map, broad fast spectrum, HF fraction 0.535; max absolute EOG r=0.067. Small sampled frontal effect supports consideration for removal, not universal safety. | **+0.26% [-2.41%, +2.83%]** | **0.67%** |
| IC15: **Recommend removal, provisionally** | FT8-focused map and fast bursts, HF fraction 0.611; max absolute EOG r=0.086. Same qualified artifact interpretation; origin and generalization remain unresolved. | **+0.15% [-0.48%, +1.24%]** | **0.33%** |

These are review recommendations, **not an approved exclusion list**. No component received a definitive physiologically-clean/keep classification from these limited observations. The remaining 57 IDs are labeled further review because only their overall maps/prior scores were inspected, not because all require another automatic investigation. Unknown EOG origin/polarity, template coordinates, the short/unbalanced training sample, omission of block 9 and absence of stability/human-rater validation continue to limit physiological claims. In particular, a small sampled theta change does not prove preservation of all neural activity; the four recommended components were tested separately, not jointly.

### Transient and decision boundary

The known output sample 1462934 is **2.642578125 s after PUN trial 60 feedback** at stored time 2854.650390625 s. It lies inside the proposed +3 s epoch, but outside the 250-500 ms diagnostic interval. The +3 s figure distinguishes the early theta proxy from the later transient and its filter spread; the early peak must not be attributed to the transient from temporal proximity alone.

Projection reproduces the previously observed broad distribution (IC33/IC46 about 520/419 training SD; 53 components above the descriptive 20-SD level in the 14 s inspection interval). Removing IC00/01/04/05/07/15 individually leaves **96.46%, 99.01%, 100.01%, 99.79%, 100.08%, 99.95%** of the analysis-copy maximum absolute scalp amplitude in the 21-sample transient vicinity, respectively. The named candidates therefore do **not** resolve this transient. This does not establish that every conceivable ICA intervention must fail; it supplies no basis for deleting many components to force the event away. Its cause, final artifact handling and PUN trial 60 eligibility remain separate open decisions.

**Decision pending at this review checkpoint (see the subsequent [authorized joint removal](#authorized-four-component-removal-and-analysis-copy)):** consider the provisional IC04/05/07/15 recommendations against the figures; leave IC00/01 pending more specific ocular/mixed-source judgment. Any accepted combined cleaning requires its own authorized residual-artifact and signal-preservation checks on a new copy. Existing analytical arrays and the saved model's `exclude=[]` remain unchanged. No trial was rejected, and no final cleaned signal was saved.

**Reproduction:** run `OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/review_ica_components.py` from Git Bash in the project root using the existing environment. It refuses an existing review directory. `review_metrics.json` preserves the original execution hash/settings; presentation-only script refinements are distinguished in `presentation_checks.json` and the final verification record. No dependencies, README setup instructions or study scope changed. Final verification passed: 198 separate comparisons (33 windows x 6 components), numerical table/summary agreement, ten inspected figures, 63 explicitly scoped assessments, unchanged saved-model hash and empty exclusion list, original/prior-preparation size/mtime preservation, overwrite refusal, syntax, 116 internal links/anchors, eleven roadmap units and Git whitespace/ignore checks. `verification.json` records these checks and the final script hash.

## Authorized four-component removal and analysis copy

**Executed/reviewed on 2026-11-10 (work unit 7):** the researcher explicitly selected **IC04, IC05, IC07 and IC15 together**, retained **IC00/IC01** because of possible frontal low-frequency signal loss, and requested a new analysis copy with before/after checks. This supersedes the preceding review's pending removal decision for this saved solution only. [scripts/apply_ica_cleaning.py](../scripts/apply_ica_cleaning.py) implements the authorized operation. The original trial ICA, prior arrays and source data remain unchanged; no refitting was performed.

### Applied operation and technical validation

- Use the saved `ica_trial_v1/trial-ica.fif` and the existing 0.1-100 Hz analysis branch. Confirm the first 64 channel names/order, inherited scale and scalp64 average reference. Subtract the **joint sensor-space back-projection** of zero-based IDs `[4,5,7,15]`; preserve the fitted PCA mean and residual dimension. No extra filter, resampling, interpolation, reference change or component selection is introduced. EOG1/EOG2 are copied exactly.
- Process spatially in 16384-sample chunks without changing time coordinates or treating chunk edges as physiological boundaries. Output is a new float64 array of **66 x 2351104 samples at 512 Hz**, covering all original stored samples. All output values are finite. No source trial, channel or event is dropped.
- Agreement with MNE `ICA.apply(..., exclude=[4,5,7,15], n_pca_components=64)` on an independent memory copy has maximum absolute difference **9.22e-19 reader-scaled V**. Across the entire recording, reprojecting cleaned data gives maximum removed-source magnitude **2.72e-13 ICA units** and maximum retained-source difference **7.39e-13 ICA units**. This checks retention of IC00/IC01 and every other unselected component, not just their omission from a list. Saved-model `exclude=[]` and its SHA-256 remain unchanged; the applied list belongs to the new output manifest.
- In 8 s probes from blocks 1, 4 and 9, numerical rank changes **63 to 59**, as expected after removing four independent components. Maximum absolute scalp mean after removal is **1.25e-19 V**. Rank reduction is an intended consequence, not a reason to refit 63 components on the cleaned copy.
- EOG samples are exactly unchanged across the full record. The derived block, event and trial-coordinate tables are byte-identical copies: **1704 events and 560 trial identities** retained. Reopened output agrees with the operation at every block's first/last 16 samples. Original/prior-file sizes and modification times were preserved; this is not a whole-dataset integrity audit.

### Joint-removal signal comparison

Reuse the preceding [diagnostic definition and sampling](#figures-and-comparison-design): 32 time-distributed feedback windows plus PUN trial 60 separately, unchanged ROI, anterior channel set, +/-8 s diagnostic context and [250,500) ms theta interval. This is bandpass/Hilbert diagnostic power without baseline correction, not the paper's final Morlet/FMtheta estimate. No numerical acceptance threshold was invented after observing the results.

| Check | Observed joint-removal effect |
| --- | --- |
| Six-channel frontal-midline 4-8 Hz power, 32 windows | Median **+0.885%**, range **-4.708% to +5.248%**. Removed theta contribution / original theta RMS: median **2.530%**, maximum **4.662%**. |
| Anterior 8-channel signals over [-1.5,+3) s | Removed contribution / original RMS: median **1.151%**, range **0.439-3.962%**. Before/after anterior-mean waveform correlation: median **0.999959**, minimum **0.999091**. |
| PUN trial 60, early [250,500) ms theta | **+0.845%**; this early interval is separate from the later transient. |
| Diagnostic context sensitivity | Changing +/-8 s to +/-6 s context changes central power by at most **0.0141%** across before/after cases. This does not resolve the original block-boundary interpretation. |
| Temporal-channel HF power on the same 32 ICA-training windows | Median changes in (30-45 + 55-90 Hz) Welch power: **T8 -91.59%, T7 -97.00%, FT7 -64.74%, FT8 -45.23%**. This confirms substantial attenuation where the selected maps are concentrated; it does not establish artifact-free signals or pure muscle-source identity. |

The inspected waveforms and bounded metrics show small frontal/early-theta changes alongside substantial temporal HF attenuation. They do not show the large early-theta changes previously observed for IC00/IC01 removal. This supports proceeding to **feedback-epoch QC**, not a claim that all neural activity, task contrasts or all 560 trial measurements are unaffected. Components can cancel, so removed-contribution RMS is not independent variance explained and power can increase after removal. Remaining ocular-like anterior activity is expected because IC00/IC01 were deliberately retained; physiological source identity remains uncertain.

Six diagnostic epoch previews preserve stored-sample coordinates: **REW 1, REW 146, PUN 1, PUN 143, REW 221 and PUN 60**. The first four are distributed examples from the existing inspection set; REW 221 adds the largest absolute theta-change case; PUN 60 shows the known transient. Previews use **[-1.5,+3) s**, no baseline subtraction, and are figures only. They are not final Epochs objects, a retained-trial dataset, or an adopted inclusive/exclusive endpoint convention for work unit 8. All three comparison figures were visually inspected.

### Residual transient and preserved flag

The known transient remains at native sample **2925867**, output sample **1462934**, and **+2.642578125 s** relative to PUN trial 60 feedback. In the 21-sample vicinity, maximum absolute scalp amplitude changes from **3006.28 to 3001.17 microvolt-equivalent**, leaving **99.830%** of its former peak. It remains visible in both anterior waveforms and the later diagnostic theta trace. The current cleaning therefore does not resolve it.

`artifact_flags.json` preserves its coordinates, task/trial and source-flag provenance, with `new_boundary=false`, `trial_excluded=false` and `final_epoch_eligibility='undecided'`. The existing ICA training non-selection is recorded separately. No automatic BAD interval, boundary or rejection rule was introduced; no cause is inferred.

### Outputs and feedback-epoch readiness

All new files are under ignored `data/derivatives/sub-s1/analysis_ica_cleaned_v1/`:

| File | Role |
| --- | --- |
| `analysis_cleaned.npy` | Authorized joint-removal analysis copy, about 1.16 GiB; full time axis and all 66 channels retained. It is not a final QC-approved dataset. |
| `manifest.json`, `validation.json` | Operation, source model/hash, explicit retained/removed IDs, channel/unit/reference/block assumptions and executed checks. Completion requires `technical_checks_passed` in validation. |
| `blocks.tsv`, `events.tsv`, `trial_coordinates.tsv` | Identical derived coordinates accompanying the new array; source arrays/tables remain untouched. |
| `artifact_flags.json` | Known transient retained for epoch QC without exclusion. |
| `feedback_comparison.tsv`, `comparison_summary.json`, `temporal_hf_comparison.tsv` | Paired numerical diagnostics and summaries. |
| `joint_feedback_comparison.png`, `representative_epoch_comparison.png`, `transient_comparison.png`, `epoch_preview_selection.tsv` | Visual comparisons and exact preview selection. |

Reproduce with the existing environment from Git Bash: `OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/apply_ica_cleaning.py --run`. The script refuses an existing output directory; no package synchronization is required. Existing `preprocessing_trial_v1` and `ica_trial_v1` remain independently reusable.

**Historical unit-7 handoff (construction and bounded QC subsequently completed below):** unit 7 is complete for the approved four-component application, technical validation and bounded residual/signal review. The data and preserved coordinates are ready to start **work unit 8: feedback epoch construction and QC**. Before final epoch retention, specify the [-1.5,+3 s] endpoint/sample convention, handle existing block edges and filter support explicitly, inspect the flagged PUN trial 60 and residual artifacts, and record trial-wise status/reasons and task/feedback counts. These decisions belong to epoch QC and are not grounds to halt its independent design/inspection. No final retention/exclusion decision, physical onset calibration or full trained-rater screening is implied. TFR/baseline/ROI-method questions remain work units 9-10, and Stage 5 as a whole remains incomplete.

## Feedback epoch construction and quality review

**Executed:** 2026-11-10, sub-s1, work unit 8. [Implementation](../scripts/create_feedback_epochs.py) reads the authorized `analysis_ica_cleaned_v1` copy and verified linkage tables; outputs are separate in `data/derivatives/sub-s1/feedback_epochs_v1/`. This completes construction and bounded technical/descriptive QC, not final scientific trial acceptance. IC04/05/07/15 remain removed and IC00/01 retained. No additional ICA, filtering, baseline correction, trial/channel rejection, TFR or FMtheta extraction was performed.

### Epoch coordinates and integrity

The paper's E3 window is **-1.5 to +3 seconds**. The explicit Python convention includes both endpoints: at 512 Hz, offsets `-768 ... +1536`, **2,305 samples**, feedback at index **768**, source slice `[:, feedback-768:feedback+1537]`. Exact original software endpoint behavior is not recovered. The array is float64 `(560, 66, 2305)`, with the cleaned copy's complete channel order and two unverified auxiliary channels. All source samples are retained without transformation. Reader-scaled voltage and scalp/reference/boundary assumptions remain those of the approved trial pipeline; no physical onset calibration is inferred.

Each epoch preserves participant, task, trial, feedback valence/consequence, native/output sample, resampling residual, source TSV row, marker, SET event index and MNE annotation index. The input event/linkage records and unique task/trial keys were cross-checked. All **REW 1-280 and PUN 1-280** are accounted for, in that array order. Original durations and MAT intervals were not used to change event coordinates or window length.

| Task / feedback | Archived epochs | Signal-review candidates | Final excluded |
| --- | ---: | ---: | ---: |
| REW positive: gain 10 cents | 162 | 28 | 0 |
| REW negative: gain 0 cents | 118 | 20 | 0 |
| PUN positive: noise avoided | 164 | 24 | 0 |
| PUN negative: noise delivered | 116 | 32 | 0 |

**Executed checks:** every saved epoch/channel was read back and exactly compared with the corresponding source slice, feedback-center sample and shared half-open slice. Payload SHA-256 matched the extraction stream; all samples were finite. A first-epoch comparison with the installed public `mne.Epochs` API (`baseline=None`, `proj=False`, `detrend=None`, no rejection) agreed exactly on data and times; see [MNE endpoint documentation](https://mne.tools/stable/generated/mne.Epochs.html). This was an endpoint check, not an EEG/EOG classification decision. Prior input/model/derivative and protected original-file size/mtime checks were unchanged; no full original-dataset hash was computed. `validation.json` preserves these results. The final `verification.json` records AST, ID/count/time-axis, six source/QC spot rechecks and a late-impulse PSD regression check after presentation changes.

Excluding +3 seconds would instead give **2,304 samples**, ending at **2.998046875 s**, with all shared samples identical. Using the fixed inclusive-window screening references, no review-flag classifications changed. Nevertheless, the maximum channel-wise PTP and RMS differences were **20.9545%** and **4.3813%** (relative to the inclusive values). The endpoint-sensitive PUN 25/P5 example has a sharp excursion at the +3 s sample, visible in the read-only surrounding signal. The endpoint was not changed to suppress it. Detailed comparisons are in `endpoint_comparison.json` and `additional_qc_cases.json`.

### Boundary and artifact review

**No epoch crosses any of the eight inherited internal processing boundaries.** Sixteen epochs are within the descriptive 6 s block-edge review margin: REW 218, 219, 271, 272, 280; PUN 117, 118, 162, 163, 201, 202, 231, 232, 277, 278, 280. The closest is PUN 277: 84 unused samples remain after its final included sample within the block; the next boundary coordinate is **85 samples / 512 = 0.166015625 s** after that sample. Zero crossings do not establish adequate filter/wavelet support. The nine-block interpretation remains a processing assumption, and 6 s is inspection prioritization, not a validated safe margin or rejection rule.

Channel-by-trial diagnostics comprise PTP, SD, RMS, maximum adjacent-sample change, stationary high-frequency power (30-45 plus 55-90 Hz), and its fraction of 1-100 Hz power. Anterior-eight mean PTP and demeaned anterior/EOG1/EOG2 Pearson correlations provide descriptive auxiliary evidence. EOG role/polarity and physical calibration remain unverified; waveforms are labeled microvolt-equivalent. High-frequency activity alone cannot distinguish muscle from electrode, motion or transient artifacts.

For each scalp channel and task separately, log10 PTP/step/HF values are centered on their median and divided by `1.4826 * MAD`. Any scalp score >5 marks an epoch for review; anterior-mean PTP uses the same within-task calculation separately. These are project diagnostic choices, not original rejection rules, absolute-voltage thresholds or false-positive-controlled tests. Task-wise references also do not establish between-task signal comparability. Common or persistent artifacts can remain unflagged.

**QC implementation correction:** ordinary 1,024-sample Welch windows with 512-sample overlap omitted the final 257 samples of these epochs. Before delivery, stationary PSD QC was corrected to average Hann-window PSDs starting at `0, 512, 1024, 1281`, adding an end-anchored window; half-open comparisons end-anchor at 1280. This covers the late PUN 60 transient, although Hann weighting still downweights exact endpoints. Only current-task QC was recomputed; epoch samples were unchanged. The superseded intermediate HF count was 38; the final count is **41**. A synthetic impulse at epoch index 2200 gives zero power under the incomplete coverage and nonzero power under the corrected method. PTP/step checks independently cover all samples. This is stationary spectral QC, not a time-frequency or FMtheta analysis.

| Review flag | Epochs (overlap allowed) |
| --- | ---: |
| Relative amplitude candidate | 49 |
| Abrupt-change candidate | 67 |
| High-frequency candidate | 41 |
| Anterior-excursion candidate | 3 |
| Known transient | 1 |
| Union of signal candidates | 104 (REW 48; PUN 56) |
| Block-edge proximity | 16 |
| Union of all review flags | 114 |

The 446 unflagged epochs are **not certified clean**. Distribution/heatmap figures cover every epoch/channel; individual visual review is bounded to the recorded representative examples, not a trained-rater assessment of all trials. Unflagged REW 3/PUN 42 still show anterior excursions and sharp auxiliary-channel activity. PUN 34 shows a large AF7 excursion (maximum scalp PTP **4016.5095 microvolt-equivalent**); REW 97 shows a sharp F7 change/plateau (maximum scalp PTP **1713.0504**, maximum adjacent step **294.9701 microvolt-equivalent**) and elevated HF activity. Their causes are unconfirmed. All six QC figures were visually inspected. Selection reasons and additional cases are preserved in their tables/JSON, rather than treated as exclusion decisions.

### PUN 60 and downstream decisions

The known transient at output sample **1462934** is **2.642578125 s** after PUN 60 feedback sample **1461581**. It lies in exactly one feedback epoch. Residual maximum scalp PTP is **3329.6406 microvolt-equivalent**, and maximum adjacent-sample change is **1454.7632 microvolt-equivalent**. It receives amplitude, step, HF, anterior and known-transient flags. Correlations with uncertain EOG channels do not identify its cause. Its ICA-training non-selection, artifact flag and final-trial eligibility remain separate fields; no boundary or rejection was introduced.

The transient is 0.357421875 s before the epoch end, 0.642578125 s after the proposed +2 s transform-output crop and 2.142578125 s after the proposed +0.5 s ROI end. Being outside a later crop does not ensure absence of convolution contamination. Wavelet/taper support, padding, baseline and the intended ROI must be established in work unit 9 before interpreting its potential influence; no transform was executed and neither contamination nor an unaffected ROI has been demonstrated.

**Decision gate:** all 560 epochs are archived, with **zero final exclusions and final retention undecided for every trial**. Original bad-trial MAT indices remain unapplied because participant/trial correspondence is unvalidated. Do not automatically reject all 104 signal candidates or all 16 edge cases. Options for researcher review are to retain flagged trials pending support/trace review, or exclude specifically evidenced trials under a documented rule with task/feedback counts; the latter changes available data and potentially condition balance. Boundary support, residual anterior activity, the known transient and other marked excursions require use-specific assessment. Existing IC00/01 retention is preserved, not reopened by these flags.

**Readiness:** work unit 9 can proceed to method/axis/kernel-support validation without resolving every trial decision first. Work unit 10 scientific TFR/FMtheta use requires justified boundary/artifact handling and explicit final retention, in addition to E4/E5/O7/O8 settings. Work unit 8 construction and bounded QC are complete; final scientific acceptance and Stage 5 completion remain pending.

### Epoch artifacts and reproducibility

All outputs below are in the separate ignored `data/derivatives/sub-s1/feedback_epochs_v1/` directory:

| Artifact | Role |
| --- | --- |
| `epochs.npy`, `times.npy`, `manifest.json` | Unrejected array/time axis, explicit assumptions, input protection records and script/version provenance. |
| `epoch_metadata.tsv`, `epoch_qc.tsv`, `condition_counts.tsv` | Full trial/event correspondence, separate flags/training overlaps/final status and condition accounting. |
| `channel_epoch_qc.tsv`, `channel_summary.tsv`, `screening_reference.json` | 36,960 channel-epoch records, channel summaries and exact relative screening references. |
| `qc_summary.json`, `endpoint_comparison.json`, `validation.json`, `verification.json` | Counts, endpoint effects, executed integrity and final targeted checks. |
| `epoch_quality_distribution.png`, `channel_trial_qc.png`, `epoch_flag_overview.png` | Full-epoch QC distributions and flag coverage. |
| `representative_epoch_qc.png`, `visual_review_selection.tsv` | Ordinary and suspect examples with exact selection reasons. |
| `pun60_transient_epoch.png`, `additional_qc_cases.png`, `additional_qc_cases.json` | Known-transient, non-transient HF and endpoint-sensitive follow-up. |

Git Bash execution from the project root: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/create_feedback_epochs.py --run`. The command refuses an existing output directory before reading/writing data; it is not an overwrite or resume command. The current run's manifest retains the initial epoch-generation script hash and corrected-QC provenance. Source data and all earlier derivative/model files were preserved; no dependencies, ICA settings, trial-exclusion rules or original timing values were changed.

## Time-frequency settings and support validation

**Reviewed/executed: 2026-11-10, work unit 9.** Unit 8 is accepted as complete within its planned technical/bounded-QC scope; final trial acceptance remains separate. This review prioritizes the core FMtheta outcome for the December 2026 completion target. It rechecked P1 sections 2.8-2.10, C5 and installed MNE 1.13.2, and executed [synthetic/coordinate checks](../scripts/validate_tfr_settings.py). No actual EEG samples were loaded or transformed, no ICA/filter settings changed, and no trial was excluded. Baseline code revision was `eeb70a8`; the new validation script is uncommitted, with its hash in output provenance.

### Original settings and unresolved implementation details

**Paper:** [P1 sections 2.8-2.10](https://onlinelibrary.wiley.com/doi/full/10.1111/psyp.14235) specify time-domain baseline subtraction (-1500 to -1400 ms), a 20-sample cosine-square taper, complex Morlet wavelets with `m = f / sigma_f = 7`, reported frequencies 0.22-50 Hz at 0.22 Hz spacing, then a -300 to +2000 ms crop. Power is normalized in dB against mean -300 to -200 ms power. The FMtheta target averages 4-8 Hz and 250-500 ms across Fz/F1/F2/FCz/FC1/FC2. The regression method instead fits pointwise standardized slopes before averaging its channel/frequency/time matrix; averaging power first is not an equivalent regression. Original artifact handling uses manually marked intervals and trained-rater ICA review, not a published numeric voltage threshold. These are replication targets, not verified settings of the supplied missing intermediates.

**Source:** C5 L27-29 describes channel/time/frequency/trial arrays and normalization in the script. L100-109 calls `bslcorrWAMat_div` separately for each participant, channel, trial and frequency, followed by `10*log10`. Thus the calling scope supports **trial/channel/frequency-specific normalization**, refining the earlier E5 uncertainty; the missing helper still prevents confirming its divisor, endpoint behavior or exceptional-value handling. L64-65 uses frequency indices 7:12 and time indices 283:411; L96-98 uses baseline indices 1:53. L119-132 selects already-normalized bins. The declared `freq_a=1`, `freq_b=25` is not an axis definition. Relevant code excerpts and the file hash are recorded in `technical_review.json`; MATLAB was not executed.

**Availability/Open:** the publisher Appendix S1 link was retried on this date and again returned HTTP 403. The inspected `code/eeg` and `code/Data/eeg` directories each contain only `sdfsdf.txt`; a targeted `.m` search still finds no wavelet implementation or baseline helper. No original power arrays, physical frequency/time vectors, taper placement/formula, wavelet truncation/normalization, DC correction or convolution padding were recovered. Do not continue expanding the source search merely to avoid recording these limitations.

### O7 frequency and time-axis findings

Taking the printed 0.22 Hz sequence literally gives `0.22 * arange(1, 228)`: **227 frequencies ending at 49.94 Hz**. Its physical 4-8 Hz subset contains **18 bins, 4.18-7.92 Hz**, while positions 7:12 are **1.54-2.64 Hz**. This contradicts treating the C5 index comments as an axis for that full vector. C5 may refer to a selected/regridded export, but that is unverified. Neither invent six equally spaced theta bins nor label this eighteen-bin candidate an exact recovered axis. Frequency-grid spacing also is not wavelet spectral resolution: under the Gaussian convention `sigma_f = f/7`.

The candidate uses physical inclusive time masks on the existing 512 Hz coordinates:

| Operation | Actual first/last time (s) | Samples | Zero-based epoch indices |
| --- | --- | ---: | --- |
| Time-domain mean subtraction | -1.5 / -1.400390625 | 52 | 0:51 inclusive |
| Power baseline | -0.298828125 / -0.201171875 | 51 | 615:665 inclusive |
| Theta time ROI | +0.25 / +0.5 | 129 | 896:1024 inclusive |
| Optional displayed crop | -0.298828125 / +2 | 1178 | 615:1792 inclusive |

Applying C5's one-based indices directly after this physical crop would shift its ROI to **0.251953125-0.501953125 s** and baseline to **-0.298828125 to -0.197265625 s**. Conversely, cropping from the nearest sample to -0.3 (**-0.30078125 s**) makes 283:411 match 0.25-0.5 and 1:53 span -0.30078125 to -0.19921875. This is a plausible explanation of the 129/53 counts, not recovered export provenance. The proposal prioritizes stated physical windows (51 power-baseline samples); nearest-endpoint 53-sample normalization is an explicit alternative requiring a decision. Trial IDs and original epoch samples remain unchanged under either choice.

### Proposed Python calculation and bounded alternatives

**Recommendation for researcher approval, not an adopted analysis:** initially compute the six named scalp ROI channels and eighteen literal-grid theta frequencies, preserving the trial/channel/frequency/time tensor. This targets the core outcome without claiming a full broadband Figure 3 replication. Do not require 0.22 Hz results to start a justified theta-only implementation.

1. Work on a copy of each archived epoch; subtract its channel-wise 52-sample time-domain baseline mean. The stored epoch remains unchanged.
2. Apply the explicit test taper: twenty samples **at each end**, with weights `sin(linspace(0, pi/2, 20))**2` on the left and reversed on the right; interior weights are one. This is a cosine-square-equivalent edge ramp, but edge allocation and endpoint weights are **Python assumptions**.
3. Use `mne.time_frequency.tfr_array_morlet(..., sfreq=512, freqs=0.22*arange(19,37), n_cycles=7, zero_mean=True, use_fft=True, decim=1, output='complex', n_jobs=1)`, then squared complex magnitude. The full epoch is convolved before any output crop. MNE uses finite +/-5-sigma kernels and linear convolution with implicit zero extension; do not introduce circular FFT wraparound or silently reflect data. [MNE API](https://mne.tools/stable/generated/mne.time_frequency.tfr_array_morlet.html) and installed `time_frequency/tfr.py` L145-179 were checked. Under the usual Gaussian amplitude convention, `sigma_t=7/(2*pi*f)` maps the printed m to `n_cycles=7`; the original implementation is still not established by that algebra.
4. For every trial/channel/frequency, compute `B = mean(power[..., baseline_times])` and `D = 10*log10(power/B)` pointwise. Check finite positive baseline and power; do not silently insert an epsilon or turn failure into exclusion. This reconstructs the paper description and C5 calling scope, not the missing helper itself. MNE `mode='logratio'` alone would produce log10 ratios, so dB requires the factor ten.
5. Average **dB values** across the six channels, eighteen frequencies and 129 ROI samples for each trial, retaining identifiers and flags. Do not average voltages across electrodes before transforming, average trials before normalization, or take a logarithm after ROI averaging. Preserve pointwise data if later original PE regressions are attempted; those require their own model/trial prerequisites.

The alternative `zero_mean=False` (unmodified complex Morlet) was also tested; on the specified synthetic signal its maximum complex difference relative to peak was **1.73e-11**. It has the same support, so it does not solve padding or missing-axis questions. Reflect padding was evaluated only as a synthetic sensitivity alternative, not chosen as physiological continuation. Shortening cycles/support merely to fit low frequencies would change the method and is not recommended. Broader frequency output or a code-compatible six-bin axis awaits separate justification; no extra candidate search is required for the core proposal.

### Kernel support and epoch compatibility

| Frequency | Kernel samples | Half-support (s) | Fits 2305-sample epoch? |
| --- | ---: | ---: | --- |
| 0.22 Hz | 25,927 | 25.318359375 | No |
| 2.42 Hz | 2,357 | 2.30078125 | No |
| 2.64 Hz | 2,161 | 2.109375 | Yes, with substantial edge dependence |
| 4 Hz sensitivity endpoint | 1,427 | 1.392578125 | Yes |
| 4.18 Hz candidate minimum | 1,365 | 1.33203125 | Yes |

MNE rejected the 0.22 Hz test as longer than the input. Numerically padding a 4.5 s epoch to accept a 50.6 s kernel cannot recover the absent low-frequency evidence, and the existing 24 s final block is shorter than that kernel. The complete reported broadband grid is therefore not a supported direct transform of the present epochs under this candidate.

For the theta candidate, the union of kernel input coordinates for the power baseline is **[-1.630859375, +1.130859375] s**; for the ROI, **[-1.08203125, +1.83203125] s**. The first baseline point needs 67 samples before the epoch; the +2 s display endpoint needs 170 samples after it. At exactly 4 Hz these requirements would be 98 and 201 samples, respectively. Early ROI convolution itself lies inside the epoch, but its dB denominator inherits baseline-edge assumptions. At 4.18 Hz the earliest baseline's missing kernel taps account for about **8.85e-11** of total kernel squared magnitude; that is not an error bound for arbitrarily large unknown EEG or a small baseline divisor. The 20-sample taper also changes existing edge data. Nominal pre-feedback baseline power has wavelet support extending past feedback; do not interpret it as temporally isolated pre-feedback physiology or silently move the baseline.

**Executed synthetic checks:** FFT/direct convolution agreed to maximum absolute complex difference **1.80e-14**; a 6 Hz sine peaked at 5.94 Hz on the candidate grid. Positive global and frequency-specific scaling cancelled in within-trial dB ratios; baseline mean *ratio* equaled one, while mean baseline dB was not forced to zero. A two-value order example produced 3.0103 dB for mean-of-dB versus 3.9794 dB for dB-of-mean-ratio. Tensor ROI averaging matched explicit reduction without collapsing the trial axis.

A synthetic 6 Hz signal with an early amplitude modulation and 10 Hz component was compared against its known longer continuation. Zero-extended tapered epochs had maximum power difference divided by reference peak of **2.00e-7** in the baseline and **1.51e-15** in the ROI; mean ROI dB differed by **-1.75e-5 dB**. Reflected tapered epochs gave **2.32e-7**, **1.81e-15**, and **-2.24e-5 dB**, respectively. These are single synthetic-case results, not real-data acceptance thresholds. Before finalized scientific use, a bounded baseline-padding check on representative approved real trials is needed; it need not rerun filters or compare all candidates.

### PUN 60, PUN 277 and processing-block limits

Using the existing nine-block coordinates, **zero** baseline or ROI support envelopes cross an inherited block boundary across all 560 metadata rows. The full -0.3 to +2 s display support crosses a later boundary in **PUN 162 and PUN 277**. This new distinction comes from coordinate arithmetic only; processing-boundary meaning and prior acausal-filter effects remain unresolved.

- **PUN 277:** the next block begins at feedback-relative **+3.166015625 s**. Its familiar 0.166 s clearance concerns the epoch's +3 s end, not the +0.5 s ROI. The candidate's ROI support ends at **+1.83203125 s**, leaving **1.333984375 s** before that block boundary. In contrast, support at display time +2 s ends at +3.33203125, beyond both epoch and block. Do not reject this trial solely from the 0.166 s figure, or claim its entire displayed TFR is boundary-independent. PUN 162 has a boundary at +3.31640625 s and a smaller analogous display-support overrun.
- **PUN 60:** a unit impulse placed at the exact stored transient position **+2.642578125 s**, after preprocessing, produced only numerical-roundoff complex response in baseline/ROI (maxima **2.52e-17 / 2.31e-17**). It is outside their finite theta supports. At +2 s, however, the 4.18 Hz response power was about **0.002990 of its own impulse-response peak**. Thus direct late-impulse leakage can affect the later displayed TFR while not reaching the early ROI in this test. This is not a bound on the real transient, its previously filtered spread, other artifacts in the trial, or lower-frequency transforms.

For a bounded real-data follow-up, inspect the already-cleaned PUN 60 signal over both support envelopes and its time-domain baseline; compare kernel-weighted contributions of a clearly specified transient interval in temporary copies, preserving the observed trace as the primary input. Any temporary masking/subtraction is a sensitivity experiment, not repaired data or an exclusion rule. Review tails rather than treating the peak sample as the entire artifact. For PUN 277, compare only the needed baseline/ROI against available same-block context where relevant; do not cross an assumed junction or rerun preprocessing. These checks can be scoped to the selected configuration and a few representative trials before an authorized full trial calculation.

### Artifact accounting and decision gate

The unit-8 flags are unchanged. Detailed trial identities remain in `feedback_epochs_v1/epoch_qc.tsv`; the new `artifact_flag_counts.tsv` summarizes them without rescoring or rejecting data.

| Task | Amplitude | Abrupt change | HF | Anterior | Known transient | Signal union | Edge proximity | Any review |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| REW (280) | 23 | 39 | 11 | 0 | 0 | 48 | 5 | 52 |
| PUN (280) | 26 | 28 | 30 | 3 | 1 | 56 | 11 | 62 |

Signal flags by task/valence are REW positive **28/162**, negative **20/118**; PUN positive **24/164**, negative **32/116**. Edge flags are respectively **3, 2, 9, 2**. These are overlapping review counts, not original-study bad-trial rates or a target to match. The total signal union remains **104**, edge set **16**, all-review union **114**, and final exclusions **0**. EOG-derived correlations remain descriptive because channel roles/polarity are unverified; HF alone is not proof of muscle artifact.

Original rejection was based on manual raw-artifact markings; current relative scores prioritize review and are not an equivalent rule. Before exclusion decisions, document the observed interval and involved channels, inspect morphology and auxiliary evidence, and distinguish: (a) contamination in the time-domain baseline; (b) overlap with the expanded power-baseline/ROI support; (c) late-display-only overlap; and (d) signals outside those supports. Consider prior filter spreading and source uncertainty before calling (c)/(d) harmless. Baseline contamination can alter the entire normalized ROI. Do not automatically reject all flags, infer that unflagged means clean, or assign the unmapped bad-trial MAT list to sub-s1. Keep artifact flags, ICA-training non-selection and final-trial status separate.

**Historical unit-9 decision gate (subsequently addressed by trial authorization and the real-data pilot below):** approve or revise the eighteen-bin, six-channel core target versus waiting for the unavailable original axis; choose physical-window versus nearest-sample baseline endpoints; accept/document the explicit taper, zero-mean and padding reconstruction; and define evidence-based handling of artifact/boundary cases with task/valence counts. Once a configuration is approved, complete the bounded real baseline/support sensitivity check before accepting scientific trial measures. Retain all archived epochs while deciding; neither blanket exclusion nor unconditional inclusion is recommended by this technical review. At that checkpoint, scientific TFR/FMtheta execution remained on hold. The subsequent user instruction authorizes provisional all-trial computation while retaining final scientific inclusion as a separate decision.

**Work-unit outcome:** source reconciliation and synthetic/coordinate validation are complete within the requested scope. Final settings adoption, scientific trial acceptance and O7/O8 closure are not complete. The December target favors this bounded core route over repeated broad filter/wavelet searches; later broadband figures and original regression replication retain their separate prerequisites.

Outputs are isolated in ignored `data/derivatives/sub-s1/tfr_settings_validation_v1/`: `validation.json` (axes/tests/candidate status), `kernel_support.tsv`, `trial_support_geometry.tsv` (coordinates only), `artifact_flag_counts.tsv`, `technical_review.json`, `provenance.json` and `kernel_and_transient_support.png` (visually checked). Git Bash: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/validate_tfr_settings.py --run`. It refuses existing output directories. Previous epoch/QC files were checked unchanged by size/mtime; no original or prior derived samples were written.

## Trial FMtheta computation and real-data validation

**Executed 2026-11-10, work unit 10.** The researcher accepted unit 9 within its planned review/synthetic-validation scope and approved its Python configuration for a **sub-s1 trial run**. This authorization explicitly permits calculating all 560 epochs with flags retained and final scientific inclusion undecided, superseding the earlier hold on provisional calculation. [Implementation](../scripts/compute_fmtheta.py) first executed seven real-trial checks; after their review, it computed the core ROI for every epoch. No broadband 0.22-50 Hz TFR, new preprocessing/ICA, trial exclusion, cohort analysis, PE regression or hypothesis test was performed.

### Executed configuration and calculation order

The input is the existing `feedback_epochs_v1` array, matched to `analysis_ica_cleaned_v1` for pilot context. The executed settings follow the preceding [candidate specification](#proposed-python-calculation-and-bounded-alternatives): 512 Hz, the original 2,305-sample epoch, channels **Fz/F1/F2/FCz/FC1/FC2**, and inclusive **250-500 ms** output (129 samples, epoch indices 896-1024). Exact frequencies are **4.18, 4.40, 4.62, 4.84, 5.06, 5.28, 5.50, 5.72, 5.94, 6.16, 6.38, 6.60, 6.82, 7.04, 7.26, 7.48, 7.70, 7.92 Hz**. O7 remains open: these eighteen bins are a literal-paper-grid trial choice, not recovered MATLAB coordinates.

For each trial/channel, subtract the mean of indices **0-51** (-1.5 to -1.400390625 s); then taper twenty samples at **each** epoch end using `sin(linspace(0, pi/2, 20))**2` and its reverse. Interior weights equal one. MNE 1.13.2 uses `n_cycles=7`, `zero_mean=True`, `use_fft=True`, `decim=1`, finite +/-5-sigma kernels and linear same-length convolution with implicit zero extension. No circular wraparound, reflection or extra data enters the primary estimate. Per-trial full-epoch convolution is necessary for the requested ROI, but only six channels/eighteen theta frequencies are computed and only core ROI arrays are saved.

Take squared complex magnitude; calculate the arithmetic mean power at indices **615-665** (-0.298828125 to -0.201171875 s; 51 samples), separately for each trial/channel/frequency. Divide pointwise ROI power by this denominator, apply `10*log10`, then average the resulting dB values across six channels, eighteen frequencies and 129 times. No baseline/trial pooling, voltage averaging before transformation or log-after-ROI-averaging is substituted. Positive finite baseline and ROI power are checked without epsilon replacement. Taper placement, endpoint conventions, kernel/padding behavior and the absent original baseline helper remain explicit reconstruction assumptions, even though the researcher approved them for this run. Physical voltage calibration is unresolved; a constant positive channel scale cancels in this within-trial ratio.

### Seven-trial pilot and conditional progression

Selected cases were **REW 3/PUN 42** (previous unflagged ordinary candidates), **REW 97/PUN 34** (artifact candidates), **PUN 60** (known transient), and **PUN 162/PUN 277** (boundary-adjacent cases). Unflagged does not mean physiologically clean. Each six-channel epoch exactly matched its continuous cleaned source slice. FFT and direct convolution agreed (maximum complex difference across these cases **1.71e-19**); all baselines and ROI estimates were finite and valid for the stated formula.

The broadest candidate kernel needs baseline input **[-1.630859375,+1.130859375] s** and ROI input **[-1.08203125,+1.83203125] s**. The pilot compared the primary epoch against (a) available continuous same-block context without epoch taper, (b) that context with the original epoch taper preserved inside, and (c) reflected tapered-epoch padding. These are diagnostic alternatives, not replacement inputs. All requested early-support intervals remained inside the available block. The maximum absolute ROI-mean change for (a)/(b) was **6.47694e-6 dB**; the largest pointwise ROI change for these alternatives was about **0.000189 dB**. The pilot's 51-versus-53 baseline endpoint change reached **0.043594 dB** in the scalar estimate. No new numerical threshold for scientific acceptance was invented from these observations.

| Tracked case | Primary FMtheta (dB) | Same-block/no-epoch-taper minus primary (dB) | Interpretation |
| --- | ---: | ---: | --- |
| PUN 60 | 4.516167 | +0.000000901 | Late transient remains flagged; estimate is provisional. |
| PUN 162 | 4.634976 | -0.000000341 | Early ROI supported inside block; later displayed TFR still has the previously identified support limitation. |
| PUN 277 | 3.492190 | +0.000002174 | The 0.166 s end-of-epoch clearance does not invalidate this earlier ROI by itself. |

For PUN 60 only, temporary copies linearly interpolated (i) the peak +/-26 samples, (ii) +2 to +3 s, or (iii) the deliberately broad +1.5 to +3 s interval, using adjacent continuous-source samples as endpoints. None was saved as repaired EEG or applied to the primary output. Cases (i)/(ii), outside early kernel support, changed scalar FMtheta only by **8.88e-16 dB**. The broad stress test intersected support and changed it by **-1.57957e-5 dB**, with maximum pointwise ROI difference **0.003971 dB**. This bounded sensitivity does not recover an artifact-free counterfactual, isolate all previously filtered transient tails, or establish final trial acceptability; the broad interval also removes ordinary signal. No new boundary, mask for final analysis, or exclusion follows.

The pilot therefore established technical feasibility under the approved configuration, with measured endpoint/frequency sensitivity and retained artifact risks. `pilot/pilot_review.json` records the decision to proceed under the user's conditional authorization. This is a technical progression decision, not final scientific retention. Both the pilot figure and final trial-distribution figure were visually inspected.

### All-trial results and numerical QC

All **560 trials (REW 280, PUN 280)** produced a scalar estimate. Saved `roi_db.npy` and `roi_power.npy` each have shape **(560, 6, 18, 129)** in trial/channel/frequency/time order; `baseline_power.npy` has shape **(560, 6, 18)**. Frequencies and ROI times are separate exact arrays. All samples are finite and every baseline denominator is positive. Every saved dB array was read back and recomputed from saved ROI power and baseline, then reduced to its scalar; the ROI-dB payload hash matched the computation stream. Trial identity, original event/sample coordinates and every pre-existing QC field remain in `trial_fmtheta.tsv`. Final independent NumPy direct-convolution checks on Fz at 4.18/7.92 Hz for REW 3, REW 238 and PUN 60 agreed with saved dB to at most **1.42e-14 dB**. All prior QC fields, exact axes, pilot/full scalar agreement, input preservation, local links and both overwrite guards passed; `full/verification.json` records these checks.

**Descriptive, before final trial acceptance:** each row below includes all original trials in that condition. No inferential test or group replication conclusion is implied.

| Task / feedback | n | Mean dB | Median dB | SD dB | Existing signal flags |
| --- | ---: | ---: | ---: | ---: | ---: |
| REW positive: gain 10 cents | 162 | 2.878167 | 3.138355 | 4.439507 | 28 |
| REW negative: gain 0 cents | 118 | 4.076855 | 3.932823 | 4.066462 | 20 |
| PUN positive: noise avoided | 164 | 3.110687 | 3.231983 | 4.178072 | 24 |
| PUN negative: noise delivered | 116 | 2.985051 | 2.880947 | 4.094894 | 32 |

Negative-minus-positive means are **+1.198688 dB (REW)** and **-0.125637 dB (PUN)**. These are raw descriptive contrasts for one provisionally processed participant, not evidence that the paper's cohort effect or interaction has been reproduced. The existing 104 signal flags, 16 edge flags and their 114-trial union are unchanged; final exclusions remain **zero** and every trial's scientific adoption is **undecided**.

Additional measurement-level review flags were specified in run settings before full calculation: absolute within-task scalar robust z >5, and any channel/frequency's within-task log10 baseline-power robust z < -5, using median and `1.4826*MAD`. The scalar rule found **0 candidates**; this is not a clean-signal guarantee. The baseline rule found **12 trials**, all with finite positive denominators: REW **74, 115, 177, 210, 258**; PUN **1, 19, 89, 186, 212, 216, 234**. A small denominator can elevate dB at some bins without being an artifact or an abnormal trial-average estimate. Eight of these lacked previous review flags. These uncorrected multiple-bin review screens neither establish physiological causes nor authorize exclusion. Inspect the relevant denominator/channel/frequency when deciding later use; do not silently replace its baseline.

### Baseline and frequency sensitivity of the measured values

The same computed convolution was reused for the nearest-endpoint baseline alternative at indices **614-666** (53 samples, -0.30078125 to -0.19921875 s). Across all trials its mean change was **-0.011871 dB**, median absolute change **0.010914 dB**, and largest absolute change **0.047020 dB** (REW 238). Condition contrast changes were small in this dataset: REW negative-minus-positive **1.197454 dB**, PUN **-0.125487 dB**. This evaluates endpoint convention, not an independently recovered original baseline helper; arbitrary alternative normalizations were not introduced.

Because original six-bin coordinates are absent, no exact original-versus-Python six-bin comparison is possible. A limited resolution check averages each of three interleaved six-frequency subsets of the **already calculated** eighteen-bin array: positions `0::3`, `1::3`, `2::3`. Their exact grids are saved in settings. They have different coverage/phase within theta and are illustrative quadrature sensitivity, not equivalent copies of the original grid.

| Six-bin subset | Mean change vs eighteen bins (dB) | Largest absolute trial change (dB) | REW negative-positive (dB) | PUN negative-positive (dB) |
| --- | ---: | ---: | ---: | ---: |
| Phase 0 | -0.071911 | 1.312070 | 1.179246 | -0.172471 |
| Phase 1 | -0.004314 | 0.513411 | 1.193208 | -0.123205 |
| Phase 2 | +0.076224 | 1.417673 | 1.223610 | -0.081235 |

The descriptive contrast signs were unchanged in these bounded alternatives, but individual estimates can differ materially; neither outcome closes O7. No alternative was selected for resembling the paper. `method_sensitivity.tsv` preserves every trial's alternative values. `method_sensitivity_summary.json` is a post-run arithmetic review of that table: alternative-minus-primary differences, descriptive Pearson agreement and unweighted task/valence means. `risk_review.json` likewise summarizes saved QC fields and descriptive flag strata, not a newly selected analysis cohort.

### Outputs, reproducibility and completion-review requirements

Outputs are separate under ignored `data/derivatives/sub-s1/fmtheta_trial_v1/`:

- `pilot/`: settings/axes, exact pilot checks and sensitivity rows, the technical gate and its recorded risk review, figure and input-preservation check.
- `full/`: settings/axes, ROI dB/power and baseline arrays, `trial_fmtheta.tsv`, `condition_summary.tsv`, `method_sensitivity.tsv`, the two post-run summary JSONs, `validation.json`, distribution figure and input-preservation check.

Git Bash commands from the project root are `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/compute_fmtheta.py --phase pilot`, followed by `--phase full` only after the pilot risk review is recorded. Full mode requires `pilot/pilot_review.json` with `proceed_under_user_conditional_authorization=true`, its rationale and the pilot's passing technical status; it also checks the settings' script hash. Both phases refuse existing output directories. The current record preserves this executed progression; these commands do not overwrite or resume existing outputs. A post-run correction fixed the settings' relative input pointer for the nested directory; the original execution-script hash and corrected current hash are both retained, and numerical files were unchanged.

Original and previous derivative inputs were preserved and checked by size/mtime; no dataset-wide hash was computed. Existing filters, reference, nine-block policy, four-component removal and IC00/01 retention were not changed. The implementation uses the existing environment. README now identifies these measurements as provisional, while this mapping owns the numerical evidence.

**Outcome:** work unit 10 is complete for the authorized all-trial core calculation and technical checks. Scientific adoption is still pending. Work unit 11 should consolidate the executed configuration/deviations, assess the existing artifact and twelve low-baseline flags for the intended use, document final inclusion or an explicitly provisional scope with condition counts, and state limits before any cohort expansion. O7/O8, physical timing/calibration, reference/boundary assumptions and original human artifact decisions remain qualified or unresolved. Do not require another broad filter/ICA or frequency-candidate search to perform this completion review.

## Single-participant EEG completion review

**Reviewed 2026-11-11, work unit 11. Decision: LIMITED COMPLETION of Stage 5.** The researcher accepted work unit 10 within its planned technical scope. The implemented sub-s1 procedure and provisional core measurements are technically supported; final scientific trial inclusion and exact original-method equivalence are not established. This review completes the requested synthesis, not those outstanding decisions. December 2026 remains a planning target, not an acceptance criterion.

**Evidence scope:** prior execution records are historical evidence, not rerun results. Today's read-only review used `fmtheta_trial_v1/full/{trial_fmtheta.tsv,method_sensitivity.tsv,baseline_power.npy,roi_power.npy,method_sensitivity_summary.json}`, the existing epoch/QC tables and pipeline manifests/validation records. Only saved-value arithmetic, ID/flag consistency, bounded provenance checks and documentation were performed. No new EEG/TFR calculation, signal inspection, exclusion list, analysis feature or derivative file was created. Detailed original procedures remain in E1-E5 and their execution sections below/above; this section owns the completion judgment.

### Combined artifact flags and measurement distributions

Let **S** be the unchanged signal-review union, **E** the existing block-edge flag and **L** the existing low-baseline candidate. Their union is for review accounting only and is not a new rejection mask.

| Task / feedback | Trials | S | E | L | S intersect E | S intersect L | Any S/E/L | None |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| REW positive | 162 | 28 | 3 | 4 | 0 | 2 | 33 | 129 |
| REW negative | 118 | 20 | 2 | 1 | 1 | 0 | 22 | 96 |
| PUN positive | 164 | 24 | 9 | 1 | 3 | 0 | 31 | 133 |
| PUN negative | 116 | 32 | 2 | 6 | 2 | 2 | 36 | 80 |
| Total | 560 | 104 | 16 | 12 | 6 | 4 | 122 | 438 |

There are **no E/L overlaps or triple overlaps**. Task unions are REW **55** and PUN **67**. The mutually exclusive counts are: S only **94** (45/49 REW/PUN), E only **10** (4/6), L only **8** (3/5), S+E **6** (1/5), S+L **4** (2/2), none **438** (225/213). Thus L adds eight trials to the previously recorded 114-trial S/E union; the original flags and final-status fields are unchanged. None of the 122 is excluded, and absence of flags does not establish clean EEG.

| Task / any S/E/L | n | Mean dB | Median dB | SD dB | Q1-Q3 dB | Min-max dB |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| REW flagged | 55 | 3.277 | 2.298 | 4.100 | 0.549 to 5.718 | -5.111 to 14.647 |
| REW unflagged | 225 | 3.409 | 3.603 | 4.380 | 0.594 to 6.242 | -11.032 to 14.013 |
| PUN flagged | 67 | 2.929 | 3.410 | 4.466 | -0.002 to 5.879 | -11.224 to 13.943 |
| PUN unflagged | 213 | 3.099 | 3.146 | 4.038 | 0.452 to 5.807 | -7.372 to 12.851 |

These overlapping distributions do not support using flags as a scalar-FMtheta cutoff, or concluding that flags have no effect. Counts and feedback composition differ and all observations belong to one participant; no independent-group test or causal claim was made. Separately, L-present means were **8.177 dB (REW, n=5)** and **4.168 dB (PUN, n=7)**, versus **3.296 / 3.030 dB** without L. E-present means were **2.635 dB (REW, n=5)** and **1.327 dB (PUN, n=11)**. Small overlapping strata do not diagnose an artifact mechanism or justify removal.

**Rank-based extreme review, not a new outlier criterion:** the five highest and five lowest values per task were inspected from saved quantities. Across these twenty examples, four had S, two had L, none had E, and fourteen had none. REW's five lowest trials (166, 12, 113, 27, 87) all lacked S/E/L. REW's highest five were 210, 104, 74, 24, 156; PUN's lowest five were 261, 85, 30, 67, 35 and highest five 266, 100, 134, 76, 77.

To distinguish numerator and denominator contributions, the review calculated mean log10 ROI power over channel/frequency/time and mean log10 baseline power over channel/frequency. Their difference times ten exactly reproduces the saved scalar dB (tolerance 1e-12). Within-task midrank percentiles use `100 * (count_below + 0.5*count_equal) / 280`; they describe ranks, not calibration or normality.

- **REW 210: 14.647 dB, L only.** Baseline geometric-mean rank was 0.18th percentile; ROI power rank was 75.89th. REW 74 (13.828 dB, L only) similarly had ranks 2.68th / 89.11th. Low denominator and high dB coexist; that arithmetic association is not evidence that the denominator is artifactual.
- **REW 104: 14.013 dB, no S/E/L.** Baseline rank was 0.54th and ROI power 79.11th. A whole-ROI low denominator need not trigger the existing any-bin robust threshold. The threshold is not an exhaustive quality test.
- **REW 166: -11.032 dB, unflagged.** Baseline rank was 97.68th and ROI power 1.25th. Low FMtheta can reflect the opposite ratio pattern without a flagged low baseline.
- **PUN 261: -11.224 dB, amplitude/step/HF flags.** Baseline rank was 99.46th and ROI power 4.46th. **PUN 266: 13.943 dB, amplitude/step flags**, had baseline rank 14.46th and ROI power 99.11th. These examples motivate inspecting both baseline and ROI support; they do not establish contamination or a physiological cause.

The pre-existing scalar robust-z criterion found zero outlier candidates, as recorded in unit 10. This rank review does not replace that recorded rule or create new trial labels.

### Tracked cases and recommendation for trial use

| Case | Provisional FMtheta | Existing evidence and use limit |
| --- | ---: | --- |
| PUN 60 | 4.516 dB | [Real-data pilot](#seven-trial-pilot-and-conditional-progression) found negligible early-ROI change for temporary late-interval replacement; broad stress-test effects were also small. The +2.643 s transient remains an artifact candidate with uncertain cause/pre-filter spread. Early-ROI robustness is not whole-epoch cleanliness. |
| PUN 34 | 5.983 dB | Large AF7 excursion and amplitude/step/HF/anterior flags persist. Its modest ROI-average value and small padding sensitivity do not rule out contamination within the broad early support or through the inherited reference. No source-isolation or artifact-removal test was performed for this excursion. |
| REW 97 | 5.740 dB | F7 step/plateau and elevated HF evidence persist. A moderate mean is not proof that the six ROI channels are unaffected; source and temporal/spatial spread remain unresolved. |
| PUN 25 | 3.796 dB | The [endpoint review](#epoch-coordinates-and-integrity) located a sharp P5 excursion at +3 s, with 20.9545% full-epoch PTP sensitivity to that endpoint. P5 is outside the six-channel ROI and +3 s outside its direct kernel support, so that one sample is not evidence of direct early-ROI contamination. Broader events/reference/filter effects were not isolated, and no PUN-25-specific real-data support test was executed. |
| PUN 162 / 277 | 4.635 / 3.492 dB | Earlier pilot/context checks support calculation of the early core ROI under the adopted block policy; later +2 s TFR support remains problematic. The 0.166 s clearance for PUN 277 must not be repurposed as an automatic early-ROI rejection rule. |

**Recommended current disposition:** retain all 560 archived estimates, preserve existing flags, and keep final scientific inclusion undecided. No blanket exclusion of S/E/L or value-based trimming is warranted. Do not tune exclusion to the desired REW/PUN contrast, the original rejection percentage, or the direction of an individual estimate. Original bad-trial MAT arrays remain unapplied because participant/trial identity is unvalidated.

**Minimum evidence for a final decision:** identify the affected trial/channel and signal interval; inspect its morphology and baseline/ROI kernel overlap (including time-domain demeaning and previously applied filters/reference); establish whether power normalization is unstable or simply reflects a small positive denominator; and record an outcome-independent rationale plus task/valence counts. Use masked condition/estimate labels where practical for artifact adjudication. Unflagged rank extremes provide a limited check on missed cases, not a reason to add an automatic tail cutoff. Human judgment and the intended analysis window must be explicit.

The researcher should choose between two documented policies before final use:

- **Source-oriented primary replication:** reject only trials adjudicated to contain artifacts under a documented raw/epoch review policy, consistent with the paper's manual-marking principle. This can exclude late artifacts even if the early ROI is numerically insensitive. Original human decisions cannot be reproduced exactly from the available materials; adopting a transparent replacement is a deviation requiring approval.
- **Core-ROI use with support-specific QC:** consider retaining late-only or off-ROI candidates when the baseline and ROI supports are sufficiently justified. This preserves more data but changes the original rejection scope and needs explicit approval and an appropriately scoped sensitivity report. A good scalar value alone is insufficient evidence.

The recommended primary route for source replication is the first policy **after** interval-based adjudication, with the second as an explicitly distinct limited-use alternative if approved. Neither policy nor any particular trial exclusion was applied in this review. Even scientifically retained unflagged trials require a documented scope of QC rather than a claim of exhaustive artifact freedom.

### Method sensitivity at condition level

Existing [trial-level sensitivity and contrast results](#baseline-and-frequency-sensitivity-of-the-measured-values) were recomputed from the saved table and agree with its summary. No new frequency or baseline candidate was introduced. The following adds the condition-mean comparison not tabulated there:

| Condition | Primary 18-bin / 51-sample baseline dB | 53-sample baseline dB | Range across three illustrative 6-bin subsets dB |
| --- | ---: | ---: | --- |
| REW positive | 2.878167 | 2.866705 | 2.814303 to 2.946108 |
| REW negative | 4.076855 | 4.064159 | 3.993549 to 4.169718 |
| PUN positive | 3.110687 | 3.098866 | 3.058327 to 3.166297 |
| PUN negative | 2.985051 | 2.973379 | 2.885856 to 3.085062 |

Baseline endpoint changes shift condition means by -0.01146 to -0.01270 dB; their negative-minus-positive changes are approximately **-0.001234 dB (REW)** and **+0.000150 dB (PUN)**. Six-bin choices shift condition means by at most **0.100012 dB**; REW's contrast spans **1.179246-1.223610 dB** and PUN's **-0.172471 to -0.081235 dB**. The descriptive REW-minus-PUN difference of contrasts is **1.324325 dB** in the primary calculation, **1.322941 dB** with 53 baseline samples and **1.304845-1.351716 dB** across subsets. These are arithmetic differences, not a tested task-by-valence interaction.

Signs remain unchanged under these particular alternatives, but PUN's small contrast has substantial relative variation and individual trials differ by up to 1.417673 dB. **O7** therefore limits equivalence of individual measurements and later regressions; the tested subsets are not recovered MATLAB axes and do not bound the effect of an unknown axis. **O8** limits exact normalization equivalence; testing endpoints does not validate the missing helper's implementation or other aggregation/exception behavior. Neither issue prevents an explicitly qualified Python calculation, but neither is solved by technical agreement or a familiar effect direction.

### Completion criteria and reproducibility assessment

| Stage 5 criterion | Assessment | Supported scope / remaining limit |
| --- | --- | --- |
| Settings and code traceable to E1-E5 | Met for the authorized Python trial | Source-supported targets and assumptions are distinguished. Physical units, original reference/EOG roles and exact source algorithms remain unresolved. |
| Representative signal QC and trial accounting | Met within the bounded scope | Recorded diagnostics and all 560 ID-linked measurements exist. Full original-style manual trial adjudication is not complete. |
| Component decisions and compatible transfer | Met for the authorized saved solution | IC04/05/07/15 removal and IC00/01 retention were approved and technically checked; this is not recovered trained-rater classification. |
| Final artifact/trial rejection rules | Not met for final scientific use | Flags are retained, zero exclusions applied, and no final inclusion policy is approved. |
| Implemented time/frequency axes, baseline and ROI checks | Met for provisional core measurements | Eighteen-bin reconstruction, numerical checks and limited real support tests passed; O7/O8 and broadband equivalence remain open. |
| Original-versus-Python deviations and use restrictions | Met as documentation | Uncertainty is recorded, not resolved by labeling it. |
| Repeatability and readiness for other participants | Partial | Parameters, scripts, lock, seeds, coordinates and saved validation are available; no fresh end-to-end replay or cohort portability validation occurred in this review. |

The existing execution evidence supports this chain: independent nine-block processing; **161-tap 1024-to-512 Hz polyphase resampling before branch filters**; ICA branch 1 Hz FIR and analysis branch 0.1-100 Hz IIR4, followed by the trial 50 Hz FIR notch and 64-scalp-style average reference; saved rank-63 standard Infomax trained on 32 windows/256 s; selected four-component transfer (sampled resulting rank 59); inclusive 2,305-sample epochs; and six-channel/eighteen-frequency early-ROI dB extraction. Exact padding/coefficients and order remain in the [branch execution contract](#execution-contract-fixed-before-implementation), [ICA record](#limited-technical-ica-and-component-review) and [FMtheta configuration](#executed-configuration-and-calculation-order), rather than repeated here.

Numerical ICA convergence is supported by the actual 136-step trace, not the wrapper's reported 500 iterations. Training omitted block 9 and sampled unequal-duration blocks equally; numerical rank/convergence does not establish representative source separation. The nine blocks and reference membership remain approved trial assumptions. Do not transfer this participant's component IDs, training mask, channel classification or boundary coordinates unchanged to another participant.

**Current read-only provenance checks:** the lock hash matches the preparation record; installed MNE/NumPy/SciPy versions match the recorded execution versions. Current preparation, cleaning, epoch, TFR-validation and FMtheta script hashes match their recorded current hashes. The ICA fit hash differs from today's file as already documented: the later saved-model-review entry point has a matching separate hash; this is not an unexplained model refit. The saved ICA-model hash matches the cleaning manifest. The FMtheta execution hash and later input-pointer-only correction remain distinct. Protected original/prior-derivative size/mtime records are unchanged. Git HEAD remains `eeb70a8`, with relevant scripts still uncommitted; a hash establishes file identity, not proof of execution or an archived historical source snapshot. Preserve a reviewed code/configuration snapshot through the user's normal commit process before cohort work; no commit is made here.

**Usable now:** verified participant/trial/digital-event bookkeeping, recorded operations and provisionally computed values for technical inspection, method comparison and further research planning. **Held for scientific adoption:** final trial acceptance, whole-epoch or broadband artifact-free claims, exact original-method equivalence, population effects and individual-difference conclusions. Constant scaling cancellation in dB does not validate channel roles, reference, acquisition timing or physiological interpretation.

**Public snapshot and replay prerequisites (2026-11-11):** [Selected Stage 5 outputs](../results/stage5-sub-s1/) preserve 24 existing files byte-for-byte, with per-file SHA-256, source-relative paths, generation records and selected settings in [provenance.json](../results/stage5-sub-s1/provenance.json). This is publication of prior outputs, not a new analysis. Original local artifacts, including historical pre-approval ICA assessments, remain unchanged. The current four-component decision is recorded separately; the copied model itself has an empty exclusion list. The [README](../README.md#results--limitations) presents representative figures without duplicating this methodological record. Large intermediates remain ignored. Publication checks matched all 24 source/copy byte hashes and the portable LF-normalized hashes for text files, verified 183 local document links/anchors and all provenance evidence links, and confirmed unchanged Stage 5 scripts and dependency lock. Git line-ending conversion may alter text bytes after checkout; provenance distinguishes the original-byte and normalized-text hashes.

The prepublication review independently reproduced saved dB normalization, scalar ROI averages, trial/QC correspondence, the existing six-bin subset arithmetic and baseline/subset condition contrasts; the ROI payload hash matched the historical validation record. Counts remained 560 trials, 104 signal flags, 16 edge flags and 12 low-baseline flags (122 in their union), with zero exclusions and scientific inclusion undecided. The saved ICA model hash matched the cleaning manifest. These checks used existing quantities, not fresh EEG processing or TFR computation; the 155 then-existing document links/anchors and Git whitespace check passed. Current runtime limits are recorded [above](#runtime-availability-on-2026-11-09).

A fresh clone needs the 744-byte [raw_quality_windows.tsv](../results/stage5-sub-s1/raw_quality_windows.tsv) restored to `data/derivatives/sub-s1/raw_quality_windows.tsv` before the candidate diagnostic and preparation-QC scripts; its original generation was an interactive inspection, not a committed generator. The README supplies a non-overwriting Git Bash copy command. The archived [pilot_review.json](../results/stage5-sub-s1/pilot_review.json) is historical evidence, not automatic authorization of a new run. A new pilot must be reviewed and its own rationale recorded before full mode, which also checks the script hash. Prior linkage outputs and large intermediates must still be reproduced in execution order; a fresh end-to-end replay has not been performed. No trial-use policy, scientific setting or processing code was changed for publication.

### Independent modeling and cohort prerequisites

**Stage 6 can progress independently of final EEG trial selection**, provided its own behavioral/model prerequisites are resolved or explicitly approved as restricted replication assumptions. These include stable action semantics (not button side), missing/practice-trial handling, context/outcome coding, the decay equation and likelihood/fit-score discrepancies, initialization/optimization and parameter-recovery checks (M1-M5/O3-O6/O13). EEG artifact flags must not automatically delete trials from the learning sequence: model learning histories and later EEG-regression subsets are different objects. PE-FMtheta association work waits for both validated model outputs and an approved EEG subset with preserved IDs.

**Before Stage 7 EEG expansion**, approve: (1) the intended analysis cohort and BIDS/behavior/EEG crosswalk, separately validating any original bad-trial array if it will be used; (2) a common, justified preprocessing/ROI reconstruction and documented handling of unresolved O7/O8, units/reference/timing limitations; (3) participant-specific channel/reference/rank, boundaries, ICA training/convergence and component review with recorded decisions, rather than copying sub-s1 indices; (4) an outcome-independent artifact/trial policy with retained/excluded counts and reasons by task/valence, including baseline and boundary support; and (5) a reproducible saved configuration/code snapshot and per-participant verification gates. These requirements are not authorization to run the cohort now. Resolve only uncertainties relevant to the intended claim; unavailable source details may remain explicit approved deviations instead of triggering repeated searches.

**Completion judgment:** work units 1-10 are accepted within their authorized technical/review scope and unit 11's synthesis is complete. Stage 5 is **limited completion**, because the single-participant procedure exists with verified provisional outputs, while final scientific acceptance and cohort readiness remain conditional. No additional processing candidate is needed merely to change this label.

## EEG mapping

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| E1 | BioSemi ActiveTwo 64-channel acquisition at 1,024 Hz. Section 2.8, PDF p. 7. | D2 has 66 exported channels including EOG1/EOG2; sub-s7's D1 comment says 512 Hz. | [scripts/check_eeg_loading.py](../scripts/check_eeg_loading.py): explicit one-file selection, `read_raw_eeglab(..., preload=False)`. The single-participant loading check opened sub-s1 and read three 1-second blocks; 66 channels, 1,024 Hz, 4,702,208 samples, 4,592 seconds, 1,704 annotations; sampled values finite. Not rerun during the source review or documentation restructuring. | Exported channel count is not the paper's scalp-channel count. D2 types/units are `n/a`, and its EEG JSON says zero EOG. The [channel/unit/reference review](#single-participant-channel-unit-and-reference-review) verifies reader behavior and exported coordinates, while physical channel roles/calibration, reference and acquisition history remain unresolved. |
| E2 | ICA preparation: downsample to 512 Hz, 1 Hz high-pass, 50 Hz notch, average reference, manual muscle screening before/after infomax ICA; trained rater removes blink components. Section 2.8. | Paper method; no raw preprocessing script found in the inspected code locations. | [Provisionally approved sub-s1 branches](#executed-trial-branches-and-technical-validation) were generated and verified at 512 Hz with scalp64 average reference. Selected pre-ICA artifact candidates were reviewed. A [limited standard-Infomax trial and component review](#limited-technical-ica-and-component-review) subsequently passed rank/numerical checks. [Four selected components were then jointly removed](#authorized-four-component-removal-and-analysis-copy) from a new analysis copy; IC00/IC01 and all trials were retained. The ICA preparation remains unchanged; [feedback epoch construction and bounded QC](#feedback-epoch-construction-and-quality-review) are complete, with final trial acceptance pending. Earlier raw/synthetic/bounded evidence is preserved above. | The [candidate specification and coefficient comparison](#preprocessing-specification-and-pending-decisions) records unresolved filter/cutoff, notch, resampling, reference and ICA choices. Exact original settings and human decisions remain unrecovered. A trial configuration and saved ICA solution were authorized for the selected four-component application. Full training coverage, physiological separation, human screening and trial-rejection decisions remain qualified or open. |
| E3 | Apply saved artifact markers/ICA solution to a separately filtered 0.1-100 Hz analysis copy; reject marked trials; feedback epochs -1.5 to +3 seconds. Section 2.8. | The initial source review established that `code/Data/RevEx1_BadEEGTrials.mat` exists. Its first-cell index structure was [checked](#saved-model-and-rejection-array-correspondence); participant/trial correspondence remains unvalidated. | An [authorized four-component cleaned copy](#authorized-four-component-removal-and-analysis-copy) is saved with preserved coordinates and a separate transient flag. [All 560 feedback epochs](#feedback-epoch-construction-and-quality-review) are now archived with verified coordinates and bounded QC; no trials were rejected and final scientific retention is undecided. The [native window geometry](#native-feedback-window-geometry) was checked without reading signal samples. | Compatibility was checked for this Python trial solution; it does not recover original artifact markers/ICA matrices. The two preparation branches remain distinct. Exact original notch/transfer settings and final artifact/epoch decisions remain unresolved. |
| E4 | Time-domain baseline -1.5 to -1.4 seconds, 20-sample cosine-square taper, complex Morlet parameter f/sigma_f=7; reported frequencies 0.22-50 Hz in 0.22 Hz steps; then crop to -0.3 to +2 seconds. Section 2.9, PDF p. 7. | Paper method; C5 starts from precomputed power rather than generating wavelets. | [Source/synthetic support checks](#time-frequency-settings-and-support-validation) were followed by an authorized [real-data pilot and core theta calculation](#trial-fmtheta-computation-and-real-data-validation). Only the approved six-channel/eighteen-frequency ROI was produced, not broadband TFR; final scientific adoption remains undecided. | Reconstruct the exact frequency vector, wavelet normalization/support, padding, taper placement, and edge handling. Do not assume an MNE argument alone reproduces the original transform. See O7 for the frequency-axis mismatch. |
| E5 | Frequency-wise dB normalization relative to mean -300 to -200 ms power; FMtheta ROI 4-8 Hz, 250-500 ms, averaged across Fz/F1/F2/FCz/FC1/FC2. Section 2.9. | C5 uses `10*log10(bslcorrWAMat_div(...))`, baseline indices 1:53, frequency indices 7:12, time indices 283:411. | [All 560 provisional trial FMtheta values](#all-trial-results-and-numerical-qc) were calculated with verified normalization/axes and retained flags. Scientific inclusion remains undecided; original-helper equivalence is not claimed. | Baseline helper and native axes remain unavailable. C5 calls the helper per trial/channel/frequency; exact divisor and endpoint behavior remain unverified. Do not copy one-based MATLAB indices into Python slices or treat comments as verified axes. |

## Statistics and replication targets

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| S1 | Within-participant regressions at each channel/frequency/time point: standardized absolute ePE or sPE predicts standardized power; fit separately by task and feedback sign; average 6x6x129 slopes. Section 2.10, PDF pp. 7-8. | C5 standardizes within the selected subset, removes bad-trial indices, splits on feedback code, fits an intercept and slope, then averages coefficients. | Not implemented; original regressions not executed. | Validate trial pairing, PE sign/coding, bad-trial index base, physical axes, missing/constant predictors, and subset-wise standardization before reproducing slopes. Regressing ROI-averaged power is not automatically the same operation. |
| S2 | Two-factor task x feedback repeated-measures ANOVA; perseveration ANOVA task x reversal block; between-task t tests; one-sample slope tests; slope ANOVA task x sign x PE type. Section 2.11. | P1 names SPSS 25; no complete statistical syntax found in inspected code. | Not implemented; no hypothesis test or p value computed. | Specify contrasts, paired structure, degrees of freedom, missingness, effect-size conventions, and exact comparison families before execution. |
| S3 | Greenhouse-Geisser adjustment where applicable; Bonferroni threshold .05/4=.0125 for specified post hoc tests; Spearman correlations; partial eta squared and Cohen's d. Section 2.11. Bayes factors use the MATLAB bayesFactor toolbox. | Paper describes procedures, but BF priors and executable settings were not recovered. | Not implemented; no additional statistics package installed. | Do not apply a four-test family indiscriminately or infer a paired d definition/BF prior from a name. Report unavailable original settings and justify any later substitute. |
| S4 | Main FMtheta valence contrast and task x valence interaction: section 4.1/Figure 3. Original study's additional exploratory feedback-valence/unsigned-PE regressions: section 4.3/Figure 4. | P1 labels section 4.3 explicitly exploratory. C5 includes an example multiple regression rather than a complete Figure 4 workflow. | No original scientific result reproduced. | Retain the original exploratory status even when replicating it. Do not present a replication attempt as a new confirmatory test. |
| S5 | Early/late power, action-feedback interval, trial-in-block effects, subsequent RT/switching, baseline/ERP/delta checks are additional original-study analyses; sections 2.10, 4.1-4.4 and Appendix S1. | Some C5 comments/early-late output arrays exist; supporting tables are unreviewed. | Not implemented; scope and priority not finalized. | Use the primary FMtheta outcome and validated behavioral/model inputs before expanding. Document each additional target and its source separately. |

The main replication target is the original task-dependent feedback-valence effect in FMtheta, not a guarantee of the published result. Once scientific analysis is implemented, append the actual executable path/configuration, sample size, exclusions, output location, published comparison, numerical difference, and interpretation to the relevant row. Until then, no row marked not implemented has a reproduced result.

## Open issues and decision register

| ID | Evidence / issue | Current interpretation and required resolution |
| --- | --- | --- |
| O1 | `participants.tsv` has numeric `Gender` and F/M-valued `Age` in all 26 rows; JSON definitions say the reverse. | Confirm provenance before any analytical demographic use. If corrected later, transform only a derived representation and record the rule; leave source metadata intact. |
| O2 | The [participant reconciliation](#participant-reconciliation) matches metadata exclusion counts/reasons, but C1/C3 have no explicit BIDS ID crosswalk. Sub-s1 behavioral and timing cell correspondence is recorded in the respective execution sections. The [additional behavioral-export check](#additional-behavioral-export-correspondence) also identifies sub-s1 in the two auxiliary action/feedback exports; stored M5 Q/PE correspondence is now supported for sub-s1 by the [saved-artifact check](#saved-model-and-rejection-array-correspondence); bad-trial identity and fit-file provenance remain pending, including the observed metadata/parameter mismatch. | Do not transfer the stored M5 Q/PE match to fit parameters, bad-trial lists, other models or participants. Independently validate each additional input before use; the [cohort prerequisites](#prerequisites-by-downstream-analysis) specify the required checks. Action and physical-time limitations are tracked separately in O11-O13. |
| O3 | P1 section 2.6.3, PDF p. 6, prints reward non-selected update `(1-gamma)*(1+Q)`. C2 L114/L138 instead uses `(1-decay)*Q`. The punishment expressions agree in form. Both publisher text and PDF were checked. | This is an observed equation/code discrepancy, not a resolved typo. Do not silently select a formula. Before modeling, establish a documented replication target and compare against saved fits/PEs or further author material as available. The [Stage 6 proposal](#researcher-decisions-before-implementation-or-empirical-use) distinguishes a C2 numerical target from scientific adoption; C2 numerical reproduction is approved, while paper/code equivalence remains unresolved. |
| O4 | C2 L150 returns negative LLE; C1 stores that objective. C4 L65-72 nevertheless uses `-2*stored_value + penalty` and L111-120 ranks absolute mean scores. It also fixes n=280. | Static inspection identifies an objective-sign/ranking inconsistency relative to conventional AIC/BIC. Its effect on supplied results is untested. Validate likelihood signs, retained trial counts, saved artifacts, and the reported score convention before comparison; do not silently flip reported numbers or declare the published ranking reproduced. |
| O5 | C1 L100/L136 supplies five starting values, eight lower-bound entries, and five upper-bound entries. The lambda lower bound described in P1 is not clearly represented at the fifth position. Actions are removed at L84-85 before the corresponding zero-action mask is used for feedback at L87-88; the time array is not filtered there. | Optimizer-bound dimensions and missing-trial alignment need explicit validation. The initial source review did not test MATLAB execution or zero actions in actual arrays. The subsequent sub-s1 builder checked action codes against 1/2 and rejected a synthetic action=0 input; original missing-response handling, other participants' missingness, and MATLAB runtime behavior remain untested. Avoid claiming either that the distributed driver runs unchanged or that every supplied fit is invalid. The [model contract](#source-faithful-calculation-contract) also identifies M3 alpha/lambda product non-identifiability algebraically; M3 separate alpha/lambda recovery remains unsupported; non-Time [synthetic recovery](#full-synthetic-recovery-and-declared-domain-regression) has now been executed. |
| O6 | C1 fits punishment with context 2, whereas every punishment call in C3 L58/L61/L64/L67 uses context 1. C2 implements a reward/outcome shift and different initial values by context. | A consistent additive shift (`Q_shifted = Q_punishment + 1`, `R_shifted = R_punishment + 1`) preserves prediction errors and softmax probabilities; C2's reward and punishment decay updates also transform consistently. This is an algebraic inference conditional on consistent input coding. Verify with the actual input/saved arrays before accepting equivalence, comparing Q magnitudes, or calling it an error. |
| O7 | P1 reports a 0.22 Hz frequency step but a six-frequency ROI in section 2.10. C5 labels indices 7:12 as 4-8 Hz without supplying the input axes. | [Axis reconciliation](#o7-frequency-and-time-axis-findings) confirms that the literal grid has 18 theta bins; its positions 7:12 are not theta. Original axes remain unresolved. Approve a stated physical-grid reconstruction or recover the export; do not claim identical bins. Crop rounding can explain the time-index counts but is not verified provenance. |
| O8 | C5 expects `RevEx1_REW_FrontalChannel1..6.mat` and PUN equivalents under `code/Data/eeg`; the inspected folder contains only an empty placeholder. `bslcorrWAMat_div` was not found in the inspected code locations. C5 L83-84 references `kickers`, whose origin would have to be checked in loaded MAT variables; L288 clears variables before the self-report section later references `model` at L302. | Treat C5 as an incomplete example, not a complete pipeline. The [current review](#original-settings-and-unresolved-implementation-details) confirms trial/channel/frequency-level helper calls but not the helper calculation. Required inputs/native axes and standalone execution remain unverified. Any reconstruction needs documented decisions; do not fabricate intermediates. |
| O9 | The [channel/unit/reference review](#single-participant-channel-unit-and-reference-review) identifies default EEG classification of EOG1/EOG2, assumed voltage scaling, template-linked positions and generated fiducials, and non-informative reference/filter defaults. Physical calibration, EOG wiring, original reference/history, human artifact/component decisions and exact filters remain unresolved. [Bounded actual-signal diagnostics](#voltage-channel-and-interference-observations) identify channel-dependent variation and an in-block simultaneous transient. The [focused follow-up](#focused-transient-and-preprocessing-decision-review) characterizes its shared, brief structure and narrows the candidate configuration; its cause, physical calibration and exclusion decisions remain unresolved. | Resolve channel roles/reference and quantify unavoidable differences before preprocessing. A later Python implementation may be a documented method-level reproduction rather than an exact BrainVision rerun. |
| O10 | Appendix S1 could not be retrieved (HTTP 403); complete model comparison/supplementary tables and task permutations were not reviewed. | Keep those targets pending. A publisher-link retry on 2026-11-06 also returned HTTP 403; Appendix contents remain unreviewed. Retry an authorized public source or user-provided copy when needed; never infer missing contents from table captions. This is a source-access limitation, not a failed project environment check. |
| O11 | The read-only investigation on 2026-11-05 found 283 expectations versus 280 choices/feedback events per task. The [event reconstruction](#single-participant-event-triple-reconstruction) and [timing audit](#single-participant-timing-audit) subsequently reproduced six extra-rating-associated interval discrepancies and pause-related clock changes; source rows, affected trials, residuals and segment offsets are preserved there. | The extraction/acquisition cause remains unresolved. Preserve original events and intervals; do not reassign ratings, replace intervals, fit an offset or assume continuous recording without evidence. Establish response reference and units before interval-dependent analysis; the [bounded continuity review](#single-participant-continuity-and-boundary-review) now documents boundary-adjacent signal changes and missing imported boundary annotations; processing policy remains open before EEG use. Follow the separate [timing restrictions](#timing-information-and-permitted-uses) rather than treating every analysis as equally affected. |
| O12 | The [executed timing audit](#single-participant-timing-audit) records disagreeing TSV/SET/MNE duration representations for all current events despite agreeing onsets and marker order. | An export-unit issue is possible but unconfirmed. Neither representation establishes physical stimulus duration. Preserve raw durations and recover definitions before duration-based use; do not silently rescale or equate them with cue/reinforcer duration. Onset-based epoch requirements are separate. |
| O13 | The 2026-11-06 [local](#original-event-linkage-and-source-follow-up) and [public](#public-provenance-search-and-linkage-completion-review) source reviews found no action/response extraction or recoding implementation in the inspected locations. Observed marker patterns do not establish stable option identity. | Keep action indices and button side separate. Recover extraction definitions or equivalent provenance before claiming independently verified stable options. If unavailable, present the evidence and consequences of any restricted replication assumption for researcher judgment. The [restricted sub-s1 trial assumption](#restricted-sub-s1-fitting-and-optimizer-quality-review) has now been explicitly approved; it does not resolve physical semantics or extraction provenance. See [action semantics](#action-practice-and-response-semantics); timing provenance remains separate in O11-O12. |

## Cohort inventory and analysis readiness

**Executed 2026-11-18** on the local D1 release (ds004295 v1.0.0). The [inventory script](../scripts/inventory_cohort.py) reads the participant table, both task spans in each events TSV, channel/EEG sidecars, selected SET header/event fields, and small behavioral/model exports. FDT presence and byte count were checked against the SET header without reading signal samples. This is a digital crosswalk for the available release. Analysis inclusion remains a separate decision.

```bash
uv run --locked --no-sync python -B scripts/inventory_cohort.py
uv run --locked --no-sync python -B scripts/inventory_cohort.py --feedback-links
```

The first command prints candidate cell lists, per-task counts, ambiguous trial numbers and rating comparisons. The second prints one row per supported feedback link, with participant, task, one-based trial and behavioral cell, TSV line including header, zero-based native EEG sample, one-based SET urevent pointer and feedback valence. Both run read-only. Use the crosswalk for this release and preserve source ordinals through any later resampling or trial selection.

### Observed files and behavioral cells

The 26 distinct metadata IDs equal the 26 participant directories. Every directory has one task-task SET, companion FDT, EEG JSON, channels TSV and events TSV (130 files). Behavioral inputs are shared cell arrays in `code/Data/RevEx1_behavioralData.mat`. Each of its ten variables has 23 cells of 280 finite values: per task, action (1/2), raw feedback (0/1), expectation (3-6), positive RT and response-feedback interval. Neither button side nor this domain check identifies a physical shape. The MAT interval's presence does not validate its physical clock. P1 reports four practice trials per task; the release does not identify a reliable practice or nonresponse rule for reconstructing unexported trials. C1's zero-action deletion is order-sensitive. No zero actions occur in these supplied cells.

Counts below are within the declared REW / PUN start-end spans, in that column order regardless of which task was first. Each SET has 66 channels. Rate is 1024 Hz except sub-s7 (512 Hz). Cell numbers are one-based. An unresolved interval has other than one selection or other than one rating after its sole selection before feedback. Earlier ratings are counted in the rating column and are never silently assigned. This structural test does not certify pause timing, response semantics or artifact-free trials.

| Participant | First task | Behavioral cell | Feedback R/P | Selections R/P | Ratings R/P | Unresolved intervals R/P | Start Epoch markers |
| --- | --- | ---: | --- | --- | --- | --- | ---: |
| sub-s1 | REW | 1 | 280/280 | 280/280 | 283/283 | 0/0 | 9 |
| sub-s2 | PUN | 2 | 280/280 | 280/282 | 280/283 | 0/5 | 4 |
| sub-s3 | REW | 3 | 280/280 | 281/280 | 280/282 | 1/0 | 5 |
| sub-s4 | PUN | 4 | 280/280 | 280/283 | 283/283 | 0/3 | 6 |
| sub-s5 | PUN | none | 287/257 | 281/257 | 283/258 | 11/1 | 11 |
| sub-s6 | REW | 5 | 280/280 | 282/280 | 283/284 | 2/1 | 4 |
| sub-s7 | REW | none | 280/280 | 280/281 | 281/295 | 1/16 | 2 |
| sub-s8 | PUN | 6 | 280/280 | 280/280 | 283/280 | 0/0 | 5 |
| sub-s9 | REW | none | 280/280 | 280/281 | 281/298 | 1/17 | 7 |
| sub-s10 | PUN | 7 | 280/280 | 280/280 | 280/281 | 0/1 | 4 |
| sub-s11 | REW | 8 | 280/280 | 280/282 | 284/294 | 3/14 | 2 |
| sub-s12 | REW | 9 | 280/280 | 283/285 | 285/283 | 3/5 | 2 |
| sub-s13 | PUN | 10 | 280/280 | 281/280 | 296/288 | 17/8 | 11 |
| sub-s14 | PUN | 11 | 280/280 | 280/280 | 281/282 | 0/2 | 10 |
| sub-s15 | REW | 12 | 280/280 | 280/280 | 281/283 | 1/2 | 6 |
| sub-s16 | PUN | 13 | 280/280 | 280/280 | 284/280 | 1/0 | 11 |
| sub-s17 | REW | 14 | 280/280 | 280/283 | 282/313 | 0/34 | 11 |
| sub-s18 | PUN | 15 | 280/280 | 280/281 | 280/282 | 0/3 | 9 |
| sub-s19 | PUN | 16 | 280/280 | 280/280 | 280/281 | 0/1 | 4 |
| sub-s20 | REW | 17 | 280/280 | 280/280 | 280/280 | 0/0 | 5 |
| sub-s21 | PUN | 18 | 280/280 | 281/281 | 280/281 | 1/1 | 3 |
| sub-s22 | REW | 19 | 280/280 | 280/280 | 280/281 | 0/1 | 6 |
| sub-s23 | REW | 20 | 280/280 | 280/280 | 287/326 | 6/44 | 4 |
| sub-s24 | REW | 21 | 280/280 | 280/282 | 286/299 | 5/21 | 10 |
| sub-s25 | PUN | 22 | 280/280 | 281/280 | 305/291 | 24/9 | 6 |
| sub-s26 | PUN | 23 | 280/280 | 280/280 | 288/280 | 8/0 | 2 |

**Participant identity and feedback.** Within each independently located task span, ordered S60/61 (REW) or S80/81 (PUN) gives a complete binary history. Each task had to match exactly one of all 23 candidate cells; both tasks had to identify the same cell, mean RT had to agree with each metadata value (absolute tolerance 1e-9 in stored units), and no cell could be assigned to two people. The maximum RT difference was 4.30e-11. All 23 matched IDs had 280+280 feedback references, with no ambiguous or cross-participant cell assignments. Keys (participant, task, trial) are unique across 12,880 rows. All 560 sub-s1 references reproduced the archived feedback TSV lines, native samples and original-event pointers. RT corroborates supplied summaries; it was not reconstructed from EEG.

**Unmatched records.** Sub-s5, s7 and s9 had no candidate in either task, consistent with their recorded source exclusions (technical loss for s5, muscle artifacts for s7/s9). S5 has 257 in-span PUN feedbacks and 287 in-span REW-coded feedbacks, plus eight REW-coded markers inside the PUN span. The metadata reports 23 missing PUN trials. The excess markers were not reclassified. S7 and s9 each have 280+280 feedbacks despite having no supplied behavioral cell. These records remain in the inventory.

**Cross-file scope.** Searching each auxiliary export by content independently reproduced the 23 unique mappings in both tasks. The ActionFeedback export matched action and feedback; Markerbased matched feedback; the timing export matched RT and interval. These exports can share extraction errors. In the saved M5 PR file, chosen Q + PE uniquely identified the supplied 0/1 history for every mapped task (absolute tolerance 1e-12, including PUN on the saved scale). In the separate M5 fit file, **none of the 23 participants** had a single candidate row agreeing on all six metadata parameters at the established rounding tolerance (5e-11, zero relative tolerance). A matched PR cell does not assign a fit row. BadEEGTrials has two 1x23 cell arrays without participant IDs or verified epoch-order provenance. Neither artifact supplies a cohort exclusion list or ground truth for refitting.

### Expectation discrepancy by task order

A feedback ordinal is available even when its selection/rating history is ambiguous. We inspected the rows since the preceding same-task feedback (or task start). In the 23 matched records **227/12,880** intervals lacked a unique selection and subsequent rating under the rule above. Their candidate markers remain in the source. On the remaining **12,653** intervals, we compared the identifiable marker's raw rating code with both MAT expectation vectors at the same cell and trial. No last-response heuristic, trial shift or task relabeling was applied.

| First task | People | Comparable intervals | Disagreements with same-named MAT task | Disagreements with opposite-named MAT task |
| --- | ---: | ---: | ---: | ---: |
| REW | 11 | 6,017 | 0 | 3,797 |
| PUN | 12 | 6,636 | 4,356 | 0 |

For example, sub-s8 has one identifiable rating per selection-feedback interval in both tasks, yet 169/280 ratings per task disagree with the same-named MAT vector. The order-dependent pattern is consistent with a labeling or extraction difference. It does not identify which source produced it and does not authorize swapping arrays. It affects expectation summaries and C5 self-reported PE. Preserve both raw sources and hold affected uses. The unique feedback matches, task-appropriate feedback valence and participant identity have separate evidence. Multiple presses, pre-selection ratings and pause markers are not evidence of extra completed trials. S150/S151 counts differ for s2, s5 and s16, so the strict sub-s1 pause parser cannot be applied unchanged.

### EEG and model readiness

- All 44,262 current event rows agreed in order, exact marker spelling and sample geometry between TSV and SET. Onset equaled native sample / rate. The SET latency was TSV sample + 1; each current event referenced a unique in-range urevent of the same latency within its recording. Channel order matched across TSV and SET and across recordings. JSON reports 66 EEG and zero EOG throughout, including EOG1/EOG2 labels with unavailable types/units in channels.tsv. Reference is reported as common; physical calibration and EOG wiring/polarity remain open. MNE imports were not rerun for the cohort.
- Original Start Epoch counts ranged from 2 to 11, including the recording start. All had one boundary at SET latency 1. The 12,880 matched native feedback windows (inclusive -1.5 to +3 s) fit within recordings and do not straddle an internal Start Epoch under the provisional block definition. This does not measure filtering/padding influence, physical event latency or signal quality. Check each recording's blocks, short segments, sampling rate, target event coordinates, rank, training data, component evidence and residual QC. Source metadata exclusions and per-trial scientific inclusion have different provenance. Preserve flags with reasons and counts by task/valence. Decide O7 physical frequency bins and O8 baseline-helper reconstruction before scientific FMtheta use.
- For 7B, reuse the C2 kernel and the [existing fit and recovery evidence](#full-synthetic-recovery-and-declared-domain-regression). Cohort use of anonymous A/B, complete ordered histories, and code-based decay requires a cohort-scope decision. Keep C1/Python optimizer differences, O3/O4, held comparisons, boundary solutions and empirical M3 restrictions visible. Task order selects the reversal schedule; do not assign a fixed schedule to a task label. Do not remove trials from learning histories using EEG QC.
- The [sub-s1 fitted-model predictive check](#sub-s1-fitted-model-predictive-check) provides evidence for reviewing cohort fits, model choice and model-derived PE as a scientific predictor. Inventory, EEG QC and the descriptive task-by-feedback valence contrast can proceed independently.
- Before 7D, distinguish the task-by-valence contrast from regressions using model or self-report PE. Fit C5-style slopes at each channel/frequency/time point before ROI averaging, with valid aligned trials and within-subset standardization. Document paired denominators, signs, exclusions and departures. Weak recovery at low beta, weak kappa/gamma recovery and M4/M5 overlap constrain subsequent individual-difference claims even when numerical fits pass.

## Sub-s1 fitted-model predictive check

**Executed 2026-11-18.** The [predictive check](../scripts/check_sub_s1_predictions.py) replayed the eight archived M1/M2/M4/M5 fits using their frozen 560-row input. The input was independently matched on participant, task, trial, anonymous choice, raw feedback and feedback sample to the unchanged Stage 4 linkage table. Its feedback-code runs confirm REW first and PUN second. Each task contributes 280 trials, including all six extra-rating flags (three per task). The analysis uses the linked action and feedback sequence. Expectation ratings and EEG QC flags do not enter the C2 update. The prior restriction to anonymous option indices and the M3 hold remain in effect.

### Two predictive checks

- **Observed history.** Evaluate pre-choice softmax probabilities at trial t using observations through t−1. The per-trial observed choice probability determines NLL as the sum of negative log probabilities (280 terms, including the first trial at p=.5). The probability of staying at t is the probability assigned to the option chosen at t−1. Average these probabilities over the same trials used for the corresponding observed rates. The fitted parameters come from these data, so the diagnostic is in-sample.
- **Generated histories.** Use the existing Recovery generator and fixed fit parameters. At each trial, sample a softmax choice, draw positive feedback with the chosen option's current probability, then update C2 values. Use independent Bernoulli outcomes, initial probabilities .7 for A and .3 for B, and reverse them from the trial after 82/150/225 in REW and 86/160/223 in PUN. Values carry across reversals. The task order is specific to sub-s1. Original outcome scheduling and physical identity of the initially favored option are unverified. Include 1,000 replicates per model/task (8,000 total), specified before execution. PCG64 with root `20261111` uses reserved point key `71`, with separate choice and feedback streams. Reflecting labels gives the corresponding initially favored B distribution: stay/switch rates are identical, and the option-A share is complemented. The report presents both orientations for option-A summaries.

### Metrics and results

Stay means selecting the same anonymous option as on the previous trial. Switch is its complement. Each task has 279 eligible transitions (trials 2–280, including block crossings). Previous feedback code 1 means gain in REW and noise avoidance in PUN. Code 0 means no gain in REW and noise delivery in PUN. Positive and negative previous-feedback strata use 161/118 transitions in REW and 164/115 in PUN. The option-A share uses every choice in each block, including the initial trial. At reversal after trial b, the pre window uses choices b−9 through b, and the post window uses b+1 through b+10. The first post-window choice can reflect only the history before the reversal. The three windows give 30 transitions per side when pooled. These windows are descriptive diagnostics.

| Observed | Overall stay | Stay after positive | Stay after negative | Switch before / after, pooled | A share by block |
| --- | --- | --- | --- | --- | --- |
| REW | 209/279 | 157/161 | 52/118 | 9/30, 7/30 | 49/82, 21/68, 60/75, 11/55 |
| PUN | 220/279 | 159/164 | 61/115 | 11/30, 9/30 | 68/86, 8/74, 50/63, 13/57 |

The following columns except NLL are percentages. Simulated intervals are the 2.5th–97.5th percentiles over 1,000 replicates at fixed parameters. Replicate feedback-stratum denominators can vary. Full results preserve denominators, means, standard deviations, quantiles and observed midrank percentiles for every metric, including each reversal and block. These intervals describe the specified generator's variability.

| Model/task | Replay NLL | Conditional stay overall / positive / negative | Generated stay after negative, mean [95% interval] | Conditional switch pre / post | Generated switch pre / post, means |
| --- | ---: | --- | --- | --- | --- |
| M1 REW | 107.439 | 75.2 / 93.9 / 49.8 | 48.9 [39.6, 57.9] | 22.7 / 21.9 | 24.3 / 27.1 |
| M2 REW | 97.668 | 69.5 / 95.0 / 34.7 | 35.5 [27.9, 44.4] | 24.9 / 28.4 | 29.6 / 32.1 |
| M4 REW | 99.173 | 78.2 / 97.1 / 52.5 | 53.6 [44.7, 62.6] | 22.2 / 20.4 | 20.8 / 22.4 |
| M5 REW | 99.223 | 79.1 / 97.6 / 53.9 | 54.6 [45.2, 63.8] | 18.5 / 19.9 | 20.4 / 22.6 |
| M1 PUN | 88.593 | 80.8 / 95.1 / 60.4 | 61.5 [50.9, 72.6] | 30.2 / 24.7 | 17.0 / 23.4 |
| M2 PUN | 80.283 | 77.6 / 96.0 / 51.3 | 53.2 [44.3, 62.8] | 37.9 / 27.8 | 19.4 / 26.5 |
| M4 PUN | 82.746 | 83.6 / 97.4 / 63.9 | 64.5 [54.1, 74.5] | 26.5 / 20.7 | 14.4 / 19.2 |
| M5 PUN | 83.975 | 83.6 / 97.2 / 64.2 | 64.3 [55.0, 73.9] | 26.5 / 20.8 | 15.6 / 19.3 |

- **REW.** All four models produce higher persistence after positive feedback. Observed stay after negative feedback is 44.1%. M2 assigns 34.7% conditional and its generated mean is 35.5% (observed at the 97.1st percentile). M4/M5 assign 52.5/53.9% conditional and their simulated central intervals start above 44.1%. All four intervals encompass overall observed stay. Thus aggregate stay and NLL can obscure differences by outcome.
- **PUN.** M2 is close on negative-feedback stay (51.3% conditional, 53.2% generated, 53.0% observed). M4/M5 produce excessive persistence after negative feedback (generated 64.5/64.3%) and fewer switches before reversals. The largest observed local switch rate is 60% before reversal 3 (6/10). M1/M4/M5 central simulated intervals end at 50/40/50%, respectively. M2 reaches 60% at the upper interval endpoint, with observed midrank percentile 97.8.
- **Reversals and blocks.** Pooled observed switch rates drop by 6.7 percentage points after the boundary in each task. All eight generated mean shifts are positive, but all paired replicate central 95% intervals contain the observed shift. The direction of the mean difference and the wide variation are both relevant. Under initial-A probabilities, all observed block A shares fall inside the corresponding central intervals. The initial-B reflection puts every observed share outside those intervals. This sensitivity documents how anonymous label orientation affects comparisons. It does not establish a physical mapping.
- **Interpretation and gates.** M2 has the smallest in-sample NLL for both tasks. Its REW persistence mismatch and the PUN reversal pattern are still material for the specified summaries. M4/M5 have similar predictions on several metrics. Recovery already showed weak identification in parts of the parameter space, including alpha at low beta and kappa/gamma limits. A plausible simulated summary neither selects a model nor validates individual parameters. Extending fits needs researcher review of cohort A/B input scope, choice of model and diagnostic criteria, treatment of optimizer flags, and the sensitivity of behavioral and trial-level outputs to plausible models and the assumed feedback schedule. For Q/PE–EEG use, retain the complete learning history, align by verified keys, check predictor scaling, sign and variance within each planned subset, and quantify model dependence before adopting a regressor. The self-report PE provenance gate is separate.

### Saved results and verification

[Report and settings](../results/stage7b-sub-s1-predictive-check/report.json) contain source/code hashes and archived fit provenance. [Trial predictions](../results/stage7b-sub-s1-predictive-check/predictions.tsv) preserve separate keyed model outputs and their pre-choice probabilities, pre-update Q, and feedback-update PE. [Replicate statistics](../results/stage7b-sub-s1-predictive-check/simulation_draws.npz) preserve integer numerators and denominators with metric columns in the manifest.

```bash
uv run --locked --no-sync python -B scripts/check_sub_s1_predictions.py --output-dir results/stage7b-sub-s1-predictive-rerun
```

All eight frozen NLLs reproduced exactly. All generated histories passed generator/kernel replay (maximum absolute difference 2.42e-13 across checked quantities). Output readback passed for 2,240 keyed trial predictions, 152 simulated summaries and all input/code hashes. Twenty-four regenerated draws (first, middle and last in each model/task) matched saved counts and passed the label-reflection check. The fixed-parameter technical check is complete and available for researcher review. Cohort fitting, model adoption, exclusion decisions and EEG processing remain outside this completed check.

## Cohort EEG preprocessing and QC readiness

**Metadata and coordinate preflight, 2026-11-18.** The [7A inventory](#cohort-inventory-and-analysis-readiness) identified 23 linked recordings. All have 1,024 Hz native sampling, the same ordered 64 scalp-style labels and two auxiliary labels, and 560 unique feedback keys. The three unmatched recordings (s5, s7 and s9) remain inventoried separately. S7 is 512 Hz and would require a native-rate path if its use were ever justified. Channel types/units are unavailable in the channel tables, the EEG JSON describes a common reference and zero EOG channels, and auxiliary wiring/polarity and physical voltage calibration remain unresolved. Metadata cannot establish the empirical rank of a training matrix.

**Executed check.** The [geometry checker](../scripts/check_cohort_epoch_geometry.py) consumes the 7A crosswalk and reuses Stage 5's block-local `coordinate()`. Both commands below read metadata only. FDT signal samples, ICA solutions for new participants, and condition-level EEG outcomes were outside the check.

```bash
uv run --locked --no-sync python -B scripts/inventory_cohort.py --feedback-links | uv run --locked --no-sync python -B scripts/check_cohort_epoch_geometry.py
```

All provisional half-open blocks had even start positions and lengths, allowing exact halving. Across 39,195 current events in the 23 recordings, one non-feedback event failed the same-block rounding check. All other mapped positions were strictly increasing within each recording. All 12,880 feedback markers matched their source TSV lines, codes and samples. Their target centers remained in the original block, with absolute rounding residual at most 1/1024 s. With inclusive offsets -768 through +1536 at 512 Hz, all candidate epochs have room for 2,305 samples within their blocks. These counts precede signal QC and any scientific inclusion decision.

| Participant | Blocks | Shortest block (s) | Available REW positive / negative / PUN positive / negative | Within 6 s of block edge, same order |
| --- | ---: | ---: | --- | --- |
| sub-s1 | 9 | 24 | 162 / 118 / 164 / 116 | 3 / 2 / 9 / 2 |
| sub-s2 | 4 | 35 | 173 / 107 / 174 / 106 | 1 / 2 / 2 / 1 |
| sub-s3 | 5 | 71 | 174 / 106 / 179 / 101 | 2 / 2 / 3 / 0 |
| sub-s4 | 6 | 257 | 187 / 93 / 169 / 111 | 2 / 1 / 3 / 3 |
| sub-s6 | 4 | 393 | 138 / 142 / 168 / 112 | 0 / 1 / 1 / 3 |
| sub-s8 | 5 | 116 | 178 / 102 / 175 / 105 | 5 / 0 / 1 / 1 |
| sub-s10 | 4 | 587 | 182 / 98 / 160 / 120 | 2 / 1 / 1 / 1 |
| sub-s11 | 2 | 2154 | 169 / 111 / 156 / 124 | 0 / 2 / 1 / 0 |
| sub-s12 | 2 | 2400 | 165 / 115 / 164 / 116 | 1 / 0 / 0 / 1 |
| sub-s13 | 11 | 181 | 172 / 108 / 157 / 123 | 4 / 4 / 5 / 1 |
| sub-s14 | 10 | 52 | 166 / 114 / 167 / 113 | 5 / 2 / 3 / 3 |
| sub-s15 | 6 | 407 | 154 / 126 / 169 / 111 | 2 / 0 / 2 / 2 |
| sub-s16 | 11 | 198 | 160 / 120 / 169 / 111 | 12 / 0 / 2 / 3 |
| sub-s17 | 11 | 298 | 157 / 123 / 176 / 104 | 8 / 1 / 5 / 5 |
| sub-s18 | 9 | 217 | 172 / 108 / 179 / 101 | 2 / 4 / 6 / 0 |
| sub-s19 | 4 | 62 | 177 / 103 / 167 / 113 | 1 / 1 / 1 / 0 |
| sub-s20 | 5 | 60 | 160 / 120 / 156 / 124 | 2 / 0 / 1 / 3 |
| sub-s21 | 3 | 994 | 175 / 105 / 184 / 96 | 1 / 1 / 1 / 0 |
| sub-s22 | 6 | 42 | 185 / 95 / 184 / 96 | 2 / 1 / 1 / 3 |
| sub-s23 | 4 | 67 | 175 / 105 / 159 / 121 | 1 / 0 / 0 / 4 |
| sub-s24 | 10 | 234 | 164 / 116 / 168 / 112 | 3 / 7 / 1 / 5 |
| sub-s25 | 6 | 554 | 171 / 109 / 161 / 119 | 6 / 0 / 1 / 2 |
| sub-s26 | 2 | 2208 | 169 / 111 / 187 / 93 | 1 / 0 / 1 / 1 |
| **Total** | | | **3,885 / 2,555 / 3,892 / 2,548** | **66 / 32 / 51 / 44** |

An edge flag means fewer than 3,072 **unused samples** between either inclusive epoch endpoint and its block edge. This prioritizes 193 epochs for inspection. The smallest clearance was 47 samples (0.0918 s) for sub-s16 REW 242. With the longest provisional theta kernel (682 samples on either side), no early ROI or power-baseline support envelope exceeded a block. At the baseline's earliest sample the kernel still extends 67 samples before the extracted epoch, so padding and a low denominator can affect dB. The full display through +2 s needs samples outside the block in 33 epochs. Check support for the actual measure and account for preceding zero-phase filter effects. The 6 s margin is not a scientifically validated cutoff.

**Sub-s8 exception.** TSV line 1126 (`S150`, pause start) is at native sample 3,533,823, the last sample before a provisional junction at 3,533,824. Ties-to-even gives output sample 1,766,912, the exclusive stop of its original block. The Stage 5 all-event driver would stop; all 560 feedback references for s8 pass their separate checks. Preserve the native row, block and failure. Proposed handling is to retain the pause in the provenance table with an unresolved target coordinate and permit only independently verified feedback coordinates for epoching. If the analysis requires every marker on the output grid, hold that participant's dependent processing until a documented mapping policy is approved. No clamping, reassignment, record removal or participant exclusion was performed.

### Pilot, review and cohort execution gates

| Work | Inputs and proposed output | Verification and action on failure |
| --- | --- | --- |
| 1. Participant preparation | 7A keys, header, native rate, ordered channels, montage, event rows and block edges to a participant-specific manifest. Use new derivative paths with exclusive creation. | Check input identities, physical/digital conventions, block lengths, full event and feedback mappings separately, collisions, and epoch/support counts. Preserve exceptions. Hold only operations requiring an unresolved input. |
| 2. Representative pilot | Propose sub-s2: PUN first, four blocks, shortest 35 s, six edge candidates, intact feedback coordinates, uneven pause counts. Use task-start/end intervals for training coverage labels. Pilot original MNE import and short signal-QC windows before running its two branches. Use the existing sub-s1 outputs as historical controls. | Verify channels, annotation samples, finite signals, line noise/flat or unstable channels, montage, per-block padding, outputs and both branches' common coordinate/reference system. Hold the pilot if the channel set, calibration assumption or short-block handling is untenable. Get approval for trial settings before signal processing. |
| 3. Participant ICA and artifact review | On the ICA branch, select distributed eligible training windows, document both tasks, blocks, omitted intervals, duration, usable samples, and large artifact influence. Measure centered scalp training SVD, tolerance and singular spectrum. Fit standard Infomax at a justified dimension with recorded seed and stopping evidence only after review. | The 64-channel average reference implies a maximum spatial rank of 63 in exact arithmetic. At this preflight, only sub-s1 had measured training rank 63 (32 windows, 256 s). Check empirical rank, stable conditioning, actual weight-change trace and held-window projections. Missing coverage, unstable rank or failed convergence requires review before any transfer. Review each candidate's map, time course, spectrum, auxiliary correlation and temporary removal effects on frontal theta. Record keep/remove/undecided and reviewer reason. |
| 4. Approved application and QC | After pilot review, apply the approved method sequentially by participant. Transfer only that participant's reviewed components to a compatible analysis copy. Inspect residual artifacts and feedback epochs. | Verify channel order, rank/reference compatibility, ICA hash, authorized removal set, source/output geometry, unchanged auxiliaries and trial correspondence. Keep unresolved cases pending. Record all flags, unaffected trials and review decisions by task and valence. |
| 5. FMtheta and 7D handoff | Review pilot baseline and ROI support before trial/channel/frequency dB normalization and averaging. Retain trial-keyed pointwise dB arrays for any planned PE regressions. | Require finite power and positive baselines, explicit axes, zero-time alignment, traceable counts/reasons, coverage of each intended within-person contrast, and approved use-specific QC. Withhold only the affected endpoint or regression subset if these checks fail. |

**Minimum implementation changes for the next pilot.** Keep the [Stage 5 processing order](#execution-contract-fixed-before-implementation) and numerical routines. Supply participant, source/derivative paths, block bounds, actual array shapes and verified feedback/event references to the drivers. Replace fixed block-to-task assignments, training/transient windows, rank/63-index slices, component IDs, pilot trial IDs, expected counts and validation-report constants with measured values or reviewed participant records. Preserve fixed scientific conventions such as the 512 Hz epoch axis. Check sufficient disk space for actual arrays. Keep sub-s1-specific diagnostic examples in the historical path. The next implementation unit is a manifest and branch-input adapter for sub-s2 plus an s8 pause-edge fixture; its completion criterion is a read-only coordinate/shape check against this preflight and sub-s1's archived coordinates. Cohort signal processing requires a separate decision.

**Decisions before outcome inspection.** Approve or explicitly qualify the two-branch filter/reference/channel assumptions, participant-specific split/edge handling, and ICA training/reviewer policy. The paper targets average reference, Infomax with trained review and manual muscle screening. The Python FIR/IIR designs, analysis-branch notch, training windows and precise splits are reconstruction choices. Review signal morphology, spatial distribution, high-frequency power, auxiliary evidence and overlap with baseline/ROI support, with task-valence effects and PE associations concealed from adjudication where feasible. Record decision, reason, affected samples/channels, reviewer and unresolved cases. Training holds, diagnostic flags and final trial rejection are separate fields. A defensible choice is to preserve all constructed trials, freeze evidence-based manual retention rules and report the all-trial versus reviewed-set contrast as a prespecified sensitivity check. Alternatively report provisional all-trial descriptives while holding scientific contrasts. Absolute-voltage rejection, automatic rejection at robust z > 5, a small baseline, or a 6 s edge flag has no established cohort justification. Record the four condition denominators per participant before and after decisions. Uneven losses can alter the paired task-by-valence comparison.

**Analysis-specific release.** For valence FMtheta, require verified feedback identity (REW gain/no gain, PUN avoidance/noise), participant-specific EEG QC and an agreed physical ROI reconstruction. O7 concerns 18 physical theta bins versus six original indices without axis coordinates. O8 concerns unavailable original power arrays and baseline helper. Record cohort adoption or sensitivity of the Python reconstruction before scientific use. This contrast can proceed independently of action modeling and subjective ratings. For model-based Q/PE, also require approved cohort fits, feasible-optimum diagnostics, behavioral adequacy and model-dependence review. Preserve complete learning histories before joining retained EEG trials. Low-beta alpha instability, kappa/gamma limits, M4/M5 confusion and the sub-s1 negative-feedback/reversal mismatches restrict model claims. For self-report PE, validate rating source and trial identity separately, including the PUN-first task-label discrepancy and ambiguous responses. Do not swap arrays or use model PE to fill missing ratings. For original C5-type regressions preserve within-participant/task/valence predictor variation and pointwise standardized slopes before ROI averaging. A scalar ROI table suffices only for the corresponding scalar contrast.

## Sub-s2 pre-ICA pilot

**Executed 2026-11-25.** The researcher approved one additional participant for the existing Stage 5 branch settings. The [pilot driver](../scripts/run_sub_s2_eeg_pilot.py) supplies participant-specific geometry and reuses the Stage 5 coordinate, resampling, filter/notch and reference operators. The historical driver and outputs retain their original hashes. The [public summary](../results/stage7c-sub-s2-pilot/summary.json), [feedback coordinate table](../results/stage7c-sub-s2-pilot/trial_coordinates.tsv) and [training proposals](../results/stage7c-sub-s2-pilot/training_candidates.tsv) retain the findings and provenance. The two float64 branch arrays and detailed event/window screens are local under `data/derivatives/sub-s2/stage7c_pilot_v1/`. The candidate selection is deterministic and has no RNG seed. The FDT is identified by path and size/mtime, with hashes for the SET and sidecars.

```bash
.venv/Scripts/python.exe -B scripts/inventory_cohort.py --feedback-links | OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/run_sub_s2_eeg_pilot.py
```

The driver requires the archived sub-s1 branch arrays for the bounded regression and refuses existing output directories. Its primary signal operations use the installed MNE/NumPy/SciPy environment. An initial run stopped before writing outputs when the Windows policy blocked Matplotlib's `ft2font` DLL. The successful runner computes the 4.18 Hz Morlet support directly without the plotting driver. No figure, package change or EEG setting change was required.

### Signal and coordinate checks

- MNE opened the SET/FDT lazily at 1,024 Hz. The 66 labels, scalp coordinates, 1,692 annotation marker strings and their sample positions matched the expected geometry. The 64 scalp-style channels share the trial average reference, and EOG1/EOG2 are auxiliary labels outside that average. Numerical voltages use reader scaling. Physical calibration, auxiliary roles/polarity and acquisition reference remain unresolved.
- PUN preceded REW according to native task start/end markers: PUN samples 155–2,576,344 and REW 2,577,295–4,903,565. The four provisional Start Epoch blocks span **35, 2,481, 1,431 and 842 s**, producing **17,920, 1,270,272, 732,672 and 431,104 samples** respectively at 512 Hz. Native total is 4,903,936 samples. The Stage 5 temporal order ran per block: 161-tap polyphase decimation, ICA 1 Hz FIR or analysis 0.1–100 Hz Butterworth, 50 Hz FIR notch, then average reference. Both stored arrays are **66 × 2,451,968**, all samples finite, scalp mean below 9e-17 reader-scaled V, and auxiliaries unchanged by referencing. The range and amplitude/step quantiles are recorded separately from the physical unit assumption.
- All 560 feedback keys survived (REW 173 positive/107 negative and PUN 174 positive/106 negative). The maximum mapping residual was 1/1,024 s. All 2,305-sample epochs fit in their blocks by coordinate arithmetic. The six boundary review keys are REW 175/176/280 and PUN 1/279/280. PUN 280 has 73 unused output samples between the inclusive epoch end and its block edge. Its early theta ROI and power-baseline support lie within that block. Its display support through +2 s crosses the boundary (the only such case). The longest current kernel uses 682 samples on either side. The earliest power-baseline point still depends on zero extension 67 samples before the epoch as specified by Stage 5. This run checked geometry and did not calculate TFR.
- Local context diagnostic: at each of the three internal junctions, use 16 s of source on each side. Compare the approved separate-block padding to processing the same crop as a joined sequence, using the same resampling, branch filters/notch, scalp mean and six ROI channels. At 0–1 s from a junction the split/join RMS difference ranged 6.05–38.21 reader-scaled microvolt equivalents in the ICA branch and 11.73–73.64 in analysis. At 3–6 s the spans were about 0.0004–0.0019 and 2.26–10.44 respectively. Comparing local split against full-block split within 6 s gave at most 0.38 microvolt-equivalent RMS in analysis, showing some crop dependence. The probe changes resampling and filtering boundary contexts together. It neither isolates an individual filter effect nor establishes the physical validity of joining. Keep the approved split for the pilot and review boundary-sensitive endpoints. Any change to splitting, padding or windows needs an explicit rationale and approval.

### Training review and regressions

In the ICA branch, rank was measured on mean-centered scalp samples from 14 proposed 8 s windows (112 s). The deterministic proposal uses up to four evenly distributed nonoverlapping windows per task/block, inside actual task spans and at least 6 s from the block edges. It screened 590 such windows. PUN has 48 s (block 1: 16 s, block 2: 32 s). REW has 64 s (32 s in each of blocks 3 and 4). The shortest block fits only two windows under this proposal. The pooled, task-specific and block-specific candidate matrices all had rank 63 at `s_max * max(shape) * eps`, consistent with the scalp average reference. Pooled retained condition number was 127.69. Numerical rank and feasibility do not assess whether 112 s captures the artifact variability needed for a stable separation. Review training duration and coverage, as well as tolerance and rank if the selected signal changes. The earlier sub-s1 256 s training plan provides a comparison point, not a required duration.

The largest scalp absolute value and abrupt change in the ICA branch were at AF7, output sample 995,484 in PUN block 2 (13.13 and 10.90 reader-scaled mV equivalents). The analysis branch's largest scalp absolute value was also at this sample (7.66 mV equivalent). The peak sample falls outside all nominal feedback epochs. The corresponding high-amplitude/high-frequency screen window is 991,744–995,840 (half-open) and was outside the evenly spaced proposal. The two proposed windows in block 1 had far larger peak-to-peak ranges than the other proposed windows (1.31/1.42 mV equivalents versus up to 0.27). Review waveform duration, channel spread and propagation to nearby signal before authorizing training. These are technical review candidates. No absolute voltage rule or rejection decision was applied.

- **Sub-s1 regression.** All 560 archived native/target feedback coordinates, block assignments and signed residuals match. All nine block definitions and the saved resampler taps match. Recomputed the single shortest historical block (block 9, 24 s) in memory and compared all 66 channels on both branches. Maximum absolute difference was zero. The source and selected archive files had unchanged size/mtime, and archived manifests were read-only.
- **Sub-s8 pause regression.** The original `S150` row 1126 remains at sample 3,533,823 and is retained with an unresolved output coordinate. This is the last native sample of block 3. The block-local half-sample ties-to-even rule yields 1,766,912, exactly the exclusive stop, so the same-block mapping fails for the all-event table. The separate crosswalk path validates all 560 feedbacks. Proposed cohort disposition is to report unresolved non-feedback coordinates and use verified feedback keys for eligible consumers while holding operations that require complete event mapping. The pilot did not change the original pause meaning or adopt a new all-event rule.

**Handoff.** The sub-s2 pre-ICA run and saved-output checks passed. Before ICA, review the AF7 and short-block candidates, agree on training coverage and reviewed holds, and recheck rank on the final training selection. Reuse channel/reference compatibility checks and documented Infomax convergence review when its scope is approved. The current run leaves ICA fitting, component application, final exclusions and FMtheta pending. For cohort extension, parameterize authorized output paths and pilot decisions, formalize the distinction between unresolved non-feedback markers and verified trial coordinates, and make participant-specific review records explicit. O7/O8 and scientific use decisions stay in the cohort readiness plan.

### Sub-s2 ICA training data review

On 2026-11-25 the [read-only review](../scripts/review_sub_s2_training.py) sampled the native recording at the PUN block 2 burst, the two saved branches and the original training proposals. The [measurements](../results/stage7c-sub-s2-training-review/review.json) retain input references, channel order, window metrics and definitions. Amplitudes below use MNE reader scaling. Physical calibration and auxiliary wiring remain unresolved.

- [Burst waveforms](../results/stage7c-sub-s2-training-review/transient.png). At output 995484 (1944.305 s), the native scalp median had six positive peaks about 20–21 native samples apart. Its absolute magnitude first/last exceeded 5% of its local maximum at offsets −57/+64 samples at 1024 Hz (118 samples above threshold, about 118 ms first to last). This describes the burst envelope only. In the ±85-native-sample interval, the weakest scalp-channel correlation with the scalp median was 0.99988. EOG1/EOG2 correlations were 0.99990/0.99995. The broad, near-50 Hz oscillation supports a shared recording disturbance. An isolated AF7 contact failure or a blink alone poorly explains the native pattern. The data do not isolate the acquisition reference, electrical interference, movement or channel-specific distortion as its physical cause. After average referencing the residual peaked at AF7 (13.13 mV-equivalent ICA, 7.66 analysis), with simultaneous changes at Fp2, Fp1 and F7. The ICA AF7 peak was above half magnitude for two output samples.
- No proposed training window contains the peak. Appending the existing eight-second screen interval [991744, 995840) would give it 81.4% of combined scalp squared amplitude about the original pooled training means. This quantifies potential influence before whitening. No ICA weights were estimated. PUN 212 feedback was at output 993926 and the last epoch sample at 995462. The peak is at feedback +3.043 s. Fourteen native samples above the descriptive burst threshold fall by the last epoch sample. Preserve an epoch-tail review flag as an observation. The early 250–500 ms ROI and its existing 4.18 Hz kernel do not directly span the burst. Filter spread and the full late time range need separate consideration. No trial or channel decision follows from peak location.
- [Short-block waveforms and channel distributions](../results/stage7c-sub-s2-training-review/training_windows.png). Fp2 had the largest peak-to-peak in both block 1 candidates, 1422 and 1306 microvolt-equivalent. The largest swings clustered at 6–7 and 21–22 s respectively, with smaller intervening frontal deflections. Fp2 power below 4 Hz accounted for 96.5% and 93.2% of window Welch power. Scalp channel median peak-to-peak was 140/142 versus 41–75 in the four other PUN proposals (their channel maxima 136–269). Fp2 whole-window zero-lag correlations with EOG1/EOG2 were +0.03/−0.09 and −0.07/−0.17. These signals give limited support for an ocular attribution. Their morphology is distinct from the block 2 common burst.
- The original 14-window proposal spans four blocks, 112 s and 57,344 observations for rank 63. Its first two windows account for 53.6% of centered scalp squared amplitude in 14.3% of its samples. The other 12 are reasonable starting candidates. Keeping both preserves the historical coverage. Omitting both would give 96 s (PUN 32, REW 64) with block 1 absent. As a single diagnostic alternative, the central [10,18) s window would yield 104 s (PUN 40, REW 64) with all blocks represented. Its maximum scalp peak-to-peak was 410 microvolt-equivalent and its contribution would be 20.9% using the same original centering. This is a proposed training-only compromise, with residual imbalance. No candidate was replaced. The 256 s sub-s1 trial used a different task/block distribution. Neither elapsed time nor full numerical rank certifies stable separation.
- Before fitting, obtain researcher approval for the window list and the scope of the trial, then check finiteness, rank, conditioning, reference and channel order on the approved selection. Keep the burst out of the proposed training set. Additional windows are justified if a recurring state is underrepresented or the approved sample fails these checks. After any authorized fit, review the actual convergence trace, maps, time courses, spectra, auxiliary correspondence and projection onto withheld intervals. Consider removal only with converging physiological evidence and a temporary-copy assessment of frontal signal and feedback-related theta preservation. Training eligibility, component removal and trial eligibility remain separate decisions.

### Sub-s2 trial Infomax and component diagnostics

The approved 10–18 s block 1 window and all twelve prior long-block proposals were retained. The [fit driver](../scripts/fit_sub_s2_ica.py) added 19 temporally dispersed 8 s windows from blocks 2–4. It used the existing 590-window screen, kept at least 6 s from processing edges and the held burst window, and screened additions against each block's 95th percentiles for scalp peak-to-peak, adjacent-sample step and fast power. These cutoffs governed training additions only. By balancing tasks and spreading windows within long blocks, the sample covers 8/120/80/48 s across the four blocks, 128 s per task. It is not a duration-proportional or independently validated sampling of physiological states. The burst is held out, AF7 remains in the scalp set, and PUN 212 retains its epoch-tail review status. No task-valence effect or PE outcome entered selection. [Selected windows](../results/stage7c-sub-s2-ica/training_windows.tsv) and [settings and singular spectrum](../results/stage7c-sub-s2-ica/settings.json).

All 131,072 samples were finite with native channel order confirmed, maximum scalp-mean residual 3.44e-20 reader-scaled V, measured rank 63, retained singular-value condition number 95.31 and 33.02 samples per squared rank. The maximum window contribution was 10.2% of centered scalp energy (block 1). These checks supported a single technical fit. Standard MNE Infomax reused the sub-s1 configuration and seed 20261110. It restarted internally four times with smaller learning rates and reached squared weight change 6.84e-13 on step 133 of its final run (115.5 s). The MNE iteration attribute reads 500. Training, held burst and disjoint short-block probes reconstructed within 9.29e-17 reader-scaled V. Reloaded projections passed and the exclusion list remained empty. This is one mask and one seed. The result does not establish stability across fits. [Fit checks](../results/stage7c-sub-s2-ica/fit_checks.json).

The [diagnostic driver](../scripts/diagnose_sub_s2_ica.py) produced [63 scalp maps](../results/stage7c-sub-s2-ica/components/topographies.png), a [nine-page component atlas](../results/stage7c-sub-s2-ica/components/component_atlas.pdf), [individual metrics](../results/stage7c-sub-s2-ica/components/components.tsv) and [provisional review dispositions](../results/stage7c-sub-s2-ica/components/review.tsv). Auxiliary deflections were screened separately: EOG1 had 119 and EOG2 had 95 detections, each represented in every training window and both tasks. Counts can overlap. IC10 had recurrent sharp activity and aligned strongly to the auxiliary peaks, but its posterior Iz maximum and unverified auxiliary wiring leave the source open. IC19, IC23, IC47 and IC49 are priority focal fast-activity leads; broad anterior and theta-bearing components require preservation checks. In a ±150 ms probe about the held common disturbance, all 63 components exceeded 63 training SD at least once, versus a maximum of 9.45 SD in a separate unselected block 2 window. The burst remains a recording-level QC concern. No component was subtracted, no trial was rejected and no analysis-branch transfer or FMtheta calculation was executed. Researcher review of IDs and temporary-copy checks of signal preservation precede any approval for removal.

### Sub-s2 seed stability and temporary removal assessment

On 2026-11-26, one additional standard Infomax fit used seed 20261111 (original +1), the same 32 windows and identical scalp training matrix (SHA-256 checked), model settings and sample order. The original model remains the reference. The installed MNE 1.13.2 implementation in `mne/preprocessing/infomax_.py` restarts when a weight magnitude exceeds 1e8 and multiplies the current learning rate by 0.9. The log identifies the restart branch but does not give the individual oversized weights. During valid updates an angle over 60 degrees also scales the rate by 0.9; a squared change above 1e4 instead triggers a separate 0.5 reduction after the stopping test. Neither trace recorded a completed update above 1e4. The original restarted four times, the comparison three. Their final runs stopped at steps 133 and 219 with squared changes 6.84e-13 and 9.71e-13, both at a logged learning rate of 8.92e-10. MNE sets the iteration counter to 500 when the weight-change rule fires. Low learning rates can make updates small. Neither two stopping events nor accurate reconstruction establishes physiological separation.

The [comparison driver](../scripts/check_sub_s2_ica_seed.py) matched all components by globally maximizing the geometric mean of absolute map and training time-series correlations, independently of index, sign and scale. [All matches](../results/stage7c-sub-s2-removal-assessment/component_matches.tsv) include signed correlations, a disjoint 8 s block 2 probe, 1–100 Hz log Welch spectrum correlation, secondary matches and the original-source variance accounted for by three alternatives. Original IC19/23/47/49 matched alternate IC19/23/45/46 in both directions. Absolute training time correlations were 0.99998/0.99999/0.99832/0.99988; map correlations were 0.99998/0.99992/0.99657/0.99942. Their secondary combined scores were at most 0.171. Other components had materially weaker one-to-one matches (IC60 time |r| = 0.248). The test supports the four candidate correspondences on this mask, without claiming full decomposition stability or replacing the fitted model. [Paired maps](../results/stage7c-sub-s2-removal-assessment/paired_maps.png).

The [effect assessment](../scripts/assess_sub_s2_removal.py) used the original model on in-memory copies of analysis-branch samples (0.1–100 Hz), with four joint source back-projections and four isolated single-component comparisons. The spatial operation agreed with MNE apply on a probe and kept both auxiliaries unchanged. All 560 trial IDs were retained. Welch spectra used 2 s Hann windows, 50% overlap and a sum of 30–45 and 55–90 Hz power. Across the nine lateral channels the joint reduction was 51.27%. On individual subtraction the respective F8/FC5/T8/FC6 reductions were 56.29/86.71/53.23/43.35%. These estimates are conditional on the chosen channels and are not additive. Whole-epoch six-channel ROI Welch theta changed by −0.20%. [Channel metrics](../results/stage7c-sub-s2-removal-assessment/temporary_effects/channel_metrics.tsv).

The Stage 5 evaluation grid, time-domain baseline, taper, 7-cycle wavelets, trial/channel/bin power baseline and dB averaging were reused on each paired epoch. Relative raw ROI power over 250–500 ms and baseline-power changes had median −0.20% and −0.11%. Normalized FMtheta differences (joint minus original) had mean −0.012 dB, median −0.012 dB, and 5th–95th percentiles −0.255 to +0.211 dB. Absolute change had median 0.095 and 95th percentile 0.286 dB. REW 196 had the largest decrease (−0.551 dB, log numerator −0.331 and denominator +0.220); PUN 126 had the largest increase (+0.466 dB, numerator −0.040 and denominator −0.506). Changes do not establish noise-free or invariant theta. Among isolated subtractions, IC47 had the greatest 95th percentile absolute change (0.211 dB) and IC49 the smallest (0.085 dB). [Paired trials](../results/stage7c-sub-s2-removal-assessment/temporary_effects/paired_trials.tsv) and [waveforms, spectrum and distribution](../results/stage7c-sub-s2-removal-assessment/temporary_effects/removal_comparison.png).

The common burst remained: AF7 absolute peak 7.662 to 7.629 mV-equivalent, core scalp RMS 0.469 to 0.476 mV-equivalent. AF7 exceeded 5% of the original local peak from offsets −12 through +34 at 512 Hz (29 samples, gaps allowed) in both versions. The raw burst begins inside the PUN 212 epoch tail; its peak lies at +3.043 s. The early ROI wavelets reach only +1.832 s. Zeroing the last 77 already-filtered epoch samples on temporary probes gave no measurable early-FMtheta change in either version. This checks direct kernel overlap and cannot undo earlier zero-phase filtering. PUN 212 changed 1.581 to 1.509 dB under the joint spatial subtraction and retains its tail flag. [Burst comparison](../results/stage7c-sub-s2-removal-assessment/temporary_effects/held_burst.png) and [diagnostic summary](../results/stage7c-sub-s2-removal-assessment/temporary_effects/assessment.json).

**At the temporary-assessment handoff, removal approval was pending.** All four were supported candidates for sub-s2 removal given their focal fast activity, seed correspondence, lateral power reductions and measured trial-level tradeoffs. The recommendation was to review IC47 and the two extreme paired trials before approving the four-component transfer. No biological origin or acceptable theta-loss threshold was established. IC00/01/10 and all other components remain preserved, as do all trials. No final cleaned record, condition contrast, PE regression or cohort processing was produced.

### Sub-s2 approved ICA cleaning, feedback epochs and pointwise FMtheta

On 2026-11-26 the researcher approved IC19, IC23, IC47 and IC49 from the original seed 20261110 solution for sub-s2. The [participant approval](../results/stage7c-sub-s2-clean-epoch-theta/approval.json) binds the decision to the saved model SHA-256. The [shared post-ICA driver](../scripts/validate_clean_epochs.py) reads that record. It subtracts the four simultaneous back-projections from the 0.1–100 Hz analysis branch in time chunks and preserves the scalp64 reference and both auxiliaries. The maximum retained-source difference over the entire recording was 4.55e-12 in source units. Maximum residual in the four subtracted sources was 2.40e-12. EOG readback was exact. A second read matched the cleaned chunk digest; the full NPY file SHA-256 is ce9d5f9b7aa48b30e26e1900a7e5cd08a43273ae1c58e4809f6c61460da4a205. The model choice reflects participant-specific artifact evidence and measured signal tradeoffs. Component physiology, physical calibration and the acquisition reference remain unresolved. The earlier temporary assessment remains the historical pre-approval record.

**Trial and QC checks.** The saved 66 × 2,451,968 recording yielded 560 × 66 × 2,305 samples. Both endpoints at −1.5 and +3 s are included; sample 768 is feedback. The driver checked native TSV rows, task-specific marker values, mapped samples and blocks against the existing 7A/7C crosswalk evidence. Original TSV line and urevent survive in the [trial table](../results/stage7c-sub-s2-clean-epoch-theta/trial_qc_fmtheta.tsv); its epoch index is the array join key. Saved order is REW 1–280 then PUN 1–280; original sample coordinates show that PUN ran first. All epochs were read back against continuous samples. No ambiguous behavioral field was reassigned.

The Stage 5 within-task screening used channel-specific log peak-to-peak, step and fast power, plus anterior mean peak-to-peak (>5 scaled MAD). Counts were 30, 83, 87 and 0, respectively. Including the PUN 212 tail gives 129 signal-review candidates. Six epochs were within 6 s of a processing edge; none crossed it. Ten had at least one channel/bin with task-relative log baseline z < −5. No scalar FMtheta exceeded the absolute task-relative z > 5 screen. The combined review set contained **140 unique trials** (REW positive/negative 33/29, PUN positive/negative 41/37). All 560 remain available with final analysis status undecided. [Condition denominators and overlapping flags](../results/stage7c-sub-s2-clean-epoch-theta/condition_qc.tsv) · [QC figure](../results/stage7c-sub-s2-clean-epoch-theta/epoch_qc.png).

**Power readback.** The six-channel 7-cycle Morlet reconstruction uses the existing first-52-sample voltage baseline, 20-sample taper per end, 18 frequencies (4.18–7.92 Hz), per-trial/channel/bin arithmetic baseline power (indices 615–665) and mean dB over indices 896–1024 (250–500 ms). The archive under `data/derivatives/sub-s2/stage7c_clean_epoch_theta_v1/` retains unaveraged ROI power and normalized dB, each shaped (560, 6, 18, 129), and baseline power (560, 6, 18). Use the trial index, ordered channel names and saved physical axes for any subsequently approved pointwise regression. Its original-style order estimates pointwise slopes before averaging across the ROI. No PE regression was fitted. Every saved scalar matched the temporary joint-removal diagnostic; channel high-frequency power agreed within 5.56e-16 relative error. Baselines were finite and positive; recomputing dB and the ROI means from the saved arrays passed throughout. Direct time-domain convolution at two channel/frequency pairs on three epochs agreed within 9.77e-15 dB pointwise. All nine local derivative files passed a separate SHA-256 readback. [Validation, file inventory, hashes and settings](../results/stage7c-sub-s2-clean-epoch-theta/validation.json).

**Support and use limits.** The 682-sample maximum kernel half-width gives the earliest baseline coefficient a 67-sample dependence before the epoch. The primary calculation retains implicit zero extension. In a bounded sensitivity check (six edge flags, PUN 212 and the lowest standardized baseline case, PUN 234), extend each epoch by up to 682 available same-block samples, subtract its original 52-sample mean, preserve its epoch taper, convolve and crop back to the original axis. The maximum absolute scalar change was 9.26e-6 dB (REW 175). This does not establish edge-free filtering or equivalence at every display time. PUN 280 lacks complete block support through the full +2 s display; all early ROI and baseline support fits within the blocks. PUN 212 retains the residual common disturbance tail and amplitude, step and fast-power flags. Its FMtheta was 1.50928 dB. Direct wavelet support ends at +1.832 s, before the burst peak at +3.043 s; earlier zero-phase filter spread remains unresolved. O7 (paper grid vs original six bins) and O8 (original intermediate arrays and baseline helper unavailable) still limit original-method equivalence.

**Cohort handoff.** Use one participant record and common output schema. Automate channel/order, native rate, task spans, per-block sample transforms, feedback-only linkage, matrix/rank, readback hashes and axis checks. Use common guarded windows, task/block coverage and signal screens to propose training samples; review unrepresented states, unusual rank/conditioning, instability and transients before use. Require researcher-adjudicated component IDs bound to each participant's fitted model, paired high-frequency and baseline/ROI preservation checks, and a recorded removal decision before writing a cleaned derivative. Do not copy either pilot's window coordinates or component IDs. Preserve the sub-s8 S150 native event and failure reason with an unresolved output sample; use the separately verified feedback references for epochs. Hold any consumer requiring a mapped pause. The post-ICA driver currently expects the pilot preparation, original-model assessment and trial tables in their documented schemas. Supply compatible participant records and address outliers locally before cohort use. Freeze outcome-independent trial review criteria, including when a flag affects the early ROI, baseline or late display, and report task/valence denominators before scientific contrasts. No cohort-wide run or trial exclusion was approved.

Git Bash invocation for this archived run (requires its historical inputs and fresh output destinations):
```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/Scripts/python.exe -B scripts/validate_clean_epochs.py results/stage7c-sub-s2-clean-epoch-theta/approval.json
```

### Approved cohort EEG processing and trial-use policy

The researcher approved this policy at the Stage 7 checkpoint. Stage 7A completes inventory and digital linkage for 23 recordings and 12,880 feedback trials. In Stage 7B the sub-s1 predictive check is complete and cohort fitting remains pending. Stage 7C technical execution and validation cover sub-s1 and sub-s2. Cohort execution and per-trial adjudication remain pending. Stage 5 and 6 retain limited completion. Stage 7D and Stage 8 await their respective inputs and approvals.

**Common processing.** Apply the validated [blockwise two-branch contract](#execution-contract-fixed-before-implementation) and [feedback geometry checks](#cohort-eeg-preprocessing-and-qc-readiness). Use the verified feedback crosswalk as the epoch input. For sub-s8 retain the original S150 row, native sample, block and failed output mapping in the event record. Proceed with independently verified feedback coordinates and hold consumers that require the mapped pause. Use existing padding, filter/notch, reference and 512 Hz grid settings. Verify measured channel order, finiteness, per-block lengths, event keys, stored arrays and numerical rank. Preserve auxiliary roles, physical calibration and original-reference uncertainties.

**ICA.** Propose nonoverlapping 8 s windows inside actual task spans and with the established 6 s training guard. Seek temporal and block coverage of both tasks, using approximately 256 s as a planning target. Record window-level amplitude, steps, fast power and energy concentration, uncovered blocks and the rationale for training holds. Review extreme recording disturbances and retain representative recurring artifact activity where possible. Verify the final training matrix and record singular values, rank and conditioning. An initial standard Infomax fit with the existing settings and seed 20261110 is authorized when the common checks pass. Investigate unexpected rank or unstable conditioning before fitting. Use a second seed only when convergence or a disputed separation could affect the removal decision. Review maps, time courses, spectra and auxiliary correspondence, then test proposed subtraction on the analysis branch for fast-power reduction and preservation of baseline and feedback-related theta. Bind any participant-specific approval, including an empty removal list, to the fitted model hash and selected component IDs.

**Trial use.** The primary analysis set is the support-specific QC set. The sensitivity set includes every trial that can be calculated for the endpoint. Store technical unusability, screen flags and researcher dispositions (include, exclude or hold) separately for early FMtheta, late TFR display and PE regression. Check the time-domain mean interval and the full baseline and ROI wavelet support, including plausible effects of preceding filtering and reference. A verified artifact that materially contaminates the measurement is grounds for exclusion from its QC set. An isolated late artifact can affect the display and permit early-ROI use after support review. Insufficient evidence warrants a hold for the affected endpoint. Nonpositive or nonfinite baselines, invalid sample geometry and unverified joins prevent use of the affected measurement. A low positive baseline, edge proximity or a robust-z flag triggers review without automatic rejection. Preserve the trial archive and the full behavioral learning sequence, including trials omitted from EEG analyses. Freeze QC decisions before comparing condition effects, mask labels and predictors where practical, and record reasons and denominators by task and valence. The paper used manual artifact marking and trained review. The Python policy uses explicit signal support and documented adjudication, which can retain late-only cases under a different rejection scope. It does not recover the original trial mask. Existing pilot flags and unresolved cases retain their current dispositions.

**FMtheta and sensitivity.** The primary limited Python replication uses the [Stage 5 configuration](#executed-configuration-and-calculation-order) with 18 bins, 51 power-baseline samples and implicit zero extension. Keep the trial-indexed pointwise ROI power and dB arrays plus baseline power. Use the three existing illustrative six-bin subsets for O7 and the existing 53-sample endpoint comparison for baseline sensitivity. The original six-bin coordinates and baseline helper/intermediates remain unresolved under O7/O8. Preserve the earlier bounded same-block-context checks and use targeted probes in the initial batch and when new support risks appear. The detector flags and the pilot context results do not establish a cohort-wide padding effect.

**Batch and backup.** The first cohort batch is sub-s3 (REW first) and sub-s8 (PUN first). Use common per-participant inputs and QC outputs and track preflight, preparation, ICA, approval, post-ICA checks and endpoint adjudication. A failure holds the affected participant or dependent endpoint. Resume from verified inputs in a fresh attempt path and preserve incomplete attempts as evidence. Actual removal still requires individual authorization. Existing large EEG arrays, detailed QC and working models belong under the ignored derivative tree. Preserve approved records, compact QC evidence and source provenance in Git. Future backups are incremental against preserved snapshots by project-relative path and verified content hash. The checkpoint repairs participant derivative discovery. Incremental copy and restore verification remain implementation work. Independent valence analysis, model-based PE and self-report PE retain the separate gates under [analysis-specific release](#cohort-eeg-preprocessing-and-qc-readiness).

## Replication versus this project's additional exploration

Replication includes reproducing clearly identified original analyses, including those the authors themselves labeled exploratory. This project's separate individual-difference exploration remains unimplemented: no hypotheses, parameter-behavior correlations, parameter-FMtheta regressions, covariates, or multiplicity plan have been selected.

Before individual-difference exploration, verify model identifiability/reliability, trial and participant alignment, exclusions, EEG feature construction, and the small effective sample size. Supplied M5 parameters can be inspected as supplied estimates later, but are not proof of successful refitting or reliable individual differences. Interpret any later associations as exploratory and noncausal. New model development and game/NPC implementation remain outside scope.

## Verification performed and next work

The paper/code source review inspected P1/P2 and the five MATLAB source files, checked the small participant/event metadata, reconciled metadata exclusion counts/reasons, and documented source availability and discrepancies. It did not execute MATLAB, load MAT contents or EEG signals, reconstruct event trials, fit models, preprocess EEG, produce statistical results, or modify source data. Environment files and dependencies are unchanged.

Subsequent execution sections above retain the participant/trial checks, timing audit, artifact review, original-event links and public-source follow-up with their dates and verification limits. Current status belongs to the [roadmap](../ROADMAP.md#4-behavioral-data-and-eeg-event-linkage); scientific-use conditions belong to [analysis-specific prerequisites](#analysis-specific-prerequisites). Update the affected B/M/E/S rows and O issues when new evidence or a justified decision changes them. No correction, exclusion or downstream scientific analysis is implied by this document review.
