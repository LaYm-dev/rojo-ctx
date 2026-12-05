from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rojo_ctx import __version__
from rojo_ctx.checker import check_project
from rojo_ctx.packer import pack_context, render_map
from rojo_ctx.project import load_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rojo-ctx",
        description="Map, validate, and pack Roblox Rojo & Luau projects for AI workflows.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    map_p = subparsers.add_parser("map", help="Print the Roblox service and script tree")
    map_p.add_argument(
        "--project",
        type=Path,
        default=Path("default.project.json"),
        help="Path to default.project.json",
    )
    map_p.add_argument(
        "--services",
        nargs="*",
        help="Optional list of top-level services to include",
    )

    chk_p = subparsers.add_parser("check", help="Validate Rojo paths and Luau scripts")
    chk_p.add_argument(
        "--project",
        type=Path,
        default=Path("default.project.json"),
        help="Path to default.project.json",
    )
    chk_p.add_argument(
        "--strict-check",
        action="store_true",
        help="Warn when scripts do not declare --!strict",
    )
    chk_p.add_argument(
        "--max-lines",
        type=int,
        default=400,
        help="Warn when a script exceeds this many lines (0 to disable)",
    )

    pack_p = subparsers.add_parser("pack", help="Export project scripts into Markdown context")
    pack_p.add_argument(
        "--project",
        type=Path,
        default=Path("default.project.json"),
        help="Path to default.project.json",
    )
    pack_p.add_argument(
        "--services",
        nargs="*",
        help="Optional list of top-level services to include",
    )
    pack_p.add_argument(
        "--output",
        type=Path,
        default=Path("context.md"),
        help="Output Markdown file path",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        project = load_project(args.project)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.command == "map":
        print(render_map(project, args.services))
        return 0

    if args.command == "check":
        issues = check_project(
            project,
            strict_check=args.strict_check,
            max_lines=args.max_lines,
        )
        if not issues:
            print(f"OK: {len(project.scripts)} script(s) checked, no issues found.")
            return 0
        for issue in issues:
            print(f"[{issue.severity}] {issue.code} ({issue.location}): {issue.message}")
        has_errors = any(i.severity == "ERROR" for i in issues)
        return 1 if has_errors else 0

    if args.command == "pack":
        markdown, stats = pack_context(project, args.services)
        args.output.write_text(markdown, encoding="utf-8")
        print(
            f"Packed {stats['scripts']} script(s) ({stats['lines']} lines, ~{stats['tokens']} tokens) -> {args.output}"
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
  
