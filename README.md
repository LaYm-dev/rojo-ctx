# rojo-ctx

A zero-dependency CLI utility for **Roblox** and **Rojo** developers. It maps `default.project.json` service hierarchies, catches common Luau project issues, and packs selected services into clean Markdown context for AI coding assistants like Claude.

## Why?

Generic repository packers treat a Roblox codebase as flat files. In Rojo projects, execution context matters: whether a file is a `Script`, `LocalScript`, or `ModuleScript` and which Roblox service (`ServerScriptService`, `ReplicatedStorage`, `StarterPlayerScripts`) it lives under determines how the code actually runs.

`rojo-ctx` understands `default.project.json` so you can inspect your game architecture, validate paths, and export focused context without manual copy-pasting.

## Features

- **`map`** — Prints the Roblox service tree mapped from `default.project.json` with script types (`Server`, `Client`, `Module`) and line counts.
- **`check`** — Validates `$path` entries in `default.project.json`, flags missing `--!strict` type-checking headers, detects oversized scripts, and checks `require()` references.
- **`pack`** — Bundles all or selected services into a structured `context.md` file with service paths and an approximate token count.

## Installation

Requires Python 3.10+.

```bash
git clone [https://github.com/LaYm-dev/rojo-ctx.git](https://github.com/LaYm-dev/rojo-ctx.git)
cd rojo-ctx
pip install -e .
```

Or run directly without installing:

```bash
PYTHONPATH=src python3 -m rojo_ctx --help
```

## Usage

### 1. Map your Rojo project

```bash
rojo-ctx map --project ./default.project.json
```

Example output:

```text
GameProject (default.project.json)
├── ReplicatedStorage
│   ├── Config [ModuleScript] (18 lines)
│   └── Utils [ModuleScript] (42 lines)
├── ServerScriptService
│   ├── init [Script] (26 lines)
│   └── CombatService [ModuleScript] (115 lines)
└── StarterPlayer
    └── StarterPlayerScripts
        └── HudController [LocalScript] (64 lines)
```

### 2. Check for common issues

```bash
rojo-ctx check --project ./default.project.json --strict-check --max-lines 400
```

### 3. Pack context for Claude

Pack the entire project or limit to specific services:

```bash
rojo-ctx pack --services ServerScriptService ReplicatedStorage --output context.md
```

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Roadmap to v1.0

- [ ] Full `require()` dependency graph and cycle detection
- [ ] `.rbxlx` (XML place file) script extraction for non-Rojo projects
- [ ] MCP (Model Context Protocol) server mode for direct Claude Code integration
- [ ] Configurable ignore rules (`.rojoctxignore`)

## License

MIT
