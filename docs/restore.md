# Restore and reproduce the project

This guide separates restoring saved research state from starting a new analysis.
Stage 5 and Stage 6 remain limited completion. Historical manifests and results
are evidence of their recorded runs; retain them unchanged.

## Public checkout and environment

Clone the repository and select the commit recorded in the backup. A clone
contains only published commits. If the backup records uncommitted work, compare
and restore its project snapshot before running that version.

```bash
git clone https://github.com/jiaedev/reward-punishment-learning.git
cd reward-punishment-learning
uv sync --locked
if [ ! -e config.local.json ]; then
  cp config.example.json config.local.json
fi
```

Install Git and uv first. Python 3.11 and dependencies are specified by
`.python-version`, `pyproject.toml` and `uv.lock`; recreate `.venv` on each PC.
Select `.venv/Scripts/python.exe` in VS Code. Commands use Windows Git Bash.

Obtain [OpenNeuro ds004295 version 1.0.0](https://openneuro.org/datasets/ds004295/versions/1.0.0)
(DOI: 10.18112/openneuro.ds004295.v1.0.0) through that snapshot's download interface.
Keep the dataset external, including metadata and modeling inputs, and preserve
both SET and companion FDT payloads. The dataset declares CC0. Raw data are not
included in the default backup.

Set the new location in the ignored `config.local.json`, for example:

```json
{"data_root": "D:/research-data/ds004295"}
```

Relative data roots are resolved from the project root. Do not copy a virtual
environment or replace an existing local configuration automatically.

```bash
uv lock --check
uv run --locked python --version
uv run --locked python -c "import mne, numpy, pandas, scipy, matplotlib; print('imports OK')"
uv run --locked python scripts/check_data_path.py
```

A successful directory check does not establish restored file identity. Import
or OS policy failures must be resolved as environment issues, not data changes.

## External backup groups

The external top-level directory is `reward-punishment-learning-backup`.
Each dated snapshot contains `backup_manifest.json` and these groups:

| Group | Contents | Restore destination |
| --- | --- | --- |
| `01-eeg-derivatives` | Existing participant EEG derivatives under `data/derivatives/sub-*`, including ICA, epochs, FMtheta and linkage/QC | Original project-relative paths under the new project |
| `02-modeling-results` | All Stage 6 results, including full/pilot details and initial partial-run evidence | Original `results/stage6-*/` paths |
| `03-project-snapshot` | Tracked files and nonignored uncommitted code/docs not already in groups 01/02 | Original project-relative paths; compare with clone before restoring |

The manifest records the backup-time commit/dirty state, source and destination
paths, per-file sizes/SHA-256, dataset provenance, references to saved settings,
and hashes of selected original inputs. Commit IDs and hashes do not prove
scientific validity or historical execution. Settings and seeds remain in the
referenced research manifests rather than being duplicated here.

The current command creates a full snapshot at a new destination. Stage 7
approves incremental backups for future implementation. Keep existing snapshots
and their manifests available for restoration.

To create a full snapshot, use a **new nonexistent destination**:

```bash
uv run --locked python scripts/backup_project.py create \
  --destination C:/repository/reward-punishment-learning-backup/snapshot-NEW
```

The tool checks space before copying, creates exclusive copies, verifies copied
content and checks that source size/mtime did not change. It never backs up raw
OpenNeuro files, `.venv`, Git internals or `config.local.json`. The original
dataset files referenced in the manifest are hashed read-only, not copied.
A failed/incomplete copy is not a completed snapshot; preserve it for inspection
and choose a new destination rather than overwriting it.

Verify an existing backup with an unused report path:

```bash
uv run --locked python scripts/backup_project.py verify \
  --manifest C:/backup/snapshot/backup_manifest.json \
  --report C:/backup/snapshot/verification-NEW.json
```

## Restore saved state

Work in a fresh clone at the recorded code version. Copy each group's contents
to the new project root, preserving relative paths. The three groups assign each
project path once. Existing files require comparison: keep identical files,
stop on differing content, and do not merge incompatible runs or overwrite
existing outputs. This guide does not provide a force-copy/automatic restore
command.

After dataset acquisition, project-file restoration and local configuration:

```bash
uv run --locked python scripts/backup_project.py verify \
  --manifest C:/backup/snapshot/backup_manifest.json \
  --project-root D:/projects/reward-punishment-learning \
  --data-root D:/research-data/ds004295 \
  --report C:/backup/snapshot/restored-verification-NEW.json
```

This checks content hashes at the **new paths**, including original inputs
listed in the manifest, without requiring historical timestamps. Online-only
cloud placeholders must be downloaded before verification or analysis.

Historical Stage 5 records include absolute paths and nanosecond mtimes. Preserve
these records. The optional `--restore-manifest` switches historical-input
protection to the backup's content hashes, mapped onto the current project and
`data_root`; native stat checks remain the default. For example, a restored
two-branch verification can use:

```bash
uv run --locked python scripts/prepare_eeg_branches.py --verify \
  --restore-manifest C:/backup/snapshot/backup_manifest.json
```

That command examines signal arrays and is separate from backup verification;
it was not rerun as part of repository cleanup. The same opt-in input check is
available in the ICA fitting, cleaning, epoch and FMtheta execution scripts.
It does not bypass scientific gates, code-version checks, overwrite guards, or
current-run mutation checks. A new FMtheta pilot/full pair must use consistent
code; a historical pilot is not automatically approved for changed code.
Restoration tests do not authorize ICA fitting, new preprocessing or trial
decisions.

## Published results and new recovery runs

[Stage 5 public results](../results/stage5-sub-s1/) contain selected actual
measurements and evidence. [Stage 6 aggregate](../results/stage6-recovery-full/aggregate.json),
[audit](../results/stage6-recovery-full/audit.json),
[parameter figure](../results/stage6-recovery-full/parameter_recovery.png),
[model figure](../results/stage6-recovery-full/model_recovery.png) and
[sequence metrics](../results/stage6-recovery-full/sequence_metrics.tsv) are public.
The TSV has 6400 rows derived from saved summaries only; it supports independent
reaggregation of parameter errors, statuses and confusion matrices without all
optimizer traces. It does not replace signal/history-level numerical auditing.

Individual full/pilot sequence directories and initial interrupted trial outputs
remain local and are excluded from Git. Restore them from group 02 to inspect
the historical run. New reproduction outputs must use a separate directory:

```bash
for batch in {0..7}; do
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/Scripts/python.exe -B \
    scripts/recovery_full.py --batch "$batch" --workers 12 \
    --output-dir data/derivatives/recovery-run-001 || break
done
.venv/Scripts/python.exe -B scripts/recovery_full.py --summarize \
  --output-dir data/derivatives/recovery-run-001
.venv/Scripts/python.exe -B scripts/audit_recovery_full.py \
  --input-dir data/derivatives/recovery-run-001
```

These are full-analysis commands for a separately authorized reproduction,
not cleanup checks. With no `--pilot-dir`, all 1600 histories are generated from
their recorded point/repeat seed policy; private pilot files are unnecessary.
An optional `--pilot-dir` allows verified reuse of a complete restored pilot.
Use the same option for all batches and summarization of that run. Worker
processes receive the selected paths explicitly.

The standalone pilot accepts `--output-dir` as well. Published historical
full/pilot output roots are protected. A run manifest uses LF-normalized Python
source hashes and raw hashes for other inputs, and remains strict about changes
during resume; it is not compared with the old execution manifest as a claim of
cross-PC bitwise equality. Reproduction results receive new provenance.
Aggregate/audit publication refuses existing reports.

Only small fixture tests were run during portability work; no full recovery,
ICA or EEG pipeline was rerun. The fixture fitter is mocked:

```bash
uv run --locked python scripts/validate_portability.py \
  --report data/derivatives/portability-check-NEW.json
```

Keep cloud/SSD snapshots independent of the working copy. DVC or another data
management system is not required for this layout.
