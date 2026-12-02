# Copilot instructions

## Project

- Relac is a Python application. Application code is in `src/relac/`, the default
  theme is in `src/relac_theme_default/`, and tests are in `tests/`.
- YAML project data and its supported formats are documented in `README.md`.
  Preserve existing data compatibility when changing parsing or models.

## Development

- The project requires Python 3.15 or newer and uses `uv`; keep `uv.lock`
  consistent when changing dependencies.
- Run Python tools from the repository's `.venv` environment (activate it or
  invoke tools through `.venv/bin/`). Do not assume Node.js is installed in the
  development container.
- `ruff` is installed globally at `/home/developer/.local/bin/ruff`; invoke it
  from that path rather than from the virtual environment.
- Follow the Ruff configuration in `pyproject.toml`: 80-character lines,
  single quotes for inline code, double quotes for docstrings, and Google-style
  docstrings.
- Write reusable code where it improves clarity, avoid unnecessary duplication,
  and prefer existing helpers or abstractions when they fit.
- Use Google Style docstrings for Python code.
- Keep type annotations consistent with the project and resolve type-check
  issues with `ty`.
- Make focused changes and implement autonomously when the request is clear.
- Add or update tests under `tests/` when adding or changing Python behavior.
- Preserve backward compatibility for existing YAML data; ask before making
  breaking changes.

## Validation

- From the repository root with `.venv` active, run `pytest` and `ty check .`;
  invoke `/home/developer/.local/bin/ruff check .` and
  `/home/developer/.local/bin/ruff format --check --diff` as relevant.
- Report the checks that were run.

## Communication

- Keep updates concise, state assumptions, and report validation results.
