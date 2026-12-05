from __future__ import annotations

from typing import Iterable
from rojo_ctx.project import RojoProject, ScriptNode


def filter_scripts(
    scripts: list[ScriptNode],
    services: Iterable[str] | None = None,
) -> list[ScriptNode]:
    """Filter scripts by top-level Roblox service names if provided."""
    if not services:
        return list(scripts)
    wanted = {s.strip().lower() for s in services if s.strip()}
    return [
        node
        for node in scripts
        if node.roblox_path.split(".")[0].lower() in wanted
    ]


def render_map(project: RojoProject, services: Iterable[str] | None = None) -> str:
    """Render a human-readable tree of Roblox services and scripts."""
    selected = filter_scripts(project.scripts, services)
    lines = [f"{project.name} ({project.project_file.name})"]

    if not selected:
        lines.append("└── (no scripts found)")
        return "\n".join(lines)

    grouped: dict[str, list[ScriptNode]] = {}
    for node in selected:
        service = node.roblox_path.split(".")[0]
        grouped.setdefault(service, []).append(node)

    service_names = list(grouped.keys())
    for s_idx, service in enumerate(service_names):
        is_last_service = s_idx == len(service_names) - 1
        s_branch = "└──" if is_last_service else "├──"
        s_pad = "    " if is_last_service else "│   "
        lines.append(f"{s_branch} {service}")

        nodes = grouped[service]
        for n_idx, node in enumerate(nodes):
            is_last_node = n_idx == len(nodes) - 1
            n_branch = "└──" if is_last_node else "├──"
            rel_parts = node.roblox_path.split(".")[1:]
            display_name = ".".join(rel_parts) if rel_parts else node.name
            lines.append(
                f"{s_pad}{n_branch} {display_name} [{node.script_type}] ({node.line_count} lines)"
            )

    return "\n".join(lines)


def pack_context(
    project: RojoProject,
    services: Iterable[str] | None = None,
) -> tuple[str, dict[str, int]]:
    """Bundle selected scripts into a Markdown document for LLM context."""
    selected = filter_scripts(project.scripts, services)
    total_lines = sum(s.line_count for s in selected)
    total_chars = sum(s.char_count for s in selected)
    approx_tokens = max(1, total_chars // 4) if total_chars > 0 else 0

    parts: list[str] = [
        f"# Rojo Project Context: {project.name}",
        "",
        f"- **Scripts:** {len(selected)}",
        f"- **Total lines:** {total_lines}",
        f"- **Approx. tokens:** ~{approx_tokens}",
        "",
        "## Service Map",
        "",
        "```text",
        render_map(project, services),
        "```",
        "",
        "## Scripts",
        "",
    ]

    for node in selected:
        rel_file = node.file_path.relative_to(project.root_dir)
        content = node.file_path.read_text(encoding="utf-8", errors="replace").rstrip()
        parts.extend(
            [
                f"### `{node.roblox_path}` ({node.script_type})",
                f"_Source: `{rel_file.as_posix()}` · {node.line_count} lines_",
                "",
                "```lua",
                content,
                "```",
                "",
            ]
        )

    stats = {
        "scripts": len(selected),
        "lines": total_lines,
        "tokens": approx_tokens,
    }
    return "\n".join(parts), stats
  
