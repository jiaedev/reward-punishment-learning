# Reward-Punishment Learning

## Project Overview

An independent cognitive neuroscience research project investigating individual differences in reward gain and punishment avoidance learning using publicly available behavioral and EEG data.

The project has two distinct research components:

- **Replication:** understand and reproduce the original study's core behavioral, EEG, and statistical analyses where the public data and available methods permit. Document differences in methods, implementation, results, and reproducibility limits.
- **Exploration:** examine how individual parameters from established reinforcement learning models relate to behavioral performance and feedback-related frontal midline theta (FMtheta). Specific hypotheses, measures, and statistical methods will be selected after reviewing the paper and data.

The emphasis is on valid research questions, justified methods, reproducibility, and careful interpretation. Developing a new learning model is outside the current plan. Exploratory associations will not be presented as confirmatory findings or causal effects. Feedback valence will be interpreted according to its task-specific experimental meaning.

## References and Dataset

Stolz, C., Pickering, A. D., & Mueller, E. M. (2023). Dissociable feedback valence effects on frontal midline theta during reward gain versus threat avoidance learning. *Psychophysiology, 60*(5), e14235. [Article DOI](https://doi.org/10.1111/psyp.14235).

- Source: OpenNeuro, dataset **ds004295**, version **1.0.0**.
- [Dataset version](https://openneuro.org/datasets/ds004295/versions/1.0.0).
- [Dataset DOI](https://doi.org/10.18112/openneuro.ds004295.v1.0.0).

Keep the original dataset outside this repository as independent, read-only input. The local dataset_description.json reports the name "Reward gain and punishment avoidance reversal learning", the dataset DOI above, CC0 licensing, and BIDS version 1.1.1. These are metadata declarations; no dataset-wide integrity or BIDS validation has been performed.

The paper-to-dataset correspondence, participant inclusion/exclusion criteria, event and variable definitions, and availability of original analysis code remain unverified. The paper's final analysis sample may differ from the public dataset; reconcile this before expanding analyses. No participant count has been calculated during setup.

## Environment Setup

Use **Python 3.11** (`>=3.11,<3.12`) and **uv**. Install uv using the [official Windows installation instructions](https://docs.astral.sh/uv/getting-started/installation/), then reopen Git Bash if needed. Git is also required for version control.

Run these commands in **Git Bash on Windows**, from the project directory:

```bash
cd /c/repository/reward-punishment-learning
uv --version
uv sync --locked
uv lock --check
uv run --locked python --version
uv run --locked python -c 'import sys; import mne, numpy, pandas, scipy, matplotlib; print(sys.executable); print("Required imports: OK")'
```

uv creates the project-specific `.venv`. Use `.venv/Scripts/python.exe` as the Python interpreter in VS Code. Shell activation is optional when using `uv run`.

The direct dependencies are mne, numpy, pandas, scipy, and matplotlib. Exact resolved versions are maintained in `uv.lock`; do not introduce a second dependency-management file. Use uv project commands such as `uv add` for future dependency changes. The [uv locking and syncing documentation](https://docs.astral.sh/uv/concepts/projects/sync/) explains locked environment reproduction.

## Data Configuration

`config.example.json` documents the required `data_root` string. For a fresh checkout, create your local configuration in Git Bash:

```bash
cp config.example.json config.local.json
```

If `config.local.json` already exists, edit it directly rather than replacing it. Set the dataset path using forward slashes, which are safe in Windows JSON:

```json
{
  "data_root": "C:/repository/ds004295"
}
```

Relative paths are resolved against the project root, independent of the current working directory. `config.local.json` is excluded from Git.

Check the configured directory:

```bash
uv run --locked python scripts/check_data_path.py
```

The script reads only the local configuration, checks that `data_root` is a non-empty string and points to an existing directory, and prints a clear status. It exits with a nonzero code on failure. It does not open dataset files or validate EEG structure.

## Minimal EEG Loading Check

Stage 2 is complete for **sub-s1**. This participant was selected only for a technical loading check, not according to an analysis inclusion criterion. This does not establish that this participant belongs to the paper's final sample.

From the project root in Windows Git Bash:

```bash
uv run --locked python scripts/check_eeg_loading.py --eeg-file sub-s1/eeg/sub-s1_task-task_eeg.set
```

The script reads `config.local.json` and resolves `--eeg-file` relative to `data_root`. It requires one existing `.set` file inside that directory and never searches across participants. The dataset location is not hardcoded in the script.

It uses [MNE's EEGLAB reader](https://mne.tools/stable/generated/mne.io.read_raw_eeglab.html) with `preload=False`. The recording uses a `.set` metadata file and a companion `.fdt` signal file in the same directory. The script opens the recording without preloading the complete signal, prints its dimensions and annotation count, and reads at most one second from each of the beginning, middle, and end. It checks each block's shape and finite values, prints results to the console, and returns a nonzero exit status on failure. It does not save signal data, figures, or derived files.

Verified on 2026-11-05 in Windows Git Bash:

| Check | Observed result |
| --- | --- |
| Selected recording | `sub-s1/eeg/sub-s1_task-task_eeg.set` |
| Full signal preloaded | No |
| Channels | 66 |
| Sampling frequency | 1,024 Hz |
| Samples per channel | 4,702,208 |
| Duration (`n_times / sfreq`) | 4,592 seconds |
| Imported annotations | 1,704; meanings not validated |
| Beginning block, samples `[0, 1024)` | Shape `(66, 1024)`; all values finite |
| Middle block, samples `[2350592, 2351616)` | Shape `(66, 1024)`; all values finite |
| End block, samples `[4701184, 4702208)` | Shape `(66, 1024)`; all values finite |

The imported sampling frequency, total channel count, and duration agree with the corresponding declarations in this recording's EEG JSON. Agreement on total channel count does not validate channel classification: the JSON declares 66 EEG channels and zero EOG channels, while the channel table includes `EOG1` and `EOG2` and declares channel types and units as `n/a`. Reader defaults for channel types and imported positions are left unchanged and are not adopted as scientific preprocessing decisions.

This is a limited read check, not a full signal integrity scan or EEG quality assessment. Finite samples do not establish plausible amplitudes, correct physical units, valid channel positions, reference choice, or artifact-free EEG. No filtering, re-referencing, resampling, ICA, epoching, event interpretation, behavioral linkage, or model fitting is performed. Imported annotations are not treated as validated trials or feedback labels. No additional dependency was required.

## Project Status

Initial setup is complete. Verified on 2026-11-05 in Windows Git Bash:

- The project uses its own Python 3.11 virtual environment, with consistent Python version constraints.
- `uv lock --check` and `uv sync --locked` both pass.
- All five required packages import successfully.
- The local configuration points to an accessible dataset directory.
- Git ignore rules exclude the virtual environment, local configuration, caches, and designated large-data/intermediate paths while keeping the required project files eligible for tracking.

Commits and remote operations require explicit user authorization. The EEG loading check does not change existing commits or remote configuration.

Implemented: a non-package uv project, Python version constraints, local/example data configuration, a minimal data-path check, a single-recording EEG loading check, repository working principles, and Git exclusions for local environments and large intermediate artifacts.

Validation scope: environment synchronization and lock consistency, Python/interpreter identification, required package imports, configured directory existence, Git ignore rules, and opening one EEG recording with bounded sample reads. Dataset inspection is limited to root metadata and the selected participant recording and its EEG/channel metadata. These checks do not establish scientific reproducibility or full dataset integrity.

Not implemented: preprocessing, behavioral/event linkage, model fitting, statistical analysis, or scientific results. No full dataset hashing or integrity scan is part of this stage.

Current files (the local configuration, environment, and Git metadata are not committed):

```text
reward-punishment-learning/
|-- .gitignore
|-- .python-version
|-- AGENTS.md
|-- README.md
|-- config.example.json
|-- config.local.json       (local, ignored)
|-- pyproject.toml
|-- uv.lock
|-- scripts/
|   |-- check_data_path.py
|   `-- check_eeg_loading.py
`-- .venv/                  (local, ignored)
```

The next stage is mapping the paper's Methods to implementation. Later stages cover verifying behavioral variables and EEG events; preprocessing and quality inspection for one participant; core replication across participants; and exploratory individual-difference analysis. They depend on the preceding verification results. Analysis execution instructions, reproduction results, and limitations will be added when implemented.

Inspect repository changes before making any commit:

```bash
git status --short
```

No commit, remote connection, or push is performed automatically.
