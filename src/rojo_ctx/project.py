from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

LUAU_EXTENSIONS = {".luau", ".lua"}
REQUIRE_PATTERN = re.compile(r"require\s*\(([^)]+)\)")
DIRECTIVE_PATTERN = re.compile(r"^--!(\w+)", re.MULTILINE)


@dataclass
class ScriptNode:
    """Represents a single Luau/Lua script mapped to a Roblox service path."""

    file_path: Path
    roblox_path: str
    script_type: str  # "Script", "LocalScript", "ModuleScript"
    line_count: int
    char_count: int
    directives: list[str] = field(default_factory=list)
    requires: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.roblox_path.split(".")[-1]


@dataclass
class RojoProject:
    """Parsed representation of a Rojo project and its discovered scripts."""

    name: str
    project_file: Path
    root_dir: Path
    scripts: list[ScriptNode] = field(default_factory=list)
    missing_paths: list[tuple[str, Path]] = field(default_factory=list)


def classify_script(file_path: Path) -> str:
    """Classify a Luau/Lua file by Rojo naming conventions."""
    name = file_path.name.lower()
    if name.endswith(".server.luau") or name.endswith(".server.lua"):
        return "Script"
    if name.endswith(".client.luau") or name.endswith(".client.lua"):
        return "LocalScript"
    return "ModuleScript"


def strip_script_suffix(file_path: Path) -> str:
    """Return the Roblox Instance name for a script file."""
    name = file_path.name
    for suffix in (".server.luau", ".server.lua", ".client.luau", ".client.lua", ".luau", ".lua"):
        if name.endswith(suffix):
            stem = name[: -len(suffix)]
            return stem
    return file_path.stem


def inspect_script(file_path: Path, roblox_path: str) -> ScriptNode:
    """Read a Luau file and extract metadata, directives, and require() calls."""
    content = file_path.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    directives = DIRECTIVE_PATTERN.findall(content[:512])
    requires = [match.strip() for match in REQUIRE_PATTERN.findall(content)]
    return ScriptNode(
        file_path=file_path,
        roblox_path=roblox_path,
        script_type=classify_script(file_path),
        line_count=len(lines),
        char_count=len(content),
        directives=directives,
        requires=requires,
    )


def _scan_filesystem_node(
    fs_path: Path,
    roblox_prefix: str,
    project: RojoProject,
) -> None:
    """Recursively collect Luau/Lua files from a directory or single file."""
    if not fs_path.exists():
        project.missing_paths.append((roblox_prefix, fs_path))
        return

    if fs_path.is_file():
        if fs_path.suffix.lower() in LUAU_EXTENSIONS:
            instance_name = strip_script_suffix(fs_path)
            r_path = f"{roblox_prefix}.{instance_name}" if roblox_prefix else instance_name
            project.scripts.append(inspect_script(fs_path, r_path))
        return

    for entry in sorted(fs_path.iterdir(), key=lambda p: (p.is_file(), p.name.lower())):
        if entry.name.startswith("."):
            continue
        if entry.is_dir():
            next_prefix = f"{roblox_prefix}.{entry.name}" if roblox_prefix else entry.name
            _scan_filesystem_node(entry, next_prefix, project)
        elif entry.is_file() and entry.suffix.lower() in LUAU_EXTENSIONS:
            stem = strip_script_suffix(entry)
            if stem == "init":
                r_path = roblox_prefix or "init"
            else:
                r_path = f"{roblox_prefix}.{stem}" if roblox_prefix else stem
            project.scripts.append(inspect_script(entry, r_path))


def _walk_tree(node: dict[str, Any], roblox_prefix: str, project: RojoProject) -> None:
    """Recursively walk a Rojo project tree object."""
    raw_path = node.get("$path")
    if isinstance(raw_path, str):
        resolved = (project.root_dir / raw_path).resolve()
        _scan_filesystem_node(resolved, roblox_prefix, project)

    for key, value in node.items():
        if key.startswith("$"):
            continue
        if isinstance(value, dict):
            next_prefix = f"{roblox_prefix}.{key}" if roblox_prefix else key
            _walk_tree(value, next_prefix, project)


def load_project(project_file: Path) -> RojoProject:
    """Load and parse a Rojo default.project.json file."""
    resolved_file = project_file.resolve()
    if not resolved_file.exists():
        raise FileNotFoundError(f"Rojo project file not found: {resolved_file}")

    data = json.loads(resolved_file.read_text(encoding="utf-8"))
    name = data.get("name", resolved_file.parent.name)
    tree = data.get("tree", {})
    if not isinstance(tree, dict):
        raise ValueError("Invalid Rojo project: 'tree' must be a JSON object")

    project = RojoProject(
        name=str(name),
        project_file=resolved_file,
        root_dir=resolved_file.parent,
    )
    _walk_tree(tree, "", project)
    return project
  
