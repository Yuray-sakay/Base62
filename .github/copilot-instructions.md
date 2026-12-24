# Repository overview

Base62 is a small, dependency-free Python library and command-line program for educational software development. It consists of `base62.py`, the implementation and CLI, and `test_base62.py`, the standard-library `unittest` suite. Python 3.11+ is required; `.python-version` specifies Python 3.14.11.

# Development environment

- Use [uv](https://docs.astral.sh/uv/) for Python environment and dependency management.
- Follow `.python-version` and maintain Python 3.11+ compatibility.
- Use the existing `.venv` environment.
- Prefer `uv run python` for execution and testing.
- There are currently no third-party dependencies or packaging metadata.

# Build, test, and lint

- Full suite: `uv run python -m unittest -v`
- One test method: `uv run python -m unittest -v test_base62.Base62Tests.test_vectors`
- CLI integer encode: `uv run python base62.py encode 255`
- CLI integer decode: `uv run python base62.py decode 47`
- UTF-8 text: `uv run python base62.py encode --text "Hello"` or `uv run python base62.py decode --text 5TP3P3v`
- No configured build, lint, or formatting command exists.

# Architecture

- `base62.py` contains the public API and argparse CLI.
- `encode(number)` / `decode(value)` convert between nonnegative integers and case-sensitive Base62 strings.
- `encode_bytes(data)` / `decode_bytes(value)` encode arbitrary bytes while separately preserving leading `0x00` bytes, which integer encoding alone cannot represent.
- `main()` dispatches integer operations by default and enables UTF-8 text round-tripping with `--text`.
- `test_base62.py` covers known vectors, byte round trips, and invalid input.

# Key conventions

- Preserve `ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"` and use `VALUES` for decoding and character validation.
- Integer zero encodes as `"0"`; `decode("")` raises `ValueError`; `encode_bytes(b"")` returns `""`; `decode_bytes("")` returns `b""`. The alphabet is exact and case-sensitive.
- Verify exception behavior against each public function:
  - `encode()` raises `TypeError` for non-integers and `ValueError` for negative integers.
  - `decode()` raises `TypeError` for non-strings, `ValueError` for empty input or invalid Base62 characters.
  - `encode_bytes()` and `decode_bytes()` currently provide no separate public-type or empty-input validation beyond their underlying operations.
  - The CLI catches `ValueError` and reports argparse-style errors.
- Preserve leading null bytes and round-trip behavior for empty bytes and arbitrary binary payloads.
- Keep README examples synchronized with public API and CLI changes.

# Git and GitHub workflow

- The developer performs Git operations manually through the VS Code UI for educational purposes.
- Read-only Git inspection is permitted.
- Do not create, switch, merge, or delete branches; stage or commit changes; push, pull, or create pull requests without explicit authorization.
- Prefer descriptive branch names and Conventional Commit-style commit messages when work is authorized.

# Quality assurance

- Run relevant tests after implementation changes.
- Run the full test suite with `uv run python -m unittest -v` before reporting implementation completion.
- Execute documented examples and README snippets against the implementation.
- Clearly distinguish verified results from assumptions or untested behavior.
- Never claim validation succeeded unless it was actually executed.
- Any public API or CLI behavior change should include a focused unittest case in `test_base62.py`.

# Project objectives

- Treat this as an educational software development project.
- The long-term goal is to evolve Base62 into a full-stack application covering Python, AI-assisted development, Git, GitHub, APIs, Docker, testing, and web development.
- Explain significant implementation decisions and trade-offs.
- Prefer incremental, readable, maintainable solutions.
- Implement only explicitly requested functionality and avoid introducing future architectural components prematurely.
