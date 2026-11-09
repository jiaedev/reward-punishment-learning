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

## Results & Limitations

**No scientific analysis results have been produced.** Environment and single-recording loading evidence is preserved in [initial technical checks](docs/validation/initial_checks.md). A bounded sub-s1 linkage investigation has also produced provisional behavioral/event tables and timing diagnostics. The [linkage evidence and analysis-readiness review](docs/methods_mapping.md#linkage-evidence-and-analysis-readiness) distinguishes supported source correspondence from unresolved action meanings, timing conventions and downstream analysis requirements.

Reproduction is constrained by unresolved variable/channel definitions, paper-code modeling discrepancies, incomplete original EEG intermediates, and unavailable supporting material. See the [methodological issue register](docs/methods_mapping.md#open-issues-and-decision-register) for evidence and implications.

As analyses become available, this section will compare original and reproduced results, methodological differences, uncertainty, and limitations. Additional individual-difference findings will be reported separately as exploratory research.
