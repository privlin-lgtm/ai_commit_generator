# AI Commit Generator

[![CI](https://github.com/privlin-lgtm/ai_commit_generator/actions/workflows/ci.yml/badge.svg)](https://github.com/privlin-lgtm/ai_commit_generator/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprivlin-lgtm%2Fai_commit_generator%2Fbadges%2Fcoverage.json)](https://github.com/privlin-lgtm/ai_commit_generator/actions/workflows/ci.yml?query=branch%3Amain)
![Python 3.10–3.13](https://img.shields.io/badge/python-3.10--3.13-blue)
![MIT License](https://img.shields.io/badge/license-MIT-green)

Generate useful commit messages from staged Git changes without coupling your
workflow to one model vendor. `commitgen` combines bounded Git analysis,
deterministic Conventional Commit classification, style-aware prompting, strict
output validation, and an optional `prepare-commit-msg` hook.

![Terminal recording of commitgen generating a Conventional Commit message for a staged change](https://raw.githubusercontent.com/privlin-lgtm/ai_commit_generator/main/docs/assets/commitgen-cli.svg)

*Real recording, nothing stubbed: a small demo repository, with `commitgen`
calling `qwen2.5-coder:7b` through a local Ollama server. Wording varies between
runs and models.*

## Features

- **Git-aware:** staged/unstaged collection, exact numstat analysis, binary and
  rename handling, merge-conflict detection, and bounded I/O.
- **Three output contracts:** concise imperative, Conventional Commit, or
  detailed explanatory prose.
- **Private local classification:** `ConventionalCommitAnalyzer` deterministically
  infers `feat`, `fix`, `docs`, and other types without an LLM.
- **Four providers:** OpenAI, Azure OpenAI, Anthropic, and local/remote Ollama.
- **Layered configuration:** typed CLI > `.commitgen.yaml` > environment >
  defaults resolution with secret redaction.
- **Git hook:** managed, portable `prepare-commit-msg` integration with safe
  backups, atomic writes, fail-open provider handling, and structural fail-close.
- **Production boundaries:** dependency injection, provider-neutral ports,
  normalized typed failures, explicit timeouts, and opt-in bounded retries.
- **Quality:** offline provider tests, temporary-repository integration tests,
  strict mypy, Ruff, Bandit, pip-audit, and Python 3.10–3.13 CI.

## Architecture

```mermaid
flowchart LR
    CLI[Typer CLI] --> APP[Application services]
    HOOK[prepare-commit-msg adapter] --> APP
    APP --> PORTS[Domain policies and ports]
    GIT[Git adapters] --> PORTS
    CFG[Pydantic Settings and YAML adapter] --> CLI
    FACTORY[Provider factory and retry decorator] --> PORTS
    SDK[OpenAI, Azure, Anthropic adapters] --> FACTORY
    OLLAMA[Ollama HTTP adapter] --> FACTORY
```

Dependencies point inward: domain/application code never imports vendor SDKs,
Typer, or HTTP transports. See the full [technical architecture](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/docs/architecture.md).

## Installation

Requires Git and Python 3.10–3.13. The package is named `commitgen-cli` on
PyPI and installs the `commitgen` command. Until the first release is
published, install from a checkout:

```shell
python -m pip install .
python -m pip install ".[anthropic]"      # Anthropic support
python -m pip install ".[all-providers]"  # every optional provider
python -m pip install -e ".[dev]"         # development/security toolchain
```

OpenAI and Azure OpenAI support remain in the base install for compatibility.
Ollama uses the standard library HTTP client and needs no SDK.

## Configuration

Precedence is **CLI overrides → repository `.commitgen.yaml` → environment →
typed defaults**. Discovery checks only the selected repository root; it never
walks parent directories.

```yaml
model: llama3.2
default_style: conventional
max_tokens: 4096
```

Keep credentials in the environment, not YAML. macOS and Linux (bash/zsh):

```bash
export AI_COMMIT_PROVIDER="openai"
export AI_COMMIT_API_KEY="..."
export AI_COMMIT_MODEL="gpt-6-luna"
```

Windows (PowerShell):

```powershell
$env:AI_COMMIT_PROVIDER = "openai"
$env:AI_COMMIT_API_KEY = "..."
$env:AI_COMMIT_MODEL = "gpt-6-luna"
```

Auto-discovered repository YAML accepts generation preferences only. Set
provider, endpoints, timeout, and retry policy through trusted environment/CLI
input or an explicitly supplied `--config` file.

Azure uses `AZURE_OPENAI_API_KEY`, `AI_COMMIT_AZURE_ENDPOINT`,
`AI_COMMIT_AZURE_DEPLOYMENT`, and `AI_COMMIT_AZURE_API_VERSION`. Anthropic
accepts only `ANTHROPIC_API_KEY`; Ollama
needs no key. See [configuration](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/docs/configuration.md).

## Usage

```shell
commitgen generate --style concise
# Add JWT validation middleware

commitgen generate --style conventional
# feat(auth): add JWT validation middleware

commitgen generate --style detailed
# Implement JWT validation middleware and protect API endpoints.

commitgen generate --provider anthropic --model claude-sonnet-5-6
commitgen generate --provider ollama --model llama3.2
commitgen styles
commitgen config
```

Examples illustrate formatting only; generated messages may describe only
changes present in the selected diff.

Install the managed hook:

```shell
commitgen install-hook -C /path/to/repository
commitgen install-hook -C /path/to/repository --force
```

On Windows, pass a Windows path such as `C:\path\to\repository`. `--force`
preserves a foreign hook in a non-colliding backup. Set `COMMITGEN_SKIP=1` to
skip generation for one commit (in bash: `COMMITGEN_SKIP=1 git commit`). See
[Git hook integration](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/docs/hooks.md).

## Engineering highlights

| Concern | Implementation |
| --- | --- |
| Architecture | Clean Architecture, ports/adapters, explicit composition root |
| Patterns | Provider Strategy, registry Factory, retry Decorator, SDK/HTTP Adapters |
| Domain | Frozen Pydantic models, style-aware validation, deterministic local classifier |
| Safety | Shell-free Git, disabled external diff/textconv, bounded reads, JSON prompt framing |
| Testability | Injected clients/transports/sleep/filesystem; no real provider network |
| UX | Typer commands, Rich interactive output, quiet non-interactive hook runtime |

## Testing and quality

```shell
ruff check .
ruff format --check .
mypy src
pytest --cov-fail-under=90
bandit -r src -q
pip-audit
python -m build
```

Unit tests use small provider/transport fakes. Integration tests create temporary
Git repositories and exercise real Git without real LLM calls. See
[testing](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/docs/testing.md) and [edge cases](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/docs/edge-cases.md).

## Security and privacy

Remote providers receive bounded staged diff content. Ollama is local by default,
but an explicitly configured remote Ollama endpoint also receives the diff.
Credentials are provider-specific, never reused across vendors, and should
remain in environment variables or a secret manager. Auto-discovered repository
YAML cannot select providers/endpoints or transport policy. Prompt JSON framing
reduces, but cannot eliminate, prompt-injection risk. Hook
provider/config/no-change failures are fail-open; unsafe message paths and file
types fail closed.

## Roadmap

- See the prioritized [technical roadmap](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/docs/roadmap.md).
- [ ] Interactive candidate selection and editing
- [ ] Privacy-safe local response caching
- [ ] Versioned third-party provider plugin SDK
- [ ] Streaming UX where provider APIs support it
- [x] Tag-triggered PyPI release workflow with trusted publishing ([releasing](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/docs/releasing.md))
- [ ] Signed artifacts and SBOM

## Contributing

Install `.[dev]`, run the quality commands above, and keep provider tests offline.
Architecture decisions and extension guidance live in
[docs/architecture.md](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/docs/architecture.md).

## License

[MIT](https://github.com/privlin-lgtm/ai_commit_generator/blob/main/LICENSE)
