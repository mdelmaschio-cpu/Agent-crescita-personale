# CLAUDE.md — Hermes Agent Codebase Guide

This file provides AI coding assistants with the essential context needed to work effectively in the Hermes Agent codebase.

> For full developer documentation see `AGENTS.md` and `CONTRIBUTING.md`.

---

## Project Overview

**Hermes Agent** (`hermes-agent` v0.4.0) is a self-improving AI agent framework by Nous Research. It:
- Runs as a CLI, messaging gateway (15+ platforms), or IDE integration (ACP)
- Creates and improves skills autonomously from experience
- Supports any OpenAI-compatible LLM provider
- Uses a synchronous agent loop with 40+ tools

---

## Development Environment

```bash
source venv/bin/activate       # ALWAYS activate before running Python

# Install all extras
uv pip install -e ".[all,dev]"
uv pip install -e "./mini-swe-agent"
uv pip install -e "./tinker-atropos"
```

**Python 3.11+ required.** User config lives in `~/.hermes/` (config.yaml, .env, skills/, memories/, state.db).

---

## Repository Layout

```
hermes-agent/
├── run_agent.py          # AIAgent class — core synchronous conversation loop
├── model_tools.py        # Tool discovery (_discover_tools), handle_function_call()
├── toolsets.py           # Toolset definitions, _HERMES_CORE_TOOLS list
├── cli.py                # HermesCLI class — TUI, prompt_toolkit, slash commands
├── hermes_state.py       # SessionDB — SQLite with FTS5 full-text search
├── batch_runner.py       # Parallel batch processing
├── toolset_distributions.py  # Toolset distribution logic
├── trajectory_compressor.py  # Context compression for RL trajectories
│
├── agent/                # Agent internals
│   ├── prompt_builder.py     # System prompt assembly
│   ├── context_compressor.py # Auto-summarization at token limits
│   ├── auxiliary_client.py   # Auxiliary LLM (vision, summarization)
│   ├── anthropic_adapter.py  # Anthropic SDK integration
│   ├── display.py            # KawaiiSpinner, tool output formatting
│   ├── model_metadata.py     # Context lengths, token estimation
│   ├── skill_commands.py     # Skill slash commands (CLI + gateway shared)
│   ├── trajectory.py         # Trajectory saving helpers
│   ├── prompt_caching.py     # Prompt cache management
│   ├── context_references.py # In-context reference tracking
│   ├── smart_model_routing.py# Dynamic model selection logic
│   ├── usage_pricing.py      # Token usage and cost tracking
│   ├── title_generator.py    # Session title generation
│   ├── insights.py           # Usage insights and analytics
│   ├── redact.py             # PII/secret redaction helpers
│   ├── models_dev.py         # Dev/experimental model catalog
│   └── copilot_acp_client.py # Copilot ACP integration
│
├── hermes_cli/           # CLI subcommands and setup
│   ├── main.py               # Entry point, all `hermes` subcommands
│   ├── config.py             # DEFAULT_CONFIG, OPTIONAL_ENV_VARS, migration
│   ├── commands.py           # Central slash command registry (CommandDef)
│   ├── callbacks.py          # Interactive callbacks (clarify, sudo, approval)
│   ├── setup.py              # Interactive setup wizard
│   ├── skin_engine.py        # Data-driven CLI theming
│   ├── skills_hub.py         # `/skills` slash command (search, browse, install)
│   ├── models.py             # Model catalog, provider model lists
│   ├── auth.py               # OAuth and login flows
│   ├── gateway.py            # Gateway subcommands
│   ├── doctor.py             # Diagnostics and health checks
│   ├── mcp_config.py         # MCP server configuration
│   ├── pairing.py            # Device/session pairing
│   ├── plugins.py            # Plugin loading system
│   ├── plugins_cmd.py        # Plugin slash commands
│   ├── tools_config.py       # Interactive tools configuration (curses-based)
│   ├── skills_config.py      # Skills configuration UI
│   ├── runtime_provider.py   # Runtime provider selection
│   ├── env_loader.py         # .env file loading logic
│   ├── curses_ui.py          # Curses UI primitives
│   ├── colors.py             # Terminal color utilities
│   ├── banner.py             # Startup banner rendering
│   ├── checklist.py          # Interactive checklist UI
│   ├── clipboard.py          # Clipboard read/write helpers
│   ├── cron.py               # Cron subcommands
│   ├── codex_models.py       # Codex/OpenAI model catalog
│   ├── copilot_auth.py       # GitHub Copilot auth
│   ├── claw.py               # OpenClaw legacy compat
│   ├── default_soul.py       # Default personality/system prompt
│   ├── status.py             # Status display utilities
│   └── uninstall.py          # Uninstall wizard
│
├── tools/                # Tool implementations (self-registering at import)
│   ├── registry.py           # Central registry (schemas, handlers, dispatch)
│   ├── approval.py           # Dangerous command detection
│   ├── terminal_tool.py      # Terminal orchestration (6 backends)
│   ├── file_operations.py    # read_file, write_file, search, patch
│   ├── file_tools.py         # Additional file utilities
│   ├── web_tools.py          # web_search, web_extract
│   ├── browser_tool.py       # Browserbase automation
│   ├── delegate_tool.py      # Subagent spawning
│   ├── code_execution_tool.py# Sandboxed Python execution
│   ├── mcp_tool.py           # MCP client (~1800 lines)
│   ├── memory_tool.py        # Persistent memory management
│   ├── vision_tools.py       # Image analysis
│   ├── tts_tool.py           # Text-to-speech (ElevenLabs, edge-tts)
│   ├── voice_mode.py         # Voice input/output mode
│   ├── image_generation_tool.py  # FAL.ai image generation
│   ├── send_message_tool.py  # Cross-platform messaging
│   ├── session_search_tool.py# FTS5 conversation search
│   ├── skill_manager_tool.py # Skill management operations
│   ├── skills_tool.py        # Skill invocation tool
│   ├── skills_hub.py         # Skills Hub client tool
│   ├── skills_sync.py        # Skills synchronization
│   ├── skills_guard.py       # Skill safety validation
│   ├── todo_tool.py          # Todo list management
│   ├── clarify_tool.py       # Clarification requests
│   ├── interrupt.py          # Interrupt/cancel handling
│   ├── cronjob_tools.py      # Cron job management tools
│   ├── checkpoint_manager.py # Checkpoint save/restore
│   ├── process_registry.py   # Background process tracking
│   ├── honcho_tools.py       # Honcho user modeling tools
│   ├── homeassistant_tool.py # Home Assistant integration
│   ├── rl_training_tool.py   # RL training tools
│   ├── mixture_of_agents_tool.py # MoA orchestration
│   ├── transcription_tools.py# Audio transcription (faster-whisper)
│   ├── openrouter_client.py  # OpenRouter API client
│   ├── mcp_oauth.py          # MCP OAuth helpers
│   ├── ansi_strip.py         # ANSI code stripping at source
│   ├── url_safety.py         # URL safety / SSRF protection
│   ├── tirith_security.py    # Tirith security checks
│   ├── website_policy.py     # Website access policy
│   ├── fuzzy_match.py        # Fuzzy string matching utilities
│   ├── patch_parser.py       # Unified diff / patch parsing
│   ├── neutts_synth.py       # NeuTTS synthesis
│   ├── debug_helpers.py      # Debug utilities
│   └── environments/         # Backends: local, docker, ssh, modal, daytona, singularity
│
├── gateway/              # Messaging platform gateway
│   ├── run.py                # GatewayRunner — platform lifecycle, message routing
│   ├── session.py            # SessionStore — conversation persistence
│   └── platforms/            # Adapters: telegram, discord, slack, whatsapp, signal, matrix…
│
├── acp_adapter/          # ACP server — VS Code / Zed / JetBrains IDE integration
├── acp_registry/         # ACP registry server
├── cron/                 # Job scheduling (jobs.py, scheduler.py)
├── environments/         # RL training environments (Atropos integration)
├── honcho_integration/   # Cross-session user modeling (Honcho)
├── skills/               # Bundled skills (copied to ~/.hermes/skills/ on install)
├── optional-skills/      # Official optional skills (not activated by default)
├── docs/                 # ACP setup, Honcho integration spec, migration notes, skins
├── scripts/              # Dev/release helper scripts
├── mini-swe-agent/       # Submodule: terminal execution backend
├── tinker-atropos/       # Submodule: RL training environments
├── tests/                # Pytest suite (~325 test files)
└── website/              # Docusaurus documentation site
```

Other top-level files worth knowing about: `hermes_constants.py`, `hermes_time.py`, `utils.py`, `mini_swe_runner.py`, `minisweagent_path.py`, `rl_cli.py`, `requirements.txt`, `setup-hermes.sh`, `cli-config.yaml.example`, the `hermes` wrapper script, and per-release notes (`RELEASE_v0.2.0.md`, etc.).

---

## File Dependency Chain

```
tools/registry.py  (no deps — imported by all tool files)
       ↑
tools/*.py         (each calls registry.register() at import time)
       ↑
model_tools.py     (imports tools/registry + triggers tool discovery via _discover_tools())
       ↑
run_agent.py, cli.py, batch_runner.py, environments/
```

**Never import `model_tools` or `tools/` in `tools/registry.py` — it is the dependency root.**

---

## Core Concepts

### Agent Loop (run_agent.py)

Entirely synchronous, living inside `AIAgent.run_conversation()` (the `while api_call_count < self.max_iterations...` loop). Tool calls are dispatched via `_execute_tool_calls`, which fans out to `_execute_tool_calls_concurrent` or `_execute_tool_calls_sequential`, with `_get_budget_warning` / `_handle_max_iterations` managing the iteration budget. Simplified shape:

```python
while api_call_count < max_iterations and iteration_budget.remaining > 0:
    response = client.chat.completions.create(model=model, messages=messages, tools=tool_schemas)
    if response.tool_calls:
        for tool_call in response.tool_calls:
            result = handle_function_call(tool_call.name, tool_call.args, task_id)
            messages.append(tool_result_message(result))
        api_call_count += 1
    else:
        return response.content
```

Messages follow OpenAI format. Reasoning content is stored in `assistant_msg["reasoning"]`. A `tool_generation_callback` hook is available for streaming tool output to the UI as it arrives.

### Tool Registration Pattern

Every tool file self-registers at import time:

```python
from tools.registry import registry

def my_tool(param: str, task_id: str = None) -> str:
    return json.dumps({"result": "..."})   # MUST return a JSON string

registry.register(
    name="my_tool",
    toolset="my_toolset",
    schema={...},   # OpenAI function-calling schema
    handler=lambda args, **kw: my_tool(param=args.get("param"), task_id=kw.get("task_id")),
    check_fn=lambda: bool(os.getenv("REQUIRED_API_KEY")),
    requires_env=["REQUIRED_API_KEY"],
)
```

### Slash Command Registry

All slash commands are `CommandDef` objects in `hermes_cli/commands.py` → `COMMAND_REGISTRY`. All consumers (CLI, gateway, Telegram bot menu, Slack routing, autocomplete) derive from this single registry automatically.

---

## How to Add Things

### New Tool (3 files)

1. **Create `tools/your_tool.py`** — implement handler, define schema, call `registry.register()`
2. **Add import** to `_modules` list in `model_tools.py` `_discover_tools()`
3. **Add to `toolsets.py`** — either `_HERMES_CORE_TOOLS` or a new named toolset

> **Ask first: should this be a skill instead?** Skills (plain text instructions + shell commands) cover 90% of new capabilities and require zero Python. Only write a Tool when you need custom Python integration, auth flows, binary data, streaming, or real-time events.

### New Slash Command (up to 3 files)

1. **Add `CommandDef`** to `COMMAND_REGISTRY` in `hermes_cli/commands.py`
2. **Add handler** in `HermesCLI.process_command()` in `cli.py`
3. **If gateway-available**, add handler in `gateway/run.py`

### New Config Option

1. Add to `DEFAULT_CONFIG` in `hermes_cli/config.py`
2. Bump `_config_version` (currently `10`) to trigger migration for existing users

### New .env Variable

Add to `OPTIONAL_ENV_VARS` in `hermes_cli/config.py`:
```python
"MY_API_KEY": {
    "description": "What it's for",
    "prompt": "Display label",
    "url": "https://provider.example/keys",
    "password": True,
    "category": "tool",   # provider | tool | messaging | setting
},
```

---

## Key Policies

### Prompt Caching — Never Break It

**Do NOT** alter past context mid-conversation, change toolsets mid-conversation, or reload memories/system prompts mid-conversation. Cache-breaking dramatically increases costs. The only intentional context mutation is during context compression.

### Tool Schema Descriptions — No Cross-Tool References

Never mention tools from other toolsets by name in schema descriptions (e.g., `browser_navigate` saying "prefer web_search"). Those tools may be absent. Add cross-references dynamically in `get_tool_definitions()` in `model_tools.py` — see the `browser_navigate` / `execute_code` blocks for the pattern.

### Security

- **SSRF protection** is enforced in `tools/url_safety.py` — all HTTP requests in `web_tools.py` and `vision_tools.py` must pass through it. Do not bypass it.
- **Shell injection**: use `shlex.split()` and avoid `shell=True`. The `_expand_path` path-suffix injection fix (`73a88a0`) is a known prior vulnerability pattern — don't repeat it.
- **ANSI stripping**: use `tools/ansi_strip.py` to clean terminal output before passing to the model.
- **PATH resolution**: macOS Homebrew paths (`/opt/homebrew/bin`, `/usr/local/bin`) are added explicitly for browser and terminal backends — don't assume system PATH is complete.

### Working Directory

- **CLI**: `os.getcwd()` (current shell directory)
- **Messaging/Gateway**: `MESSAGING_CWD` env var (defaults to home)

---

## Known Pitfalls

| Pitfall | Fix |
|---------|-----|
| `simple_term_menu` — ghosting in tmux/iTerm2 | Use `curses` (stdlib). See `hermes_cli/tools_config.py` |
| `\033[K` ANSI erase-to-EOL leaks under `prompt_toolkit` as `?[K` | Use space-padding: `f"\r{line}{' ' * pad}"` |
| `_last_resolved_tool_names` is a process-global in `model_tools.py` | `delegate_tool.py` saves/restores it around subagent runs — be careful with new code that reads this global |
| Hardcoded `~/.hermes/` paths in tests | Tests use `_isolate_hermes_home` autouse fixture — use `HERMES_HOME` env var instead |
| Stale memory overwrites in gateway | Flush agent pattern (`48b5bc6`) — don't write memory without checking for concurrent updates |
| `config.yaml` errors silently swallowed | Now logs a warning (`f9c2565`) — always propagate config parse errors |

---

## Testing

```bash
source venv/bin/activate
python -m pytest tests/ -q                           # Full suite (~325 test files, ~3 min)
python -m pytest tests/test_model_tools.py -q        # Toolset resolution
python -m pytest tests/test_cli_init.py -q           # CLI config loading
python -m pytest tests/gateway/ -q                   # Gateway tests
python -m pytest tests/tools/ -q                     # Tool-level tests
```

**Always run the full suite before pushing.** Integration tests are marked separately and have a 10-minute CI timeout. Tests must not write to `~/.hermes/` — use the `HERMES_HOME` temp dir provided by the autouse fixture.

---

## Code Style

- **PEP 8** — no strict line-length enforcement
- **Comments**: only for non-obvious intent, trade-offs, or API quirks. Don't narrate what the code does.
- **Error handling**: catch specific exceptions; log with `logger.warning()` / `logger.error(exc_info=True)`
- **Cross-platform**: never assume Unix paths or Unix-only tools

---

## Config Loaders (Three Separate Systems)

| Loader | Used by |
|--------|---------|
| `load_cli_config()` in `cli.py` | Interactive CLI mode |
| `load_config()` in `hermes_cli/config.py` | `hermes tools`, `hermes setup` subcommands |
| Direct YAML load | Gateway (`gateway/run.py`) |

`${ENV_VAR}` substitution is supported in `config.yaml` values.

---

## Skills vs Tools Decision Tree

```
Does it need custom Python/auth/binary/streaming? → YES → Tool
                                                  → NO  → Skill

Is the skill broadly useful to most users?        → YES → skills/ (bundled)
Is it official but niche/heavyweight?             → YES → optional-skills/
Otherwise                                               → Skills Hub (third-party)
```

---

## Entry Points & Common Usage

**Installed scripts** (from `pyproject.toml`):
```
hermes          → hermes_cli.main:main       (interactive CLI / TUI)
hermes-agent    → run_agent:main             (standalone agent API)
hermes-acp      → acp_adapter.entry:main     (IDE integration via ACP)
```

**Common CLI commands**:
```bash
hermes                    # Interactive TUI (default)
hermes -q "Question"      # One-shot query
hermes model              # Switch LLM provider / model
hermes setup              # Interactive configuration wizard
hermes gateway start      # Start messaging platform gateway
hermes tools              # Enable/disable tools (curses UI)
hermes skills browse      # Search/install skills from Skills Hub
hermes doctor             # Diagnostics and health checks
```

---

## Gateway — Supported Messaging Platforms

`gateway/platforms/` contains adapters for 15+ platforms:

| Platform | File |
|----------|------|
| Telegram | `telegram.py` |
| Discord | `discord.py` |
| Slack | `slack.py` |
| WhatsApp (Cloud API) | `whatsapp.py` |
| Signal | `signal.py` |
| Matrix / Element | `matrix.py` |
| Email (IMAP/SMTP) | `email.py` |
| SMS | `sms.py` |
| DingTalk | `dingtalk.py` |
| Mattermost | `mattermost.py` |
| WebHook | `webhook.py` |
| REST API server | `api_server.py` |
| + more | — |

All platforms share `gateway/session.py` (`SessionStore`) for conversation persistence and `gateway/run.py` (`GatewayRunner`) for lifecycle management. Working directory is controlled by `MESSAGING_CWD` (defaults to `$HOME`).

---

## Bundled Skills

`skills/` contains 24 categories copied to `~/.hermes/skills/` on install (plus an `index-cache/` dir of scraped Skills Hub indexes — not a skill category itself). Each skill has `SKILL.md` (LLM instructions) + `commands.sh` (shell commands) + optional `.RULES`.

| Category | Skills |
|----------|--------|
| `github/` | PR review, branch management, issue handling |
| `productivity/` | Email, calendar, Notion, document management |
| `software-development/` | Docker, linting, testing, CI/CD, deployment |
| `research/` | arXiv, academic papers, knowledge synthesis |
| `data-science/` | Pandas, visualization, data analysis |
| `apple/`, `media/`, `music-creation/` | macOS/media-specific utilities |
| `gaming/`, `leisure/` | Entertainment and hobby-oriented skills |
| `autonomous-ai-agents/`, `creative/`, `diagramming/`, `dogfood/` | Agent orchestration, creative generation, diagrams, internal dogfooding |
| `domain/`, `email/`, `feeds/`, `gifs/` | Domain lookups, email workflows, RSS/feeds, GIF creation |
| `inference-sh/`, `mcp/`, `mlops/`, `note-taking/` | inference.sh integration, MCP helpers, MLOps, notes |
| `smart-home/`, `social-media/` | Home automation, social posting |

`optional-skills/` holds official but niche/heavyweight integrations (blockchain, health, security, MCP-heavy) — not activated by default, discoverable via `hermes skills browse`.

**Skills Decision Tree**:
```
Does it need custom Python / auth / binary / streaming?  → YES → Tool
                                                         → NO  → Skill

Is the skill broadly useful to most users?               → YES → skills/ (bundled)
Is it official but niche or heavyweight?                 → YES → optional-skills/
Otherwise                                                      → Skills Hub (third-party)
```

---

## Async Tools in a Synchronous Loop

The core agent loop is entirely synchronous. Tools that require async code use a thread-local event loop bridge:

```python
# Pattern used inside tools/
import asyncio

def _run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                return pool.submit(asyncio.run, coro).result()
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)
```

Do not add `async def` to tool handlers — the synchronous boundary is intentional.

---

## Dependencies Summary

**Core** (always installed):
- LLM APIs: `openai`, `anthropic>=0.39.0`
- Web: `firecrawl-py`, `parallel-web>=0.4.2`, `httpx`, `requests`
- TUI: `prompt_toolkit`, `rich`
- Config: `pyyaml`, `python-dotenv`, `pydantic>=2.0`
- Auth: `PyJWT[crypto]`
- Speech: `edge-tts`, `faster-whisper>=1.0.0`
- Image gen: `fal-client`
- Utils: `fire`, `tenacity`, `jinja2`, `typer`, `platformdirs`, `litellm>=1.75.5`

**Optional extras** (`uv pip install -e ".[extra]"`):
| Extra | Installs |
|-------|---------|
| `[modal]` | `swe-rex[modal]` — Modal serverless backend |
| `[daytona]` | `daytona` — Daytona serverless backend |
| `[messaging]` | `python-telegram-bot`, `discord.py`, `slack-bolt`, `aiohttp` |
| `[slack]` | Slack-only messaging deps |
| `[matrix]` | Matrix/Element gateway deps |
| `[dingtalk]` | DingTalk gateway deps |
| `[sms]` | SMS gateway deps |
| `[homeassistant]` | Home Assistant integration deps |
| `[cron]` | `croniter` — Job scheduling |
| `[cli]` | `simple-term-menu` and other CLI extras |
| `[pty]` | PTY-backed terminal support |
| `[tts-premium]` | `elevenlabs` — Premium TTS |
| `[voice]` | `sounddevice`, `numpy` — Voice input/output |
| `[mcp]` | `mcp>=1.2.0` — Model Context Protocol |
| `[honcho]` | Honcho cross-session user modeling |
| `[acp]` | `agent-client-protocol` — IDE integration |
| `[rl]` | `atroposlib`, `tinker`, `fastapi`, `uvicorn`, `wandb` |
| `[yc-bench]` | Benchmark harness deps |
| `[all,dev]` | All extras + `pytest`, `pytest-xdist`, `pytest-asyncio` |

**Node.js** (`package.json`): `agent-browser ^0.13.0` — required for Browserbase automation (`tools/browser_tool.py`). Node ≥ 18 required.

---

## Test Organization

```
tests/
├── test_*.py               # ~80 root-level tests (agent loop, CLI, model tools, etc.)
├── agent/                  # Agent internals (prompt builder, compressor, etc.)
├── tools/                  # Tool-level tests (one file per tool)
├── gateway/                # Platform adapter tests (20+ files)
├── hermes_cli/             # CLI config, setup wizard, auth
├── skills/                 # Skill invocation tests
├── cron/                   # Scheduling tests
├── honcho_integration/     # User modeling
├── acp/                    # IDE integration
├── integration/            # External API tests — excluded from CI via -m not integration
└── fakes/                  # Shared mock objects and fixtures
```

Key fixture: `_isolate_hermes_home` (autouse) — redirects `HERMES_HOME` to a temp dir. **Never write to `~/.hermes/` in tests.**

```bash
# CI command (from tests.yml)
pytest tests/ -q --ignore=tests/integration --tb=short -n auto
```

---

## CI/CD

- **Tests**: `.github/workflows/tests.yml` runs `pytest tests/ -q --ignore=tests/integration -n auto` on push/PR; 10-minute timeout; cancels in-progress runs on same branch
- **Docs**: Docusaurus site deployed from `website/` via `deploy-site.yml`
- **CI env vars**: `OPENROUTER_API_KEY=""`, `OPENAI_API_KEY=""`, `NOUS_API_KEY=""` — intentionally empty to prevent real API calls in tests
- **Current version**: `0.4.0` (v2026.3.23)
