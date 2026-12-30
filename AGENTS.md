# Instructions for coding agents

## Checks

Install with `python -m pip install -e ".[dev]"`, then run what CI runs:

```shell
ruff check .
ruff format --check .
mypy src
pytest --cov-fail-under=90
bandit -r src -q
pip-audit
python -m build
```

## Architecture rule

The domain and application layers never import a vendor SDK. They are layers,
not folders: the table in [docs/architecture.md](docs/architecture.md) lists
which modules belong to each. Vendor SDK code goes in `llm_client.py`.

## Limits

- Never push a `v*.*.*` tag. It starts the PyPI publish in
  `.github/workflows/release.yml`, and a published version can't be replaced.
- Merging is Paul's call: never merge a pull request or turn on auto-merge.
- Never push to the default branch.
- Merge commits only, no force-push or rebase.
- Never read `.env` files.
