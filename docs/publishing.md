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
4. Create a GitHub release with a tag like `v0.2.0`.

The workflow then builds the sdist and wheel, runs `twine check`, installs the
wheel in a clean virtualenv and runs `memoryaudit selftest`, and finally
publishes. A broken package cannot be published.

### Gate release publishing until PyPI is ready

The workflow job is skipped unless either:

- it is started manually with **Actions → Publish to PyPI → Run workflow**, or
- the repository variable `PYPI_READY` is `true`.

Until the trusted publisher exists, publish the GitHub release normally. The
release event will show a **skipped** publish job, not a failure, and the release
wheel/sdist remain downloadable from GitHub. When PyPI is configured, set the
repository variable:

```bash
gh variable set PYPI_READY --body true
```

Then the next release publishes automatically.

## Manual publish (if you prefer)

```bash
python3 -m pip install --upgrade build twine
python3 -m build
python3 -m twine check dist/*
python3 -m twine upload dist/*
```

## Versioning

`version` lives in two places and must match:

- `pyproject.toml` → `[project] version`
- `memoryaudit/__init__.py` → `__version__`

The current tree is `0.2.3`, available as a GitHub release with sdist/wheel.
`v0.1.0` is tagged. PyPI is still pending the trusted publisher + `PYPI_READY`
variable.

Bump both in the same commit, tag the release, and the workflow does the rest
once `PYPI_READY=true`.

## After publishing

```bash
pip install memoryaudit
memoryaudit selftest
```

Then the README install instructions can switch from `pip install -e .` to
`pip install memoryaudit`.
