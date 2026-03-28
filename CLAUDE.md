# CLAUDE.md — Hermes Agent Development Guide

> AI assistant reference for the `hermes-agent` codebase. For full docs see `AGENTS.md` and `CONTRIBUTING.md`.

## Project Overview

**Hermes Agent** (v0.4.0) is a self-improving AI agent by [Nous Research](https://nousresearch.com). It features:
- A closed learning loop: agent-curated memory, autonomous skill creation, FTS5 session search
- Multi-platform delivery: CLI, Telegram, Discord, Slack, WhatsApp, Signal
- Six terminal backends: local, Docker, SSH, Daytona, Singularity, Modal
- Tool-calling over OpenAI-compatible APIs (supports 200+ models via OpenRouter)
- RL training integration (Atropos environments)

---

## Environment Setup

```bash
# Always activate the venv before running any Python command
source venv/bin/activate

# Full install (contributors)
git clone --recurse-submodules https://github.com/NousResearch/hermes-agent.git
cd hermes-agent
uv venv venv --python 3.11
source venv/bin/activate
uv pip install -e ".[all,dev]"
uv pip install -e "./mini-swe-agent"

# User config lives at:
~/.hermes/config.yaml    # settings (copy from cli-config.yaml.example)
~/.hermes/.env           # API keys
```

Python **3.11+** required. Canonical dependency list is in `pyproject.toml`; `requirements.txt` is a convenience alias only.

---

## Repository Structure

```
hermes-agent/
├── run_agent.py              # AIAgent class — core conversation loop (~370k lines)
├── model_tools.py            # Tool orchestration, _discover_tools(), handle_function_call()
├── toolsets.py               # Toolset definitions, _HERMES_CORE_TOOLS list
├── toolset_distributions.py  # Platform-specific toolset distributions
├── cli.py                    # HermesCLI class — interactive TUI (~330k lines)
├── hermes_state.py           # SessionDB — SQLite session store with FTS5 search
├── hermes_constants.py       # Shared constants
├── hermes_time.py            # Timezone/time utilities
├── batch_runner.py           # Parallel batch trajectory generation
├── trajectory_compressor.py  # Trajectory compression for RL training
├── utils.py                  # Misc utilities
│
├── agent/                    # Agent internals
│   ├── prompt_builder.py         # System prompt assembly
│   ├── context_compressor.py     # Auto context compression
│   ├── prompt_caching.py         # Anthropic prompt caching
│   ├── auxiliary_client.py       # Auxiliary LLM client (vision, summarization)
│   ├── model_metadata.py         # Model context lengths, token estimation
│   ├── models_dev.py             # models.dev registry integration
│   ├── display.py                # KawaiiSpinner, tool preview formatting
│   ├── skill_commands.py         # Skill slash commands (shared CLI/gateway)
│   ├── trajectory.py             # Trajectory saving helpers
│   ├── smart_model_routing.py    # Provider-aware model routing
│   ├── insights.py               # Usage analytics
│   ├── anthropic_adapter.py      # Anthropic API adapter
│   └── usage_pricing.py          # Token cost tracking
│
├── hermes_cli/               # CLI subcommands and setup
│   ├── main.py               # Entry point — all `hermes` subcommands
│   ├── config.py             # DEFAULT_CONFIG, OPTIONAL_ENV_VARS, migration
│   ├── commands.py           # Slash command definitions + SlashCommandCompleter
│   ├── callbacks.py          # Terminal callbacks (clarify, sudo, approval)
│   ├── setup.py              # Interactive setup wizard
│   ├── skin_engine.py        # Skin/theme engine
│   ├── skills_config.py      # `hermes skills` — enable/disable skills
│   ├── tools_config.py       # `hermes tools` — enable/disable tools
│   ├── skills_hub.py         # `/skills` slash command (search, browse, install)
│   ├── models.py             # Model catalog, provider model lists
│   └── auth.py               # Provider credential resolution
│
├── tools/                    # Tool implementations (one file per tool)
│   ├── registry.py               # Central tool registry (schemas, handlers, dispatch)
│   ├── approval.py               # Dangerous command detection
│   ├── terminal_tool.py          # Terminal orchestration
│   ├── process_registry.py       # Background process management
│   ├── file_tools.py             # File read/write/search/patch
│   ├── web_tools.py              # Web search/extract (Parallel + Firecrawl)
│   ├── browser_tool.py           # Browserbase browser automation
│   ├── code_execution_tool.py    # execute_code sandbox
│   ├── delegate_tool.py          # Subagent delegation
│   ├── mcp_tool.py               # MCP client
│   ├── memory_tool.py            # Persistent memory
│   ├── todo_tool.py              # Agent-level todo tracking
│   ├── vision_tools.py           # Vision/image analysis
│   ├── tts_tool.py               # Text-to-speech
│   ├── session_search_tool.py    # FTS5 session search
│   ├── skill_manager_tool.py     # Skill management
│   └── environments/             # Terminal backends (local, docker, ssh, modal, daytona, singularity)
│
├── gateway/                  # Messaging platform gateway
│   ├── run.py                # Main loop, slash commands, message dispatch
│   ├── session.py            # SessionStore — conversation persistence
│   └── platforms/            # Adapters: telegram, discord, slack, whatsapp, signal, matrix, email, etc.
│
├── acp_adapter/              # ACP server (VS Code / Zed / JetBrains integration)
├── cron/                     # Scheduler (jobs.py, scheduler.py)
├── environments/             # RL training environments (Atropos)
├── honcho_integration/       # Honcho dialectic user modeling
├── skills/                   # Bundled skills (ship with every install)
├── optional-skills/          # Official but non-default skills
├── tests/                    # Pytest suite (~3000 tests)
├── website/                  # Docusaurus documentation site
├── landingpage/              # Landing page static files
├── mini-swe-agent/           # Git submodule — terminal backend
└── tinker-atropos/           # Git submodule — RL training integration
```

---

## File Dependency Chain

```
tools/registry.py  (no deps — imported by all tool files)
       ↑
tools/*.py  (each calls registry.register() at import time)
       ↑
model_tools.py  (imports tools/registry + triggers tool discovery)
       ↑
run_agent.py, cli.py, batch_runner.py, environments/
```

**Never** create circular imports through this chain.

---

## Core Classes

### AIAgent (`run_agent.py`)

```python
class AIAgent:
    def chat(self, message: str) -> str:
        """Simple interface — returns final response string."""

    def run_conversation(self, user_message: str, system_message: str = None,
                         conversation_history: list = None, task_id: str = None) -> dict:
        """Full interface — returns dict with final_response + messages."""
```

The agent loop is fully synchronous. Messages follow OpenAI format:
`{"role": "system|user|assistant|tool", ...}`. Reasoning content goes in `assistant_msg["reasoning"]`.

### HermesCLI (`cli.py`)

- **Rich** for banner/panels, **prompt_toolkit** for input with autocomplete
- `load_cli_config()` merges hardcoded defaults + user YAML config
- `process_command()` dispatches on canonical command name from the central registry
- Skill slash commands injected as **user messages** (not system prompt) to preserve prompt caching

---

## Key Patterns

### Adding a Tool (3 files)

**1. Create `tools/your_tool.py`:**
```python
from tools.registry import registry

registry.register(
    name="example_tool",
    toolset="example",
    schema={"name": "example_tool", "description": "...", "parameters": {...}},
    handler=lambda args, **kw: example_tool(args.get("param", ""), task_id=kw.get("task_id")),
    check_fn=lambda: bool(os.getenv("EXAMPLE_API_KEY")),
    requires_env=["EXAMPLE_API_KEY"],
)
```
All handlers **must return a JSON string**.

**2.** Add import in `model_tools.py` `_discover_tools()` list.

**3.** Add to `toolsets.py` — `_HERMES_CORE_TOOLS` (all platforms) or a new toolset.

Agent-level tools (todo, memory) are intercepted by `run_agent.py` before `handle_function_call()`. See `todo_tool.py` for the pattern.

### Adding a Slash Command (3 files)

**1.** Add `CommandDef` to `COMMAND_REGISTRY` in `hermes_cli/commands.py`:
```python
CommandDef("mycommand", "Description", "Session", aliases=("mc",), args_hint="[arg]")
```

**2.** Add handler in `HermesCLI.process_command()` in `cli.py`.

**3.** If gateway-available, add handler in `gateway/run.py`.

CommandDef fields: `name`, `description`, `category` (Session/Configuration/Tools & Skills/Info/Exit), `aliases`, `args_hint`, `cli_only`, `gateway_only`.

### Adding Configuration

- **config.yaml**: Add to `DEFAULT_CONFIG` in `hermes_cli/config.py`; bump `_config_version` (currently 5)
- **.env variables**: Add to `OPTIONAL_ENV_VARS` in `hermes_cli/config.py` with `description`, `prompt`, `url`, `password`, `category` metadata

### Skill vs Tool Decision

**Make it a Skill** when: capability can be expressed as instructions + shell commands + existing tools, or wraps an external CLI/API.

**Make it a Tool** when: requires end-to-end API key management, custom processing logic that must execute precisely, or handles binary/streaming/real-time data.

**Bundled skill** (`skills/`): broadly useful to most users. **Optional skill** (`optional-skills/`): official but not universally needed. **Skills Hub**: specialized or community-contributed.

---

## Critical Policies

### Prompt Caching Must Not Break
Do **NOT** alter past context mid-conversation, change toolsets mid-conversation, or reload memories/rebuild system prompts mid-conversation. Cache-breaking causes dramatically higher costs. The ONLY exception is context compression.

### Working Directory
- **CLI**: Uses `os.getcwd()`
- **Messaging gateway**: Uses `MESSAGING_CWD` env var (default: home directory)

### Tool Schema Descriptions
Do **NOT** hardcode cross-tool references in schema descriptions — those tools may be unavailable. Add dynamic cross-references in `get_tool_definitions()` in `model_tools.py` (see `browser_navigate`/`execute_code` post-processing blocks).

### Tests
- Never write to `~/.hermes/` in tests — the `_isolate_hermes_home` autouse fixture in `tests/conftest.py` redirects `HERMES_HOME` to a temp dir
- Mark tests requiring external APIs with `@pytest.mark.integration`

---

## Known Pitfalls

| Issue | Guidance |
|-------|----------|
| Interactive menus | Do NOT use `simple_term_menu` (renders bugs in tmux/iTerm2). Use `curses` (stdlib). See `hermes_cli/tools_config.py`. |
| ANSI in spinner/display | Do NOT use `\033[K` (erase-to-EOL) — leaks as `?[K` under `prompt_toolkit`. Use space-padding: `f"\r{line}{' ' * pad}"`. |
| `_last_resolved_tool_names` | Process-global in `model_tools.py`. `_run_single_child()` in `delegate_tool.py` saves/restores it around subagent runs. New code reading this global may see stale values during child agent execution. |

---

## Testing

```bash
source venv/bin/activate

python -m pytest tests/ -q                           # Full suite (~3000 tests, ~3 min)
python -m pytest tests/test_model_tools.py -q        # Toolset resolution
python -m pytest tests/test_cli_init.py -q           # CLI config loading
python -m pytest tests/gateway/ -q                   # Gateway tests
python -m pytest tests/tools/ -q                     # Tool-level tests
python -m pytest tests/ -q -m integration            # Integration tests (needs API keys)
```

CI runs `pytest tests/ -q --ignore=tests/integration -n auto` on every push/PR to `main`.

Always run the full suite before pushing changes.

---

## CI/CD

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| `tests.yml` | push/PR to `main` | Run pytest suite (non-integration, parallel) |
| `docs-site-checks.yml` | PR touching `website/` | Build Docusaurus docs |
| `deploy-site.yml` | push to `main` touching `website/` or `landingpage/` | Deploy to GitHub Pages at `hermes-agent.nousresearch.com` |

---

## Skin/Theme System

Skins are pure data in `hermes_cli/skin_engine.py`. No code changes needed for new skins.

- Built-in skins: `default` (gold/kawaii), `ares` (crimson/bronze), `mono` (grayscale), `slate` (blue)
- User skins: `~/.hermes/skins/<name>.yaml` — drop-in YAML, activated with `/skin <name>` or `display.skin: <name>` in config
- Missing skin values inherit from the `default` skin automatically

---

## Gateway Platforms

Supported: Telegram, Discord, Slack, WhatsApp, Signal, Matrix, Email, Home Assistant, Mattermost, DingTalk, SMS, Webhook. See `gateway/platforms/ADDING_A_PLATFORM.md` for the pattern to add new platforms.

Background process notifications are controlled by `display.background_process_notifications` in config (or `HERMES_BACKGROUND_NOTIFICATIONS` env var): `all` | `result` | `error` | `off`.

---

## Entry Points

| Command | Module |
|---------|--------|
| `hermes` | `hermes_cli.main:main` |
| `hermes-agent` | `run_agent:main` |
| `hermes-acp` | `acp_adapter.entry:main` |
