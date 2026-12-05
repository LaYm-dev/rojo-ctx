from __future__ import annotations

from dataclasses import dataclass
from rojo_ctx.project import RojoProject


@dataclass
class CheckIssue:
    """Represents a single validation finding in a Rojo project."""

    severity: str  # "ERROR" | "WARN"
    code: str
    message: str
    location: str


def check_project(
    project: RojoProject,
    *,
    strict_check: bool = False,
    max_lines: int = 400,
) -> list[CheckIssue]:
    """Run static checks against a parsed RojoProject."""
    issues: list[CheckIssue] = []

    for roblox_path, fs_path in project.missing_paths:
        issues.append(
            CheckIssue(
                severity="ERROR",
                code="MISSING_PATH",
                message=f"Configured $path does not exist: {fs_path}",
                location=roblox_path or "(root)",
            )
        )

    known_modules = {
        s.name for s in project.scripts if s.script_type == "ModuleScript"
    }

    for script in project.scripts:
        if strict_check and "strict" not in script.directives:
            issues.append(
                CheckIssue(
                    severity="WARN",
                    code="NO_STRICT",
                    message="Missing '--!strict' directive at top of script",
                    location=script.roblox_path,
                )
            )

        if max_lines > 0 and script.line_count > max_lines:
            issues.append(
                CheckIssue(
                    severity="WARN",
                    code="LARGE_SCRIPT",
                    message=f"Script has {script.line_count} lines (limit: {max_lines})",
                    location=script.roblox_path,
                )
            )

        for req in script.requires:
            tail = req.split(".")[-1].strip().strip("'").strip('"')
            if tail and tail.isidentifier() and tail not in known_modules and tail not in {"script", "Parent"}:
                issues.append(
                    CheckIssue(
                        severity="WARN",
                        code="UNRESOLVED_REQUIRE",
                        message=f"require({req}) target '{tail}' not found among project ModuleScripts",
                        location=script.roblox_path,
                    )
                )

    return issues
  
