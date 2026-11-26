# Reward-Punishment Learning

## Project Overview

An independent cognitive neuroscience research project investigating reward gain and punishment avoidance learning using publicly available behavioral and EEG data.

- **Replication:** reproduce the original study's behavioral, reinforcement-learning, and EEG analyses where the available data and methods permit, documenting differences and reproducibility limits.
- **Exploratory Research:** investigate individual differences in learning and their relationships with behavioral performance and feedback-related frontal midline theta (FMtheta), after validating the data and model estimates.

Developing a new reinforcement-learning model is outside the current scope.

## Research Questions

- To what extent can the original behavioral, reinforcement-learning, and EEG analyses be reproduced?
- What methodological differences arise between the original analyses and a Python reproduction?
- How might estimated individual reinforcement-learning parameters, such as learning rate (α) and inverse temperature (β), differ between reward gain and punishment avoidance learning, and how might they relate to behavioral performance and feedback-related FMtheta within each task?

The individual-difference question is provisional and exploratory. Specific hypotheses, measures, and statistical methods will be determined after data and model validation. Parameter-estimation reliability and comparability across tasks remain to be validated. Associations will not be interpreted as causal or confirmatory findings.

## Original Study & Dataset

Stolz, C., Pickering, A. D., & Mueller, E. M. (2023). Dissociable feedback valence effects on frontal midline theta during reward gain versus threat avoidance learning. *Psychophysiology, 60*(5), e14235. [Article DOI](https://doi.org/10.1111/psyp.14235).

Data source: [OpenNeuro ds004295, version 1.0.0](https://openneuro.org/datasets/ds004295/versions/1.0.0), [dataset DOI](https://doi.org/10.18112/openneuro.ds004295.v1.0.0). Local dataset metadata declares a **CC0** license. Original data are kept outside this repository as read-only input.

The [Methods Mapping](docs/methods_mapping.md#participant-reconciliation) records dataset correspondence, participant exclusion evidence, metadata inconsistencies, and the limits of those checks.

## Methodology Overview

The **planned replication**, guided by the original study, comprises:

- **Behavioral analysis:** establish trial identities, choices, feedback, expectations, and reaction times; reproduce the specified performance and adjustment measures.
- **Reinforcement learning:** fit established Q-learning candidates to estimate parameters, expected values, and prediction errors. Numerical checks and model validation are planned before using estimates for individual differences.
- **EEG analysis:** implement justified preprocessing and EEG epochs time-locked to feedback; measure FMtheta using time-frequency analysis; reproduce the original feedback-valence effects and regression analyses relating model-derived prediction errors to FMtheta; document differences between the Python implementation and the original analysis methods.

The **proposed extension** examines relationships between supported learning parameters, behavioral measures, and FMtheta. Its analysis choices depend on the validated replication inputs and results. Detailed original methods, implementation gaps, and proposed departures are distinguished in the [Methods Mapping](docs/methods_mapping.md).

## Research Workflow

Research is ongoing. [ROADMAP.md](ROADMAP.md) maintains the revisable research plan, completion criteria, and current progress. The [Methods-to-Implementation Mapping](docs/methods_mapping.md) is the living record of sources, methodological decisions, implementation and execution evidence, and unresolved issues.

## Setup & Data Configuration

Use **Python 3.11** (`>=3.11,<3.12`), Git, and uv. Install uv using the [official Windows instructions](https://docs.astral.sh/uv/getting-started/installation/), then reopen Git Bash if needed.

For a checkout at the path below, run in **Windows Git Bash**; adjust the directory if your checkout is elsewhere:

```bash
cd /c/repository/reward-punishment-learning
uv sync --locked
if [ ! -e config.local.json ]; then
  cp config.example.json config.local.json
fi
```

Dependencies are reproduced from [uv.lock](uv.lock); see [uv's locking and syncing guidance](https://docs.astral.sh/uv/concepts/projects/sync/). uv creates the project-specific `.venv`. In VS Code, select `.venv/Scripts/python.exe`; activation is optional when using `uv run`.

Edit `config.local.json` to point to your external dataset directory. [config.example.json](config.example.json) provides the required `data_root` string:

```json
{
  "data_root": "C:/repository/ds004295"
}
```

Forward slashes are safe in Windows JSON. Relative data paths are resolved against the project root. The local configuration is excluded from Git, and an existing configuration is preserved by the setup commands above.

Check directory accessibility and, optionally, run the available minimal EEG loading check:

```bash
uv run --locked python scripts/check_data_path.py
uv run --locked python scripts/check_eeg_loading.py --eeg-file sub-s1/eeg/sub-s1_task-task_eeg.set
```

The first command checks configuration and directory existence. The second opens the specified recording without full signal preloading and reads three short blocks; `--eeg-file` is relative to `data_root`. Neither command performs preprocessing or scientific analysis.

For the implemented Stage 5 trial workflow, follow the ordered execution records in the [Methods Mapping](docs/methods_mapping.md#completion-criteria-and-reproducibility-assessment), including the preceding behavioral/event linkage. A fresh checkout also needs the preserved [inspection-window definitions](results/stage5-sub-s1/raw_quality_windows.tsv). From the project root in Git Bash, restore this small input only if absent:

```bash
mkdir -p data/derivatives/sub-s1
if [ ! -e data/derivatives/sub-s1/raw_quality_windows.tsv ]; then
  cp results/stage5-sub-s1/raw_quality_windows.tsv data/derivatives/sub-s1/raw_quality_windows.tsv
fi
```

Stage 5 scripts refuse existing output directories. The [archived pilot review](results/stage5-sub-s1/pilot_review.json) records the historical decision; a new pilot requires its own reviewed decision before full FMtheta calculation. Public results do not replace intermediate arrays or make the pipeline a one-command replay. The latest [Windows runtime recheck](docs/methods_mapping.md#runtime-availability-on-2026-11-09) found a Pandas DLL policy block affecting linkage scripts; the environment has not been repaired.

For another PC, follow the [restore guide](docs/restore.md): obtain OpenNeuro ds004295 v1.0.0, recreate the uv environment, and restore ignored research state from the external three-group backup. Detailed EEG arrays and individual recovery runs stay local; the guide distinguishes historical restoration from new execution.

## Results & Limitations

**Provisional core FMtheta estimates are available for all 560 sub-s1 feedback trials; final trial inclusion and scientific adoption remain undecided.** The [calculation and validation record](docs/methods_mapping.md#trial-fmtheta-computation-and-real-data-validation) documents the reconstruction assumptions, preserved artifact flags and sensitivity checks. These single-participant measurements do not establish reproduction of the original cohort results. Environment and single-recording loading evidence is preserved in [initial technical checks](docs/validation/initial_checks.md). A bounded sub-s1 linkage investigation has also produced provisional behavioral/event tables and timing diagnostics. The [linkage evidence and analysis-readiness review](docs/methods_mapping.md#linkage-evidence-and-analysis-readiness) distinguishes supported source correspondence from unresolved action meanings, timing conventions and downstream analysis requirements.

The single-participant technical workflow now includes two preprocessing branches, reviewed ICA cleaning, feedback epochs and core FMtheta extraction. **Stage 5 is limited completion**. [Restricted sub-s1 reinforcement-learning trial fits](results/stage6-sub-s1-trial-v2/summary.json) are now available under explicitly approved input assumptions; [Synthetic parameter/model recovery](docs/methods_mapping.md#full-synthetic-recovery-and-declared-domain-regression) has been executed with documented quality and identification limits. Cohort replication and individual-difference analyses remain future work in the [roadmap](ROADMAP.md).

**Stage 6 is limited completion.** Inspect the [recovery aggregate](results/stage6-recovery-full/aggregate.json), [audit](results/stage6-recovery-full/audit.json), [parameter recovery](results/stage6-recovery-full/parameter_recovery.png), [model recovery](results/stage6-recovery-full/model_recovery.png), and [6400-row reaggregation table](results/stage6-recovery-full/sequence_metrics.tsv). The table extracts existing measurements/statuses; detailed histories and optimizer checkpoints are retained locally and in backups. [Reproduction instructions](docs/restore.md#published-results-and-new-recovery-runs) use a new output path and do not require private pilot details.

![Provisional sub-s1 FMtheta distributions](results/stage5-sub-s1/fmtheta_trial_distributions.png)

All 560 trials are shown without final exclusions. Crosses indicate the prior signal/edge flags (114 trials), not the expanded union including low-baseline flags (122 trials). Positive/negative signs denote feedback valence: PUN positive means successful avoidance, unlike the paper's punishment-presence notation. These are descriptive single-participant estimates, not inferential replication results.

| Inspectable evidence | Published outputs |
| --- | --- |
| Trial measurements and condition summaries | [Trial table with QC flags](results/stage5-sub-s1/trial_fmtheta.tsv), [condition summary](results/stage5-sub-s1/condition_summary.tsv) |
| Feedback-epoch quality | [Quality distribution](results/stage5-sub-s1/epoch_quality_distribution.png), [representative epochs](results/stage5-sub-s1/representative_epoch_qc.png) |
| ICA selection evidence | [IC00](results/stage5-sub-s1/IC00_review.png), [IC01](results/stage5-sub-s1/IC01_review.png), [IC04](results/stage5-sub-s1/IC04_review.png), [IC05](results/stage5-sub-s1/IC05_review.png), [IC07](results/stage5-sub-s1/IC07_review.png), [IC15](results/stage5-sub-s1/IC15_review.png); [individual-removal effects](results/stage5-sub-s1/feedback_theta_changes.png), [authorized joint-removal comparison](results/stage5-sub-s1/joint_feedback_comparison.png) |
| Method sensitivity | [Trial comparisons](results/stage5-sub-s1/method_sensitivity.tsv), [condition and contrast summary](results/stage5-sub-s1/method_sensitivity_summary.json) |

The [public snapshot](results/stage5-sub-s1/) contains actual saved outputs, the fitted ICA model and small technical records; it excludes large signal arrays. [Provenance](results/stage5-sub-s1/provenance.json) connects every file to its original local output, hash, generation code and methodological evidence. ICA dossiers and assessments retain their historical pre-approval status; subsequent trial cleaning removed IC04/05/07/15 and retained IC00/01. Their diagnostic band-power plots are distinct from the Morlet/dB FMtheta estimates above.

The Stage 7 checkpoint covers digital feedback linkage for 23 recordings (12,880 events), a fitted-model predictive check for sub-s1, and technical EEG validation through FMtheta for sub-s2. See the [linkage inventory](docs/methods_mapping.md#cohort-inventory-and-analysis-readiness), [predictive check](results/stage7b-sub-s1-predictive-check/report.json), [sub-s2 ICA atlas](results/stage7c-sub-s2-ica/components/component_atlas.pdf), [epoch QC figure](results/stage7c-sub-s2-clean-epoch-theta/epoch_qc.png) and [validation and provenance](results/stage7c-sub-s2-clean-epoch-theta/validation.json). The [approved cohort policy](docs/methods_mapping.md#approved-cohort-eeg-processing-and-trial-use-policy) governs the upcoming batch. Final trial adjudication and cohort scientific analyses are pending.

Reproduction is constrained by unresolved variable/channel definitions, paper-code modeling discrepancies, incomplete original EEG intermediates, and unavailable supporting material. See the [methodological issue register](docs/methods_mapping.md#open-issues-and-decision-register) for evidence and implications.

As analyses become available, this section will compare original and reproduced results, methodological differences, uncertainty, and limitations. Additional individual-difference findings will be reported separately as exploratory research.
