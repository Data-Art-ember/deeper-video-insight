# Contributing

Thanks for helping. DVI favours small, reviewable changes.

## Before you write code

- Search existing issues and open one for behaviour changes.
- Keep one file for one job. If a file grows past 500 lines or takes three unrelated jobs, split it first.
- Do not add model weights, client videos, cookies or access tokens to the repository.
- Do not call a hosted service by default. Adapters are opt-in.

## Setup

Requirements: Python 3.11, `uv`, FFmpeg with `ffprobe`, Git. macOS Apple Silicon is the tested platform.

```sh
sh portable/setup.sh
.venv/bin/python download_models.py
.venv/bin/python -B -m unittest discover -s tests
```

## Tests

Run the full suite before a pull request:

```sh
.venv/bin/python -B -m unittest discover -s tests
```

Add a regression test for each bug fix. Tests must not download models or call the network.

## Pull requests

- Describe the problem, the change and the evidence.
- Keep commits focused. Avoid mixing a refactor with a behaviour change.
- Update `README.md` or `docs/` when a user-visible step changes.
- Verify one real video when you change sampling, ASR, evidence or output contracts.

## Language

Code identifiers and commit subjects use English. Vietnamese user documentation is welcome in `docs/`.
