# Methods-to-Implementation Mapping

Last reviewed: 2026-11-09. Project baseline: `c0138ad` (`feat: add single-participant EEG loading check`).

## Purpose and evidence status

This is a living methodological verification document for replication of Stolz, Pickering, and Mueller (2023). The initial source review and mapping are documented; an analysis pipeline is not yet implemented. It connects paper locations and public source code to current project code, verification evidence, and unresolved decisions. Update the same rows as implementation and execution become available; do not replace unknown settings with library defaults without recording the deviation.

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

The count and reason categories agree. The participant IDs come from metadata, not from an explicit ID list in the article. At the initial source review, a replication cohort and participant-ID-to-MAT-array-index map were not implemented. The bounded check below now supports sub-s1 correspondence in `RevEx1_behavioralData.mat`; a cohort crosswalk remains unvalidated. A missing exclusion entry is not an independent EEG quality assessment. `sub-s1` was a technical loading example, not a scientifically validated inclusion decision.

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
| B3 | Choice, self-paced positive-feedback expectation (0-3), visual feedback cue, and later reinforcer are distinct events. Section 2.5, Figure 1. | D1 marker dictionary below; C5 L317-326 recodes stored expectation codes 3-6 into 0, 1/3, 2/3, 1. | sub-s1 behavioral/event table implemented with 280/280 expectation-code matches per task and separate raw/derived representations. Six extra ratings retained in the non-trial table; TSV/SET/MNE marker/onset agreement checked by the timing audit. No EEG epochs implemented. | Event codes agree with the supplied MAT expectations in order. Extra-rating meaning, behavioral extraction provenance and physical cue/reinforcer timing remain unresolved. |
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
| M1 | Per-participant, per-task Q learning; selected value updated by learning rate times PE; softmax inverse temperature beta. Sections 2.6.1-2.6.2, PDF pp. 5-6. | C2 initializes REW values at 0 and PUN at -1, computes choice probability before updating, and returns negative LLE. | No project model implementation, fitting, or parameter estimation. | Verify action/feedback coding and initialization; implement stable likelihood calculations when fitting is authorized. Distinguish choices, expectations, and PEs. |
| M2 | Five candidates: Vanilla (alpha, beta); DualUpdate (+kappa); Time (+lambda); Decay (+gamma, positive-feedback trials); DecayAll (+gamma, every trial). Section 2.6.3. | C2 model branches; C1 fits models 1-5. P1 section 3.2/Table 2 reports M5 as selected. | No candidates fitted or selected by this project. D1 `M5_*` columns are supplied estimates, not new fits. | Replication of model comparison requires more than loading supplied M5 parameters. Resolve O3-O5 before adopting code or paper equations. |
| M3 | Ten starts; 10,000 iteration cap; beta bounds 0-10 and alpha/gamma/kappa 0-1. Time-model lambda bounds 1 to infinity are specified separately in section 2.6.3. Section 2.6.1. | C1 L37-81 sets maxima, seed via `rng('default')`, starts, and interior-point optimization. | Not implemented or run; no MATLAB dependency introduced. | The generic bounds sentence and the special lambda range must not be conflated. C1 optimizer-bound dimensions require review (O5); MATLAB/Python optimizer behavior is not assumed equivalent. |
| M4 | Model PE = outcome minus pre-update chosen value; self-report PE = feedback minus normalized expectation. Section 2.6.2; footnote 3. | C3 replays fitted models; C5 L317-334 rescales expectation codes and forms self-report PEs. | No project PE implementation or model replay. Stored M5 Q/PE correspondence was [checked for sub-s1](#saved-model-and-rejection-array-correspondence); other models and scientific validity remain unverified. | C3 uses context 1 for both tasks, unlike C1. A consistent additive shift can preserve PEs/probabilities. The stored M5 0/1 outcome scale supports the context-1 observation; fit-versus-replay equivalence still needs model validation before copying Q values or declaring a bug (O6). |
| M5 | Pseudo-R-squared relative to random choice, AIC and BIC; M5 parameter/fit summary in section 3.2/Table 2. | C4 uses 280 trials and k=2 for M1, k=3 otherwise. C2/C1 objective sign differs from the sign assumed by C4 formulas. | Not implemented; no model comparison result reproduced. | Resolve likelihood sign, ranking convention, and effective trial count (O4). Separate source-compatible reported scores from conventional information criteria if both are later reported. |

## EEG mapping

| ID | Original method / paper location | Available evidence | Current implementation and verification | Differences / open decisions |
| --- | --- | --- | --- | --- |
| E1 | BioSemi ActiveTwo 64-channel acquisition at 1,024 Hz. Section 2.8, PDF p. 7. | D2 has 66 exported channels including EOG1/EOG2; sub-s7's D1 comment says 512 Hz. | [scripts/check_eeg_loading.py](../scripts/check_eeg_loading.py): explicit one-file selection, `read_raw_eeglab(..., preload=False)`. The single-participant loading check opened sub-s1 and read three 1-second blocks; 66 channels, 1,024 Hz, 4,702,208 samples, 4,592 seconds, 1,704 annotations; sampled values finite. Not rerun during the source review or documentation restructuring. | Exported channel count is not the paper's scalp-channel count. D2 types/units are `n/a`, and its EEG JSON says zero EOG. Channel types, units, reference, imported positions, and native acquisition/preprocessing history remain unvalidated. |
| E2 | ICA preparation: downsample to 512 Hz, 1 Hz high-pass, 50 Hz notch, average reference, manual muscle screening before/after infomax ICA; trained rater removes blink components. Section 2.8. | Paper method; no raw preprocessing script found in the inspected code locations. | Not implemented; no filtering, resampling, re-reference, ICA, or artifact marking run. | Filter design/order, notch implementation, resampling method, reference channel set, component decisions, and human ratings are not recoverable from method labels alone. Do not silently substitute an automated pipeline. |
| E3 | Apply saved artifact markers/ICA solution to a separately filtered 0.1-100 Hz analysis copy; reject marked trials; feedback epochs -1.5 to +3 seconds. Section 2.8. | The initial source review established that `code/Data/RevEx1_BadEEGTrials.mat` exists. Its first-cell index structure was [checked](#saved-model-and-rejection-array-correspondence); participant/trial correspondence remains unvalidated. | No epochs or rejected trials produced. The [native window geometry](#native-feedback-window-geometry) was checked without reading signal samples. | Establish compatibility and availability of original artifact markers/ICA matrices. The 1 Hz ICA branch and 0.1 Hz analysis branch must remain distinct. Notch handling and filter transfer details need explicit settings. |
| E4 | Time-domain baseline -1.5 to -1.4 seconds, 20-sample cosine-square taper, complex Morlet parameter f/sigma_f=7; reported frequencies 0.22-50 Hz in 0.22 Hz steps; then crop to -0.3 to +2 seconds. Section 2.9, PDF p. 7. | Paper method; C5 starts from precomputed power rather than generating wavelets. | Not implemented; no time-frequency transform executed. | Reconstruct the exact frequency vector, wavelet normalization/support, padding, taper placement, and edge handling. Do not assume an MNE argument alone reproduces the original transform. See O7 for the frequency-axis mismatch. |
| E5 | Frequency-wise dB normalization relative to mean -300 to -200 ms power; FMtheta ROI 4-8 Hz, 250-500 ms, averaged across Fz/F1/F2/FCz/FC1/FC2. Section 2.9. | C5 uses `10*log10(bslcorrWAMat_div(...))`, baseline indices 1:53, frequency indices 7:12, time indices 283:411. | Not implemented; no FMtheta value or figure produced. | Baseline helper and native axes are unavailable in inspected paths. Establish whether normalization is per trial or uses another averaging level. Do not copy one-based MATLAB indices into Python slices or treat comments as verified axes. |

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
| O3 | P1 section 2.6.3, PDF p. 6, prints reward non-selected update `(1-gamma)*(1+Q)`. C2 L114/L138 instead uses `(1-decay)*Q`. The punishment expressions agree in form. Both publisher text and PDF were checked. | This is an observed equation/code discrepancy, not a resolved typo. Do not silently select a formula. Before modeling, establish a documented replication target and compare against saved fits/PEs or further author material as available. |
| O4 | C2 L150 returns negative LLE; C1 stores that objective. C4 L65-72 nevertheless uses `-2*stored_value + penalty` and L111-120 ranks absolute mean scores. It also fixes n=280. | Static inspection identifies an objective-sign/ranking inconsistency relative to conventional AIC/BIC. Its effect on supplied results is untested. Validate likelihood signs, retained trial counts, saved artifacts, and the reported score convention before comparison; do not silently flip reported numbers or declare the published ranking reproduced. |
| O5 | C1 L100/L136 supplies five starting values, eight lower-bound entries, and five upper-bound entries. The lambda lower bound described in P1 is not clearly represented at the fifth position. Actions are removed at L84-85 before the corresponding zero-action mask is used for feedback at L87-88; the time array is not filtered there. | Optimizer-bound dimensions and missing-trial alignment need explicit validation. The initial source review did not test MATLAB execution or zero actions in actual arrays. The subsequent sub-s1 builder checked action codes against 1/2 and rejected a synthetic action=0 input; original missing-response handling, other participants' missingness, and MATLAB runtime behavior remain untested. Avoid claiming either that the distributed driver runs unchanged or that every supplied fit is invalid. |
| O6 | C1 fits punishment with context 2, whereas every punishment call in C3 L58/L61/L64/L67 uses context 1. C2 implements a reward/outcome shift and different initial values by context. | A consistent additive shift (`Q_shifted = Q_punishment + 1`, `R_shifted = R_punishment + 1`) preserves prediction errors and softmax probabilities; C2's reward and punishment decay updates also transform consistently. This is an algebraic inference conditional on consistent input coding. Verify with the actual input/saved arrays before accepting equivalence, comparing Q magnitudes, or calling it an error. |
| O7 | P1 reports a 0.22 Hz frequency step but a six-frequency ROI in section 2.10. C5 labels indices 7:12 as 4-8 Hz without supplying the input axes. | Exact frequency sampling is unresolved. Recover axes or transform settings before defining wavelets or reducing the ROI. Paper names/array indices alone do not establish identical physical frequency bins. |
| O8 | C5 expects `RevEx1_REW_FrontalChannel1..6.mat` and PUN equivalents under `code/Data/eeg`; the inspected folder contains only an empty placeholder. `bslcorrWAMat_div` was not found in the inspected code locations. C5 L83-84 references `kickers`, whose origin would have to be checked in loaded MAT variables; L288 clears variables before the self-report section later references `model` at L302. | Treat C5 as an incomplete reusable example, not a complete raw-to-statistics pipeline. Availability of required inputs/helper functions and standalone execution is unverified. Reconstruct only with documented methodological decisions; do not download or fabricate intermediates automatically. |
| O9 | Paper scalp-channel description and D2's exported 66 channels/EOG metadata differ; original human artifact/component decisions and exact digital filters are not recovered. | Resolve channel roles/reference and quantify unavoidable differences before preprocessing. A later Python implementation may be a documented method-level reproduction rather than an exact BrainVision rerun. |
| O10 | Appendix S1 could not be retrieved (HTTP 403); complete model comparison/supplementary tables and task permutations were not reviewed. | Keep those targets pending. A publisher-link retry on 2026-11-06 also returned HTTP 403; Appendix contents remain unreviewed. Retry an authorized public source or user-provided copy when needed; never infer missing contents from table captions. This is a source-access limitation, not a failed project environment check. |
| O11 | The read-only investigation on 2026-11-05 found 283 expectations versus 280 choices/feedback events per task. The [event reconstruction](#single-participant-event-triple-reconstruction) and [timing audit](#single-participant-timing-audit) subsequently reproduced six extra-rating-associated interval discrepancies and pause-related clock changes; source rows, affected trials, residuals and segment offsets are preserved there. | The extraction/acquisition cause remains unresolved. Preserve original events and intervals; do not reassign ratings, replace intervals, fit an offset or assume continuous recording without evidence. Establish response reference and units before interval-dependent analysis; review discontinuities before EEG use. Follow the separate [timing restrictions](#timing-information-and-permitted-uses) rather than treating every analysis as equally affected. |
| O12 | The [executed timing audit](#single-participant-timing-audit) records disagreeing TSV/SET/MNE duration representations for all current events despite agreeing onsets and marker order. | An export-unit issue is possible but unconfirmed. Neither representation establishes physical stimulus duration. Preserve raw durations and recover definitions before duration-based use; do not silently rescale or equate them with cue/reinforcer duration. Onset-based epoch requirements are separate. |
| O13 | The 2026-11-06 [local](#original-event-linkage-and-source-follow-up) and [public](#public-provenance-search-and-linkage-completion-review) source reviews found no action/response extraction or recoding implementation in the inspected locations. Observed marker patterns do not establish stable option identity. | Keep action indices and button side separate. Recover extraction definitions or equivalent provenance before claiming independently verified stable options. If unavailable, present the evidence and consequences of any restricted replication assumption for researcher judgment; none has been adopted. See [action semantics](#action-practice-and-response-semantics); timing provenance remains separate in O11-O12. |

## Replication versus this project's additional exploration

Replication includes reproducing clearly identified original analyses, including those the authors themselves labeled exploratory. This project's separate individual-difference exploration remains unimplemented: no hypotheses, parameter-behavior correlations, parameter-FMtheta regressions, covariates, or multiplicity plan have been selected.

Before individual-difference exploration, verify model identifiability/reliability, trial and participant alignment, exclusions, EEG feature construction, and the small effective sample size. Supplied M5 parameters can be inspected as supplied estimates later, but are not proof of successful refitting or reliable individual differences. Interpret any later associations as exploratory and noncausal. New model development and game/NPC implementation remain outside scope.

## Verification performed and next work

The paper/code source review inspected P1/P2 and the five MATLAB source files, checked the small participant/event metadata, reconciled metadata exclusion counts/reasons, and documented source availability and discrepancies. It did not execute MATLAB, load MAT contents or EEG signals, reconstruct event trials, fit models, preprocess EEG, produce statistical results, or modify source data. Environment files and dependencies are unchanged.

Subsequent execution sections above retain the participant/trial checks, timing audit, artifact review, original-event links and public-source follow-up with their dates and verification limits. Current status belongs to the [roadmap](../ROADMAP.md#4-behavioral-data-and-eeg-event-linkage); scientific-use conditions belong to [analysis-specific prerequisites](#analysis-specific-prerequisites). Update the affected B/M/E/S rows and O issues when new evidence or a justified decision changes them. No correction, exclusion or downstream scientific analysis is implied by this document review.
