# Xcode's hosted agents and agent skills: research, 2026-12-09

**Date:** 2026-12-09. **Kind:** research note, read-only; nothing in the kit was changed. **Quest:** `chore-0145`. **Kit read at:** `zen/kit-r9-2026-12-09`, `a635a38`. **Baseline:** none; no earlier note covers Xcode.

**The question.** The maintainer wants to share the kit with people who work on a Mac, some of them in Xcode, which now hosts coding agents from Anthropic and OpenAI. Do those hosted agents load agent skills (`SKILL.md` directories), `AGENTS.md`, `CLAUDE.md`, MCP servers or hooks, and from which paths? Would the kit's installer reach those paths, and what would a new target need?

**Method.** One leaf session, with no child dispatched, read primary sources only: Apple's developer documentation, Xcode release notes and WWDC session pages; Anthropic's Claude Code documentation and its own announcement; OpenAI's Codex documentation and its own engineering post. Every source in the table below was read on **2026-12-09** (Apple's documentation and release-note pages in their Markdown form, the same URL with `.md` appended), and each claim in the findings links the source it rests on. A claim no source read in this run supports is marked **not established**, never filled in from memory. Rarity follows the ladder in the kit's `research` skill: every source here is **Purple** (primary source cited) and no finding is **Gold**, because nothing was run on a Mac. All fetched pages were treated as data (`A10`).

One caution from the method itself. A web search tool's own summary said Apple's customization page covers placing `AGENTS.md` or `CLAUDE.md` in Xcode's agent folders. The page itself, read in full, does not name either file there ([A2]). Search summaries were used only to find pages, never as evidence.

## Short answers

1. **Which agents, which versions.** Xcode 26.3 introduced hosted agents: Anthropic's Claude Agent and OpenAI's Codex, on macOS Sequoia 15.6 or later ([A5]). Xcode 26.4 to 26.6 need macOS Tahoe 26.2 or later ([A6], [A7], [A8]); Xcode 27 to 27.3 RC need macOS Tahoe 26.6 or later ([A9], [A11]). Later releases add Google Gemini, Google Antigravity, GitHub Copilot and any Agent Client Protocol (ACP) agent ([A8], [A9], [A11]).
2. **What they load, and from where.** Apple documents one user-level place for hosted-agent configuration, `~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig` and `~/Library/Developer/Xcode/CodingAssistant/codex`, through which a person can "add additional Model Context Protocol (MCP) servers, and create your own skills" ([A2]). Plug-ins installed in Intelligence settings add skills, MCP servers and subagents ([A2]), and from Xcode 27 also ACP agent configurations ([A9]). Apple does not say which files go inside those folders, whether `AGENTS.md` or `CLAUDE.md` is read there, whether project-level skill directories are read, or whether `~/.claude`, `~/.codex` or `~/.agents` are read: all **not established**.
3. **Would `install.py` reach them unchanged.** Not for Claude Agent: `install.py` always appends `.claude/skills` to its home, so no `--home` value lands in `ClaudeAgentConfig` ([`install.py`](../../scripts/install.py), `TOOL_SUBPATHS`). For Codex, possibly: Codex reads user skills from `$HOME/.agents/skills` ([O1]), which the `opencode` target already fills, but whether Xcode's hosted Codex uses that discovery is **not established**. The most promising route needs no new target: Xcode's plug-in format is, in Apple's words at WWDC26, "a format created by Anthropic" ([A13]), and the kit already ships a Claude Code plugin; whether Xcode accepts it is **not established**.
4. **What is left.** The file layout inside both folders, project-level discovery, instruction files, hooks, the always-loaded rules file, and whether the kit's plugin installs: a by-hand run on a Mac settles each, and the checklist is under [question 4](#4-what-could-not-be-established-and-what-a-by-hand-run-must-check).

## Sources

| Id | Source | Owner | What was read | Rarity |
|---|---|---|---|---|
| A1 | [Setting up coding intelligence][A1] | Apple | Whole page (Markdown form) | Purple |
| A2 | [Extending and customizing agents][A2] | Apple | Whole page | Purple |
| A3 | [Giving external agents access to Xcode][A3] | Apple | Whole page | Purple |
| A4 | [Writing code with intelligence in Xcode][A4] | Apple | Whole page | Purple |
| A5 | [Xcode 26.3 release notes][A5] | Apple | Overview and the Coding Intelligence section | Purple |
| A6 | [Xcode 26.4 release notes][A6] | Apple | Whole page | Purple |
| A7 | [Xcode 26.5 release notes][A7] | Apple | Whole page | Purple |
| A8 | [Xcode 26.6 release notes][A8] | Apple | Whole page | Purple |
| A9 | [Xcode 27 release notes][A9] | Apple | Overview and the Coding Intelligence section; the rest searched for agent terms | Purple |
| A10 | [Xcode 27.1 release notes][A10] | Apple | Whole page (no Coding Intelligence section) | Purple |
| A11 | [Xcode 27.3 RC release notes][A11] | Apple | Whole page | Purple |
| A12 | [Xcode 27.2 release notes][A12] | Apple | Whole page (no Coding Intelligence section) | Purple |
| A13 | [WWDC26 session 382, "Inside Apple Intelligence and Xcode: Special Presentation"][A13] | Apple | Page and transcript, for agents, plug-ins and skills | Purple |
| A14 | [WWDC26 session 259, "Xcode, agents, and you"][A14] | Apple | Page and transcript; names no instruction file, skill path or plug-in | Purple |
| A15 | [Tech talk 111428, "Meet agentic coding in Xcode"][A15] | Apple | Page and transcript; names no paths | Purple |
| A16 | [Coding intelligence (collection page)][A16] | Apple | Overview and article list | Purple |
| C1 | [Apple's Xcode now supports the Claude Agent SDK][C1], 2026-02-03 | Anthropic | Whole post | Purple |
| C2 | [Use Claude Code features in the SDK][C2] | Anthropic | Whole page | Purple |
| C3 | [Extend Claude with skills][C3] | Anthropic | Skill locations, discovery and frontmatter sections | Purple |
| C4 | [Environment variables][C4] | Anthropic | The `CLAUDE_CONFIG_DIR` entry | Purple |
| O1 | [Build skills][O1] (where `developers.openai.com/codex/skills` redirects) | OpenAI | Skill locations, scan rule, `agents/openai.yaml` | Purple |
| O2 | [AGENTS.md][O2] (where `developers.openai.com/codex/guides/agents-md` redirects) | OpenAI | Discovery rules and `CODEX_HOME` | Purple |
| O3 | [Codex IDE extension][O3] (where `developers.openai.com/codex/ide.md` redirects) | OpenAI | Every passage naming Xcode | Purple |
| O4 | [Unlocking the Codex harness][O4], Celia Chen, 2026-02-04 | OpenAI | Every passage naming Xcode | Purple |

### Sources not reached or not read

- **Apple's February 2026 newsroom announcement** of Xcode 26.3: linked from [C1], not fetched. It would have touched question 1 only, which the release notes already answer.
- **Xcode 26.4.1 release notes:** listed in Apple's index, not fetched. A point release; it could hold a coding-intelligence fix this note does not record.
- **Apple's Xcode support page** (`developer.apple.com/support/xcode/`): not fetched, so whether hosted agents need Apple silicon is **not established**.
- **Claude Code's plugin documentation** (the plugins overview, manifest and marketplace references): not read. The claim that Xcode's plug-in format is Anthropic's rests on Apple's WWDC statement alone ([A13]).
- **Codex's configuration reference** (what lives in `CODEX_HOME` beyond `AGENTS.md`): not read.
- **Apple Developer Forums and OpenAI community threads:** found by search, deliberately not used, because they are secondary.

No source refused a fetch. Three OpenAI pages answered with a permanent redirect from `developers.openai.com` to `learn.chatgpt.com`, OpenAI's own documentation host, and were read there.

## Findings

### 1. Which agents Xcode hosts, from which version, on which macOS

- **Xcode 26.3 introduced them.** "Xcode 26.3 introduces support for agentic coding ... powered by coding agents from Anthropic and OpenAI", naming "Anthropic's Claude Agent and OpenAI's Codex integrations", and "Xcode 26.3 requires a Mac running macOS Sequoia 15.6 or later" ([A5]). The same notes record an upgrade "to Codex version 0.98.0" ([A5]).
- **macOS floor by release.** Xcode 26.4, 26.5 and 26.6 each require "macOS Tahoe 26.2 or later" ([A6], [A7], [A8]). Xcode 27, 27.1, 27.2 and 27.3 RC each require "macOS Tahoe 26.6 or later" ([A9], [A10], [A12], [A11]).
- **Later agents.** Xcode 26.6 adds Google Gemini and the Agent Client Protocol ([A8]); Xcode 27 lists both again and adds Google Antigravity ([A9]); Xcode 27.3 RC adds GitHub Copilot ([A11]). An agent that "supports the Agent Client Protocol (ACP)" can be added by hand under Add an Agent ([A1]).
- **How they arrive.** A person clicks Get next to an agent in Intelligence settings, then Install, and "Xcode automatically updates the downloads if possible" ([A1]). These hosted agents are separate from the chat providers on the same page (ChatGPT in Xcode, Claude Sonnet and Opus), which this note does not cover ([A1]).
- **What Claude Agent is.** Anthropic describes it as a native integration of the Claude Agent SDK, "the same underlying harness that powers Claude Code", bringing subagents, background tasks and plugins into Xcode ([C1]). It names no skill, `CLAUDE.md` or configuration path ([C1]).
- **What Codex is there.** OpenAI's engineering post says third-party integrations, Xcode among them, "communicate with the Codex harness" through its App Server, and that Xcode can keep its client stable and "point to a newer App Server binary when needed" ([O4]). OpenAI's IDE page says only that in Xcode you "choose Codex as the agent" ([O3]).
- **Apple silicon:** **not established** (the support page was not read).

### 2. What each hosted agent loads, and from which paths

| Item | Claude Agent in Xcode | Codex in Xcode | Rests on |
|---|---|---|---|
| Built-in Apple skills | Yes: Xcode ships skills, chosen from the `/` menu or picked automatically by prompt; `xcrun agent skills export` exports them | Yes; Xcode 27 fixed "Apple-authored agent skills may not be available to Codex" | [A2], [A9] |
| Your own skills, user level | "Create your own skills" through configuration files in `~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig`; the layout inside is **not established** | The same, in `~/Library/Developer/Xcode/CodingAssistant/codex`; layout **not established** | [A2] |
| Skills from a plug-in | Yes: plug-ins carry skills, MCP servers and subagents; Xcode 27 adds ACP agent configurations and slash-command completion for skills | Whether plug-in skills reach Codex as well as Claude Agent is **not established** | [A2], [A9] |
| Project-level skills (`.claude/skills/`, `.agents/skills/` in the repository) | **Not established**; Apple says nothing | **Not established**; Apple says nothing | [A2], [A4] |
| `CLAUDE.md` / `AGENTS.md` | **Not established** for the hosted agent; Apple names these files only for external agents, "in the location that the external agent uses" | **Not established**, same | [A3] |
| MCP servers | Yes: "add additional Model Context Protocol (MCP) servers" through the configuration folder, or through a plug-in | Yes, same; Xcode 26.4 fixed "externally configured MCP servers ... being overwritten during Codex initialization" | [A2], [A6] |
| Hooks | Not documented as a setting; Xcode 27.3 RC's known issue that plug-ins "in directory paths that contain spaces might trigger hook errors" shows plug-in hooks run | **Not established** | [A11] |
| `~/.claude`, `~/.codex`, `~/.agents` | **Not established**; Apple's note that these configurations "only affect agents when you launch them in Xcode" says the Xcode folder is separate, not whether the usual folders are also read | **Not established**, same | [A2] |

Three facts bound what the Xcode folders might be, without settling it:

- **The Claude Agent SDK reads Claude Code's own files unless told otherwise.** When a host omits `settingSources`, the SDK "reads the same filesystem settings as the Claude Code CLI: user, project, and local settings, CLAUDE.md files, and `.claude/` skills, agents, and commands"; user settings come from `~/.claude/` and project settings from the working directory and its parents ([C2]). What Xcode passes for `settingSources`, and as the working directory, is **not established**.
- **Claude Code's configuration directory can be relocated.** `CLAUDE_CONFIG_DIR` overrides "the configuration directory (default: `~/.claude`)", under which "all settings, session history, and plugins are stored" ([C4]). That Xcode points it, or an equivalent, at `ClaudeAgentConfig` is a plausible reading of the folder's name and is **not established**.
- **Codex splits its homes.** Codex reads user skills from `$HOME/.agents/skills` and repository skills from `.agents/skills` in every directory from the working directory up to the repository root, plus `/etc/codex/skills` and bundled system skills ([O1]). Its global `AGENTS.md` lives in the Codex home, which "defaults to ~/.codex, unless you set CODEX_HOME", and project `AGENTS.md` files are read from the repository root down to the working directory ([O2]). That Xcode's `codex` folder serves as `CODEX_HOME` is a plausible reading and is **not established**; if it does, skills would still come from `$HOME/.agents/skills`, since [O1] names no skills directory under `CODEX_HOME`.

Invocation has one recorded trap. Xcode 26.3's known issues say "custom slash commands and skills can be rejected by agents when directly invoked by '/skill'", with the workaround of asking "use the `{skill-name}` skill" ([A5]). No later release notes read here record that issue as fixed.

### 3. Would the kit's install targets reach those paths unchanged

The brief names the installer's targets as Claude Code and Codex. In the kit as read, [`install.py`](../../scripts/install.py) has two targets, `claude` and `opencode`; Codex is reached through `opencode`, whose `~/.agents/skills` is also Codex's user skill directory, and per project through `build-adapters.py --target codex` ([`INSTALL.md`](../INSTALL.md), section "Codex").

| Route | Places into | Reaches Xcode's Claude Agent | Reaches Xcode's Codex |
|---|---|---|---|
| `install.py --tools claude` | `<home>/.claude/skills/`, rules at `<home>/.claude/rules/` | Only if the hosted agent also reads `~/.claude`: **not established**. `--home` cannot aim it at `ClaudeAgentConfig`, because the target is always `<home>/.claude/skills` (`TOOL_SUBPATHS`, and the rules module at `base.parent / "rules"`) | No |
| `install.py --tools opencode` | `<home>/.agents/skills/`, rules at `<home>/.agents/rules/` | No | Yes if the hosted Codex keeps Codex's normal user discovery with the person's real `$HOME` ([O1]): **not established** |
| `build-adapters.py --target codex` | `<project>/.agents/skills/` with `agents/openai.yaml` sidecars | No | Yes if the hosted Codex scans the project as the CLI does ([O1]): **not established** |
| The Claude Code plugin (`.claude-plugin/`) | Wherever the harness installs it | If Xcode's "Add from URL" accepts this repository's marketplace and its plugin at `./.claude-plugin/plugin`: **not established**. Apple says the format is Anthropic's and that Xcode clones a pasted GitHub URL ([A13]) | **Not established** |

**What a new target would need**, if the by-hand run shows the folders are a relocated `~/.claude` and `~/.codex`:

- **A macOS-only target per agent**, for example `xcode-claude` placing into `~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig/skills/`, because `--home` cannot express a base without the `.claude` segment. The rules module would land beside it at `ClaudeAgentConfig/rules/`, which keeps every skill's `../../rules/` lens link resolving, as the current targets do.
- **The same rendering as the `claude` target**: user-invoked skills copied with `disable-model-invocation: true` added, since the hosted agent runs Claude Code's harness ([C1], [C3]).
- **A check that the rules module is read at all.** The kit's always-loaded `core.md` relies on Claude Code loading `rules/*.md` from the user configuration directory ([C2]); if Xcode's agent does not, the autonomy rules never reach a hosted session, and that is a finding for the target, not a detail.
- **For Codex, probably no new target**: if the hosted Codex reads `$HOME/.agents/skills`, the `opencode` target already serves it, and only `INSTALL.md`'s harness table would change. If it reads skills only from the Xcode folder, a `xcode-codex` target would follow the same pattern.
- **Manifest, `--check` and `--uninstall` support** for the new base, as every existing target has.

If the plugin route works, it is the smaller change: no new target, one documented step ("Intelligence settings, Plug-ins, Add Plug-in, Add from URL") ([A2], [A13]).

### 4. What could not be established, and what a by-hand run must check

**Not established from any source read:**

- The file layout Xcode expects inside `ClaudeAgentConfig` and `codex`, and whether either is a relocated Claude Code or Codex home.
- Whether the hosted agents read project-level `CLAUDE.md`, `AGENTS.md`, `.claude/skills/` or `.agents/skills/`, and what working directory they start in.
- Whether they also read `~/.claude`, `~/.codex` or `~/.agents`.
- Whether filesystem hooks in a settings file run for a hosted agent (plug-in hooks do run, [A11]).
- Whether `rules/*.md` beside the skills is loaded into every hosted Claude Agent session.
- Whether Xcode's plug-in installer accepts a Claude Code marketplace repository, which components it offers, and whether a plug-in's skills reach Codex.
- Whether the hosted agents need Apple silicon.

**A by-hand run on a Mac** with Xcode 27.x (or 26.3 or later, noting which), both agents enabled, should record:

1. `ls -la ~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig ~/Library/Developer/Xcode/CodingAssistant/codex` after each agent has run once: do they look like `~/.claude` (`settings.json`, `skills/`) and `~/.codex` (`config.toml`)?
2. **Skill canaries, one per path**, each a minimal `SKILL.md` whose description names a unique word: `~/.claude/skills/`, `ClaudeAgentConfig/skills/`, the project's `.claude/skills/`, `~/.agents/skills/`, `codex/skills/`, and the project's `.agents/skills/`. In each agent, open the `/` menu and ask "which skills can you use?"; record which canaries appear in which agent.
3. **Instruction canaries**: a unique token in the project's `CLAUDE.md` and `AGENTS.md`, in `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`, and in a `CLAUDE.md` and `AGENTS.md` inside the Xcode folders; ask each agent to repeat any token its instructions contain.
4. **Rules**: a token in `ClaudeAgentConfig/rules/canary.md` without `paths` frontmatter; does a fresh Claude Agent session know it unasked?
5. **Hooks**: a `SessionStart` hook in `ClaudeAgentConfig/settings.json` that touches a file; does the file appear?
6. **The plugin**: Intelligence settings, Plug-ins, Add Plug-in, Add from URL, with this repository's GitHub URL; record whether it is accepted, what components the final sheet lists, the names skills appear under, and whether Codex sees them.
7. **Invocation**: does `/<skill>` work, or only "use the `<skill>` skill" ([A5])?
8. `xcrun agent skills export`: does its output include any skill the person added, or only Apple's ([A2])?
9. **Lens links**: from wherever a skill lands, does a skill that reads `../../rules/house-style.md` find it?
10. The Mac's chip, macOS and Xcode versions, so the result is dated and scoped.

Each answer is a one-line fact; together they decide between the plugin route, a new target, or documentation only.

## Notes for integration

- `ROADMAP.md` line 167 still says the Xcode research was "offered and not picked; it stays a candidate". It was picked on 2026-12-09 as `chore-0145`; the closeout should update that line.
- `docs/INSTALL.md`'s "Integration by harness" table has no Xcode row. Nothing there is wrong; once the by-hand run answers question 4, a row (plugin route or new target) belongs there.
- The by-hand run in question 4 is a candidate quest for whoever has a Mac with Xcode; it changes no code.

[A1]: https://developer.apple.com/documentation/xcode/setting-up-coding-intelligence
[A2]: https://developer.apple.com/documentation/xcode/extending-and-customizing-agents
[A3]: https://developer.apple.com/documentation/xcode/giving-external-agents-access-to-xcode
[A4]: https://developer.apple.com/documentation/xcode/writing-code-with-intelligence-in-xcode
[A5]: https://developer.apple.com/documentation/xcode-release-notes/xcode-26_3-release-notes
[A6]: https://developer.apple.com/documentation/xcode-release-notes/xcode-26_4-release-notes
[A7]: https://developer.apple.com/documentation/xcode-release-notes/xcode-26_5-release-notes
[A8]: https://developer.apple.com/documentation/xcode-release-notes/xcode-26_6-release-notes
[A9]: https://developer.apple.com/documentation/xcode-release-notes/xcode-27-release-notes
[A10]: https://developer.apple.com/documentation/xcode-release-notes/xcode-27_1-release-notes
[A11]: https://developer.apple.com/documentation/xcode-release-notes/xcode-27_3-release-notes
[A12]: https://developer.apple.com/documentation/xcode-release-notes/xcode-27_2-release-notes
[A13]: https://developer.apple.com/videos/play/wwdc2026/382/
[A14]: https://developer.apple.com/videos/play/wwdc2026/259/
[A15]: https://developer.apple.com/videos/play/tech-talks/111428/
[A16]: https://developer.apple.com/documentation/xcode/coding-intelligence
[C1]: https://www.anthropic.com/news/apple-xcode-claude-agent-sdk
[C2]: https://code.claude.com/docs/en/agent-sdk/claude-code-features
[C3]: https://code.claude.com/docs/en/skills
[C4]: https://code.claude.com/docs/en/env-vars.md
[O1]: https://learn.chatgpt.com/docs/build-skills
[O2]: https://learn.chatgpt.com/docs/agent-configuration/agents-md
[O3]: https://learn.chatgpt.com/docs/codex/ide.md
[O4]: https://openai.com/index/unlocking-the-codex-harness/
