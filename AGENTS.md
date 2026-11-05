# Working Principles

## Research Integrity

- Treat original data as read-only input stored separately from derived data.
- Separate replication of the original study from additional exploratory analyses.
- Verify variable definitions, preprocessing settings, and participant inclusion/exclusion criteria before adopting them.
- Record the evidence and uncertainty behind analysis decisions. Report replication differences honestly; never adjust results to match the paper.
- Do not interpret statistical associations as causal relationships or exploratory findings as confirmatory evidence.
- Interpret feedback valence within each task's experimental meaning; do not assume reward gain and punishment avoidance have interchangeable outcome values.

## Scope

- Perform only the requested stage and scope. Report unrelated issues or improvements without expanding the work automatically.
- Inspect existing files and repository state before changing anything; do not overwrite or delete pre-existing work without explicit authorization.

## Environment

- Manage Python dependencies with uv and maintain a reproducible environment using pyproject.toml and uv.lock.
- Keep Python 3.11 and the declared Python requirement consistent unless a verified compatibility issue justifies a documented change.
- Create only currently needed files and code. Introduce abstractions and modules when actual requirements justify them.
- Keep large data, local configuration, caches, and intermediate outputs out of Git. Preserve small final tables, figures, and documentation as appropriate.

## Documentation

- Write repository documents, code comments, and docstrings in English. Explain work to the user in Korean.
- Reflect actual implementation and verification status. Update existing documents to minimize duplication.
- Keep learning explanations in chat, separate from public research documentation; create separate learning documents only when requested.
- Maintain specific research methods and analysis settings in research documents when that work begins.

## Version Control

- Commit meaningful work units after completing and verifying them, but only when the user explicitly requests a commit. Never push without explicit authorization.
- Before committing, inspect `git status --short` and confirm that local configuration, environments, raw data, and large intermediate artifacts are excluded.
- Separate changes with different purposes into separate commits where practical.
- Use concise English commit messages that describe the purpose of the change.

## Verification

- Perform checks appropriate to each change. Distinguish code creation from successful execution.
- Never report unexecuted checks as passing.
- At task completion, briefly report completed work, verification results, unresolved issues, and the next proposed step.
