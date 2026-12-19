# clodex

Launch an **unmodified** Claude Code against either your **ChatGPT / Codex
subscription** or the **DeepSeek API**, while plain `claude` keeps working in
parallel. All three commands share Claude Code's normal configuration.

This is a fork of [`raine/claude-code-proxy`](https://github.com/raine/claude-code-proxy)
(MIT). `clodex` reuses the tokens you already have from `codex login`
(`~/.codex/auth.json`), so there is **no separate OAuth step**. `claudeep`
connects directly to DeepSeek's Anthropic-compatible API.

## How it works

```
clodex ───► local proxy ───► chatgpt.com/backend-api/codex
              auth via your existing ~/.codex/auth.json

claudeep ──────────────────► api.deepseek.com/anthropic
              auth via DEEPSEEK_API_KEY

claude, clodex, and claudeep all exec the same unmodified Claude Code binary
and use its normal ~/.claude configuration. Provider variables are scoped to
the launched process.
```

- **Nothing is patched.** The Claude Code binary is never modified and survives
  updates. `clodex` and `claudeep` are sibling commands.
- **Shared Claude Code configuration.** Settings, plugins, MCP servers, history,
  and sessions remain under `~/.claude` for all three commands.
- **No provider interference.** Routing and authentication variables live only
  inside the launched process, so plain `claude` still talks to Anthropic.
- **One source of truth for Codex auth.** The fork reads *and writes back*
  `~/.codex/auth.json` in Codex's own schema, so the rotating refresh token
  stays in sync between clodex and the official Codex CLI.

### The fork's proxy change

[`src/providers/codex/auth/codex_cli_store.rs`](src/providers/codex/auth/codex_cli_store.rs)
— an `AuthStorage` adapter backed by `~/.codex/auth.json`, selected when
`CCP_USE_CODEX_CLI_AUTH=1` (the `clodex` launcher sets this). Everything else in
the proxy remains upstream. The proxy already used Codex's own OAuth
`CLIENT_ID`, so token refresh works unchanged. Upstream's original README is
kept as [`README.upstream.md`](README.upstream.md).

## Install (Arch / AUR)

```sh
# from the AUR (once published):
yay -S clodex

# or build the local checkout:
cd packaging && makepkg -si
```

Installs `/usr/bin/clodex`, `/usr/bin/claudeep`, and `/usr/bin/clodex-proxy`.
Uninstall with `pacman -R clodex`.

## Use

### Codex

```sh
codex login            # once, if you aren't already logged into Codex
clodex                 # opens Claude Code on your Codex subscription
clodex --proxy status  # status | stop | restart | log
```

`clodex` passes its provider settings inline to Claude Code, overriding matching
user settings for that invocation without changing the shared settings file.
Concurrent invocations keep their overrides separate.

The launcher settings test uses Python 3 and local mocks, without external network access:

```sh
tests/launcher_settings.py
```

### DeepSeek

Store a DeepSeek API key once, then launch:

```sh
install -d -m 700 ~/.config/claudeep
printf '%s' "$DEEPSEEK_API_KEY" > ~/.config/claudeep/api-key
chmod 600 ~/.config/claudeep/api-key
claudeep
```

The key lookup order is `CLAUDEEP_API_KEY`, `DEEPSEEK_API_KEY`, then
`~/.config/claudeep/api-key`. Override the file location with
`CLAUDEEP_API_KEY_FILE`. DeepSeek API usage is billed separately from Codex and
Anthropic subscriptions.

## Model mapping

Both launchers keep Claude Code's native Opus/Sonnet/Haiku picker.

| Claude Code picker | `clodex` | `claudeep` |
|--------------------|----------|------------|
| Opus   | `gpt-6-sol` | `deepseek-flash` |
| Sonnet | `gpt-6.1-terra` | `deepseek-flash` |
| Haiku  | `gpt-6-luna` | `deepseek-flash` |

Every `claudeep` tier, Fable and subagents included, uses V4.1 Flash
(`deepseek-flash`), which is natively multimodal, so pasted images and
screenshots work. Set `CLAUDEEP_OPUS_MODEL=deepseek-v4-pro` (or
`CLAUDEEP_FABLE_MODEL`) to put a tier back on V4 Pro, which is text-only and
returns 400 on images.

WebSearch works under `claudeep` with no extra setup: DeepSeek runs Claude
Code's server-side search tool on its own engine.

DeepSeek performs its Claude-name mapping at the API endpoint. Neither launcher
pins the startup model by default, so the picker stays intact.

Pin an exact startup model with `CLODEX_MODEL` or `CLAUDEEP_MODEL`:

```sh
CLODEX_MODEL='gpt-6.1-terra[1m]' clodex
CLAUDEEP_MODEL='deepseek-v4-pro[1m]' claudeep
```

The picker keeps Claude tier names: select Sonnet for Terra 6.1.

The background/subagent overrides are `CLODEX_SMALL_MODEL` and
`CLAUDEEP_SMALL_MODEL`, respectively.

### Codex context window

`clodex` explicitly declares the maximum context for raw model IDs such as
`gpt-6.1-sol`, which otherwise fall back to 200000 tokens in Claude Code.
The local Codex catalog on 20261023 lists a default window of 500000 and a
maximum of 872000 for this model. This launcher selects the maximum; this is
catalog metadata, not a live capacity test.

| Launcher override | Claude Code variable | Default |
|-------------------|----------------------|---------|
| `CLODEX_MAX_CONTEXT_TOKENS` | `CLAUDE_CODE_MAX_CONTEXT_TOKENS` | `872000` |
| `CLODEX_AUTO_COMPACT_WINDOW` | `CLAUDE_CODE_AUTO_COMPACT_WINDOW` | `872000` |

Both variables are scoped to `clodex`; plain `claude` and other providers are
unaffected. Override both when using a model with a different limit. Claude
Code and Powerline reserve their compact buffers separately. Restart `clodex`
after updating the installed launcher.

## Note on terms

This reuses **your own single** ChatGPT/Codex subscription in a third-party
client — which OpenAI has publicly said it supports. Do **not** pool multiple
accounts or share credentials; that violates OpenAI's usage policy. Anthropic
is never contacted by `clodex` and the Claude binary is never altered.

## License

MIT, inherited from the upstream project. See [`LICENSE`](LICENSE).
