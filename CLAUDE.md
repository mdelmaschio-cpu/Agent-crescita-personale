# CLAUDE.md — AI Assistant Guide for Hermes Agent

> **For a detailed developer reference, see [AGENTS.md](./AGENTS.md) and [CONTRIBUTING.md](./CONTRIBUTING.md).**
> This file is specifically tuned for Claude Code and other AI coding assistants.

---

## Project Overview

**Hermes Agent** (`hermes-agent` v0.4.0) is a large Python/Node multi-platform AI agent framework by Nous Research. It supports 200+ LLM providers, 44+ tools, 94 bundled skills, and 13 messaging platform adapters (Telegram, Discord, Slack, etc.).

- **Python:** 3.11+
- **Package manager:** `uv` (not pip)
- **License:** MIT
- **Entry point:** `hermes` CLI, `hermes-agent` bare agent, `hermes-acp` editor adapter

---

## Essential Commands

```bash
# Always activate venv first
source venv/bin/activate

# Install (all extras including dev)
uv pip install -e ".[all,dev]"

# Run tests (full suite)
python -m pytest tests/ -q --ignore=tests/integration --tb=short -n auto

# Run focused test subsets
python -m pytest tests/test_model_tools.py -q        # Toolset resolution
python -m pytest tests/test_cli_init.py -q           # CLI config loading
python -m pytest tests/gateway/ -q                  # Gateway tests
python -m pytest tests/tools/ -q                    # Tool-level tests
python -m pytest tests/test_run_agent.py -q         # Core agent loop

# Start the CLI
hermes

# Run the agent directly
hermes-agent --model anthropic/claude-opus-4.6 --message "Hello"
```

**Always run the full test suite before pushing changes.**

---

## Repository Structure

```
hermes-agent/
├── run_agent.py          # AIAgent class — core conversation/tool loop (7,400 lines)
├── cli.py                # HermesCLI class — interactive TUI (7,384 lines)
├── model_tools.py        # Tool orchestration, handle_function_call()
├── toolsets.py           # Toolset definitions, _HERMES_CORE_TOOLS
├── toolset_distributions.py  # Toolset composition for platforms
├── hermes_state.py       # SessionDB — SQLite + FTS5 session store
├── hermes_constants.py   # Global constants
├── hermes_time.py        # Timezone handling
├── batch_runner.py       # Parallel trajectory generation
├── agent/                # Agent internals (prompt, compression, display, etc.)
├── tools/                # 44+ tool implementations + central registry
├── toolsets.py           # Toolset definitions
├── hermes_cli/           # All `hermes` subcommands (setup, config, auth, etc.)
├── gateway/              # Messaging platform adapters + event loop
├── skills/               # 94 bundled skills (SKILL.md + references)
├── optional-skills/      # 12 additional optional skill categories
├── environments/         # RL training environments (Atropos)
├── acp_adapter/          # VS Code / Zed / JetBrains ACP integration
├── cron/                 # Scheduler (jobs.py, scheduler.py)
├── tests/                # ~6,259 pytest tests across 86 files
├── docs/                 # Architecture & integration docs
├── website/              # Docusaurus documentation site
├── pyproject.toml        # Project metadata and dependencies
├── .env.example          # Full environment variable reference
└── cli-config.yaml.example  # CLI configuration reference
```

**User config lives at:** `~/.hermes/config.yaml` (settings) and `~/.hermes/.env` (API keys).

---

## File Dependency Chain

Understanding this chain is critical to avoid circular imports:

```
tools/registry.py      ← no deps; imported by ALL tool files
       ↑
tools/*.py             ← each calls registry.register() at import time
       ↑
model_tools.py         ← imports registry + triggers tool discovery
       ↑
run_agent.py  cli.py  batch_runner.py  environments/  gateway/
```

**Never import `model_tools.py` from within `tools/`** — it would create a circular dependency. The registry pattern exists specifically to prevent this.

---

## Key Architectural Patterns

### 1. Self-Registering Tool System

Each tool file calls `registry.register()` at module level (import time). `model_tools.py` triggers discovery by importing all tool modules. No central list of tools exists except in `model_tools.py`'s `_discover_tools()`.

```python
# tools/your_tool.py
from tools.registry import registry

registry.register(
    name="your_tool",
    toolset="category",
    schema={"name": "your_tool", "description": "...", "parameters": {...}},
    handler=lambda args, **kw: your_tool(args.get("param"), task_id=kw.get("task_id")),
    check_fn=lambda: bool(os.getenv("REQUIRED_KEY")),
    requires_env=["REQUIRED_KEY"],
)
```

All handlers **must return a JSON string**.

### 2. Adding a New Tool (3 files)

1. **Create** `tools/your_tool.py` with `registry.register()` call
2. **Add import** in `model_tools.py` `_discover_tools()` list
3. **Add to toolset** in `toolsets.py` — either `_HERMES_CORE_TOOLS` (all platforms) or a new/existing toolset

### 3. Adding a Slash Command (3–4 files)

1. Add `CommandDef` to `COMMAND_REGISTRY` in `hermes_cli/commands.py`
2. Add handler in `HermesCLI.process_command()` in `cli.py`
3. Optionally add handler in `gateway/run.py` for gateway support
4. For persistent settings, use `save_config_value()` in `cli.py`

### 4. Toolset Composition

Toolsets can include other toolsets recursively. Diamond dependencies are handled via cycle detection. All messaging platforms share `_HERMES_CORE_TOOLS`. Use `resolve_toolset(name)` to get the full flat list of tools.

### 5. Async/Sync Bridging

Hermes uses persistent event loops per thread (not `asyncio.run()`) to keep async HTTP clients alive. Do not use `asyncio.run()` anywhere in tool code — use `_run_async(coro)` from `model_tools.py`.

### 6. Config System (Two Separate Loaders)

| Loader | Used by | Location |
|--------|---------|----------|
| `load_cli_config()` | CLI interactive mode | `cli.py` |
| `load_config()` | `hermes tools`, `hermes setup` | `hermes_cli/config.py` |
| Direct YAML load | Gateway | `gateway/run.py` |

To add a config option: add to `DEFAULT_CONFIG` in `hermes_cli/config.py` and bump `_config_version`.

---

## Testing Conventions

- **Framework:** pytest + pytest-asyncio + pytest-xdist
- **Test isolation:** `_isolate_hermes_home` autouse fixture redirects `HERMES_HOME` to a temp dir — never write to `~/.hermes/` in tests
- **Timeout:** 30 seconds per test (enforced via SIGALRM on Unix)
- **Mock classes:** `MockServer`, `MockFunction`, `MockMessage`, `MockChatCompletion` in `tests/fakes/`
- **Integration tests excluded from CI:** `--ignore=tests/integration`
- **Parallelization:** `-n auto` (pytest-xdist)

```bash
# Run with verbose output and stop on first failure
python -m pytest tests/ -x -v --tb=short

# Run a single test
python -m pytest tests/test_run_agent.py::TestClassName::test_method_name -v
```

---

## Important Policies — Do Not Violate

### Prompt Caching Must Not Break
Prompt cache validity is maintained throughout a conversation. **Never:**
- Alter past context mid-conversation
- Change toolsets mid-conversation
- Reload memories or rebuild system prompts mid-conversation

The **only** permitted context modification is during compression (`agent/context_compressor.py`).

### Tool Schema Cross-References Forbidden
Do **not** mention tools from other toolsets by name inside tool schema descriptions. Those tools may not be available. Add cross-references dynamically in `get_tool_definitions()` in `model_tools.py` (see `browser_navigate`/`execute_code` post-processing blocks for the pattern).

### Working Directory Behavior
- **CLI:** `os.getcwd()` (user's current directory)
- **Messaging/Gateway:** `MESSAGING_CWD` env var (defaults to home directory)

---

## Known Pitfalls

| Pitfall | Correct Approach |
|---------|-----------------|
| `simple_term_menu` for menus | Use `curses` (see `hermes_cli/tools_config.py`) |
| `\033[K` ANSI erase in spinner/display | Use space-padding: `f"\r{line}{' ' * pad}"` |
| Hardcoded `~/.hermes/` paths in tests | Use `HERMES_HOME` env var (set by conftest fixture) |
| `asyncio.run()` in tool code | Use `_run_async(coro)` from `model_tools.py` |
| `_last_resolved_tool_names` process global | Save/restore around subagent runs (see `delegate_tool.py`) |
| Circular import via `model_tools` in `tools/` | Only import `tools/registry.py` inside tool files |

---

## Skills System

Skills are markdown-driven prompt injections, not code. Structure:

```
skills/{category}/{skill-name}/
├── SKILL.md           # Metadata + instructions (YAML frontmatter + markdown)
├── DESCRIPTION.md     # Category overview
└── references/        # API guides, examples, templates
```

Skills are injected as **user messages** (not system prompt) to preserve Anthropic prompt caching. They are loaded at conversation start from `~/.hermes/skills/`.

---

## Provider Support

Default model: `anthropic/claude-opus-4.6` (via OpenRouter or direct Anthropic). Supported providers: OpenRouter, OpenAI, Anthropic, GitHub Copilot (OAuth), Nous Portal, z.ai/GLM, Kimi, MiniMax, OpenCode, DashScope, and any OpenAI-compatible endpoint (Ollama, llama.cpp, vLLM).

Provider routing uses `litellm` under the hood. The `hermes model` subcommand handles model switching.

---

## Terminal Backends

The `terminal` tool supports 6 backends: `local`, `docker`, `ssh`, `modal`, `daytona`, `singularity`. Backend is selected via `TERMINAL_BACKEND` env var or `terminal.backend` in config.yaml.

---

## Gateway (Messaging Platforms)

13 platform adapters share a common `PlatformBase` abstract class in `gateway/base.py`. The main event loop is in `gateway/run.py`. To add a new platform, follow `gateway/platforms/ADDING_A_PLATFORM.md`.

---

## RL Training

The `environments/` directory contains Atropos-compatible training environments. `batch_runner.py` handles parallel trajectory generation. The `tinker-atropos/` submodule provides RL framework integration.

---

## Git & CI

- **CI:** GitHub Actions (`.github/workflows/tests.yml`) — Python 3.11, uv, pytest on push/PR to main
- **Submodules:** `mini-swe-agent/`, `tinker-atropos/` — clone with `--recurse-submodules`
- **Versioning:** Semantic versioning (`pyproject.toml` + `RELEASE_v*.md`)
- **Contribution priority:** bug fixes → cross-platform compatibility → security → performance → features

```bash
# Clone with submodules
git clone --recurse-submodules <repo-url>

# Update submodules
git submodule update --init --recursive
```

---

## Quick Reference: Core Classes

| Class | File | Purpose |
|-------|------|---------|
| `AIAgent` | `run_agent.py` | Core agent loop, `chat()`, `run_conversation()` |
| `HermesCLI` | `cli.py` | Interactive TUI, slash commands |
| `ToolRegistry` | `tools/registry.py` | Tool schema + handler registry |
| `SessionDB` | `hermes_state.py` | SQLite session store with FTS5 |
| `ContextCompressor` | `agent/context_compressor.py` | Auto-summarization at context limits |
| `PlatformBase` | `gateway/base.py` | Abstract base for messaging adapters |
| `SkinConfig` | `hermes_cli/skin_engine.py` | CLI visual theme data |
| `HermesAgentLoop` | `environments/agent_loop.py` | RL training interface |
