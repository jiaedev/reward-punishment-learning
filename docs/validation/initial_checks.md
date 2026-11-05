# Initial Technical Validation

**Date:** 2026-11-05\
**Environment:** Windows, Git Bash, Python 3.11\
**Relevant commits:** `13d364b`, `c0138ad`

## Environment and Data Access

The following checks passed during initial setup:

- `uv sync --locked` and `uv lock --check`
- Imports of MNE, NumPy, Pandas, SciPy, and Matplotlib
- Access to the external dataset directory specified in `config.local.json`

These checks confirm environment setup and directory accessibility, not dataset integrity.

## Single-Participant EEG Loading

**Input:** `sub-s1/eeg/sub-s1_task-task_eeg.set` with its companion `.fdt` file.

**Method:** [MNE EEGLAB reader](https://mne.tools/stable/generated/mne.io.read_raw_eeglab.html) with `preload=False`, reading one-second segments from the beginning, middle, and end of the recording.

| Check                | Observed result                |
| -------------------- | ------------------------------ |
| Channels             | 66                             |
| Sampling frequency   | 1,024 Hz                       |
| Samples per channel  | 4,702,208                      |
| Duration             | 4,592 seconds                  |
| Imported annotations | 1,704                          |
| Beginning segment    | `(66, 1024)`; all values finite |
| Middle segment       | `(66, 1024)`; all values finite |
| End segment          | `(66, 1024)`; all values finite |

The sampling frequency, channel count, and duration agree with the recording's EEG JSON metadata.

## Limitations and Open Issues

- The EEG JSON reports 66 EEG channels and no EOG channels, while the channel table includes `EOG1` and `EOG2`. Channel classification and units remain unverified.
- Successful loading does not establish signal quality, correct referencing, or valid event annotations.
- No EEG preprocessing or scientific analysis was performed.

See [Methods Mapping](../methods_mapping.md) (E1/O9) for methodological implications and unresolved issues.
