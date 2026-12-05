import json
import tempfile
import unittest
from pathlib import Path

from rojo_ctx.checker import check_project
from rojo_ctx.cli import main
from rojo_ctx.packer import pack_context, render_map
from rojo_ctx.project import load_project

FIXTURE_PROJECT = Path(__file__).parent / "fixtures/sample_game/default.project.json"


class RojoCtxTests(unittest.TestCase):
    def test_load_project_discovers_all_scripts(self) -> None:
        project = load_project(FIXTURE_PROJECT)
        self.assertEqual(project.name, "SampleArenaGame")
        self.assertEqual(len(project.scripts), 5)
        self.assertEqual(project.missing_paths, [])

        by_type = {s.roblox_path: s.script_type for s in project.scripts}
        self.assertEqual(by_type["ServerScriptService.Server"], "Script")
        self.assertEqual(by_type["ServerScriptService.Server.CombatService"], "ModuleScript")
        self.assertEqual(by_type["StarterPlayer.StarterPlayerScripts.Client.HudController"], "LocalScript")
        self.assertEqual(by_type["ReplicatedStorage.Shared.Config"], "ModuleScript")

    def test_render_map_contains_services_and_types(self) -> None:
        project = load_project(FIXTURE_PROJECT)
        rendered = render_map(project)
        self.assertIn("SampleArenaGame (default.project.json)", rendered)
        self.assertIn("ServerScriptService", rendered)
        self.assertIn("CombatService [ModuleScript]", rendered)
        self.assertIn("HudController [LocalScript]", rendered)

    def test_pack_context_filters_by_service(self) -> None:
        project = load_project(FIXTURE_PROJECT)
        markdown, stats = pack_context(project, services=["ReplicatedStorage"])
        self.assertEqual(stats["scripts"], 2)
        self.assertIn("ReplicatedStorage.Shared.Config", markdown)
        self.assertNotIn("HudController", markdown)
        self.assertGreater(stats["tokens"], 0)

    def test_check_strict_flags_missing_directive(self) -> None:
        project = load_project(FIXTURE_PROJECT)
        issues = check_project(project, strict_check=True)
        codes = {(i.code, i.location) for i in issues}
        self.assertIn(("NO_STRICT", "StarterPlayer.StarterPlayerScripts.Client.HudController"), codes)

    def test_check_detects_missing_path_and_unresolved_require(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src/Main.server.luau").write_text(
                "local X = require(ReplicatedStorage.GhostModule)\n",
                encoding="utf-8",
            )
            proj_file = root / "default.project.json"
            proj_file.write_text(
                json.dumps(
                    {
                        "name": "BrokenGame",
                        "tree": {
                            "$className": "DataModel",
                            "ServerScriptService": {"$path": "src"},
                            "ReplicatedStorage": {"$path": "missing_folder"},
                        },
                    }
                ),
                encoding="utf-8",
            )
            project = load_project(proj_file)
            issues = check_project(project)
            codes = {i.code for i in issues}
            self.assertIn("MISSING_PATH", codes)
            self.assertIn("UNRESOLVED_REQUIRE", codes)

    def test_cli_pack_writes_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "out.md"
            exit_code = main(
                ["pack", "--project", str(FIXTURE_PROJECT), "--output", str(out_file)]
            )
            self.assertEqual(exit_code, 0)
            self.assertTrue(out_file.exists())
            content = out_file.read_text(encoding="utf-8")
            self.assertIn("# Rojo Project Context: SampleArenaGame", content)


if __name__ == "__main__":
    unittest.main()
  
