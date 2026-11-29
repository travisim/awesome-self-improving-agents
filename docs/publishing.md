# Publishing MemoryAudit to PyPI

The workflow at `.github/workflows/publish.yml` publishes on a GitHub release
using **PyPI trusted publishing** — no API token is stored in the repository.

## One-time setup (repository owner)

1. Create the project on PyPI if it does not exist: <https://pypi.org/manage/account/publishing/>
2. Add a **pending trusted publisher** with:
   - PyPI project name: `memoryaudit`
   - Owner: `travisim`
   - Repository name: `awesome-self-improving-agents`
   - Workflow filename: `publish.yml`
   - Environment name: `pypi`
3. In the GitHub repository, create an environment named `pypi`
   (Settings → Environments). Optionally require approval.
4. Create a GitHub release with a tag like `memoryaudit-v0.1.0`.

The workflow then builds the sdist and wheel and publishes them. The `build`
job runs the dataset drift check and the unit tests first, so a broken package
cannot be published.

## Manual publish (if you prefer)

```bash
python3 -m pip install --upgrade build twine
python3 -m build
python3 -m twine upload dist/*
```

## Versioning

`version` lives in two places and must match:

- `pyproject.toml` → `[project] version`
- `memoryaudit/__init__.py` → `__version__`

Bump both in the same commit, tag the release, and the workflow does the rest.

## After publishing

```bash
pip install memoryaudit
memoryaudit selftest
```

Then the README install instructions can switch from `pip install -e .` to
`pip install memoryaudit`.
