# Contributing to MLB Fan Connect

Thank you for contributing to **MLB Fan Connect**!

## Workflow

1. Create a short-lived branch from `main` using Conventional prefixes (`feat/`, `fix/`, `chore/`, `docs/`).
2. Keep changes focused and minimal; avoid committing IDE files, build outputs, or secrets.
3. Follow [Conventional Commits](https://www.conventionalcommits.org/) for commit messages and PR titles.
4. Add or update unit tests and documentation alongside code changes.
5. Run local verification before opening a pull request:
   - `python -m unittest discover -s services/recommendation-api/tests -v`
   - `ruff check services/recommendation-api/src services/recommendation-api/tests` (if installed)
   - `kubectl apply --dry-run=client -k infra/k8s` (if infra changed)

## Code Style

- Follow `.editorconfig` (UTF-8, LF line endings, final newline).
- Python: PEP 8, type annotations, Google-style docstrings on public interfaces.
- Kotlin: official Kotlin code style (`kotlin.code.style=official`).
