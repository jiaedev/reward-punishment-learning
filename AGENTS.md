# Working Principles

## Research Integrity

- Treat original data as read-only input stored separately from derived data.
- Separate replication of the original study from additional exploratory analyses.
- Verify variable definitions, preprocessing settings, and participant inclusion/exclusion criteria before adopting them.
- Before decisions that can affect research results (variable meaning, participant/trial exclusions, EEG preprocessing, model equations or statistics), present the evidence, options and implications. Leave unsupported choices open for researcher judgment.
- Record the evidence and uncertainty behind analysis decisions. Report replication differences honestly; never adjust results to match the paper.
- Do not interpret statistical associations as causal relationships or exploratory findings as confirmatory evidence.
- Interpret feedback valence within each task's experimental meaning; do not assume reward gain and punishment avoidance have interchangeable outcome values.

## Scope

- Perform only the requested stage and scope. Report unrelated issues or improvements without expanding the work automatically.
- Decide routine implementation details, such as function structure, type checks and exception handling, autonomously when they do not change research assumptions or scope. Report unexpected material problems; do not add unapproved features or expand the research scope.
- Do not change code for taste or speculative improvements. Leaving an adequate implementation unchanged is a valid outcome.
- Inspect existing files and repository state before changing anything; do not overwrite or delete pre-existing work without explicit authorization.

## Environment

- Manage Python dependencies with uv and maintain a reproducible environment using pyproject.toml and uv.lock.
- Keep Python 3.11 and the declared Python requirement consistent unless a verified compatibility issue justifies a documented change.
- Create only currently needed files and code. Introduce abstractions and modules when actual requirements justify them.
- Keep large data, local configuration, caches, and intermediate outputs out of Git. Preserve small final tables, figures, and documentation as appropriate.

## Documentation

- Write project code, comments, docstrings and public documents in English. Explain and report work to the user in Korean.
- Use code comments to explain research methods and important implementation intent rather than general syntax.
- Reflect actual implementation and verification status. Update existing documents to minimize duplication.
- Keep learning explanations in chat. Create personal learning documents only on explicit request, in Korean with English academic terms and actual code identifiers alongside explanations. Store them outside the research repository; if no destination is specified, do not create them at an arbitrary location.
- Maintain specific research methods and analysis settings in research documents when that work begins.
- Keep document roles distinct: [README](README.md) for research introduction, questions, methods overview, execution and results; [ROADMAP](ROADMAP.md) for goals, milestones, completion criteria and status; [Methods Mapping](docs/methods_mapping.md) for source evidence, implementation/verification and decisions; [validation records](docs/validation/) for individual technical checks; this file for agent working principles. Link to detailed evidence instead of repeating it.

## Version Control

- Commit meaningful work units after completing and verifying them, but only when the user explicitly requests a commit. Never push without explicit authorization.
- Before committing, inspect `git status --short` and confirm that local configuration, environments, raw data, and large intermediate artifacts are excluded.
- Separate changes with different purposes into separate commits where practical.
- Use concise English commit messages that describe the purpose of the change.

## Verification

- Perform checks appropriate to each change. Distinguish code creation from successful execution.
- Never report unexecuted checks as passing.
- At task completion, distinguish requested changes, incidental changes required to implement them, unexpected problems or decisions needing user judgment, and checks actually performed with their results. Keep the report concise; do not invent incidental work or additional improvements.
