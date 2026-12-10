import importlib.util
import json
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "build_research_dashboard_data.py"


def load_builder():
    spec = importlib.util.spec_from_file_location("research_dashboard_builder", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class ResearchDashboardDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builder = load_builder()

    def test_process_chain_is_complete_and_ordered(self):
        rows = self.builder.process_stage_rows()
        self.assertEqual([row["stage"] for row in rows], ["P0", "P1", "P2", "P3", "P4"])
        self.assertTrue(all(row["question"] and row["limitation"] for row in rows))

    def test_research_content_has_contributions(self):
        rows = self.builder.research_content_rows()
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["title"], "P0—P4可执行过程底座")
        self.assertTrue(all(row["contribution"] and row["deliverable"] for row in rows))

    def test_simulation_catalog_exposes_four_viewers(self):
        rows = self.builder.simulation_rows()
        self.assertEqual({row["id"] for row in rows}, {"mass", "process", "pde", "reference"})
        self.assertIn("运动学", next(row for row in rows if row["id"] == "mass")["kind"])
        self.assertEqual(next(row for row in rows if row["id"] == "process")["frames"], "191帧")

    def test_generated_snapshot_contains_research_queries(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "snapshot.json"
            app_data = Path(directory) / "app.json"
            app_data.write_text('{"id": "preserved-test-app"}', encoding="utf-8")
            with patch.object(self.builder, "OUTPUT_PATH", output), patch.object(
                self.builder, "APP_DATA_PATH", app_data
            ):
                self.assertEqual(self.builder.main([]), 0)
                snapshot = json.loads(output.read_text(encoding="utf-8"))
                for query_id in ("process_stages", "research_content", "simulations", "r033", "r034"):
                    self.assertIn(query_id, snapshot["queries"])
                self.assertEqual(snapshot["buildStatus"], "complete")
                mirror = json.loads(app_data.read_text(encoding="utf-8"))
                self.assertEqual(mirror["id"], "preserved-test-app")
                self.assertEqual(mirror["queries"], snapshot["queries"])
                self.assertEqual(self.builder.main(["--updating"]), 0)
                self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["buildStatus"], "updating")

    def test_tracker_exposes_benchmark_first_milestone(self):
        tasks = self.builder.read_tasks()
        self.assertEqual([row["runId"] for row in tasks],
                         [f"R{n:03d}" for n in range(1, 19)])
        self.assertTrue(all(row["runNamespace"] == "mainline-v2" for row in tasks))
        self.assertEqual(next(row for row in tasks if row["runId"] == "R012")["status"], "IN_PROGRESS")
        self.assertEqual(next(row for row in tasks if row["runId"] == "R017")["status"], "CONDITIONAL")
        self.assertEqual(tasks[10]["legacyRunIds"], ["R037"])
        milestones = self.builder.milestone_rows(tasks)
        self.assertEqual([row["milestone"] for row in milestones], ["M1", "M2", "M3"])
        self.assertEqual(milestones[-1]["status"], "PLANNED")
        self.assertEqual(self.builder.milestone_rows([]), [])

    def test_simulation_viewers_are_embedded_instead_of_downloaded(self):
        dashboard_source = (
            REPO_ROOT
            / "frontend"
            / "research-dashboard"
            / "src"
            / "content"
            / "dashboard"
            / "DashboardContent.jsx"
        ).read_text(encoding="utf-8")
        self.assertEqual(dashboard_source.count(".html?raw"), 4)
        self.assertIn("srcDoc={simulationAssets[selected.id]}", dashboard_source)
        self.assertNotIn("src={simulationAssets[selected.id]}", dashboard_source)

    def test_mass_entry_visual_prototype_is_explicitly_non_physical(self):
        viewer = (
            REPO_ROOT
            / "visualization"
            / "outputs"
            / "p0_p1_mass_entry_visual_prototype_v0.1.html"
        ).read_text(encoding="utf-8")
        self.assertIn("P0–P1运动学原型", viewer)
        self.assertIn("非双向耦合CFD", viewer)
        self.assertIn("尚未把动态床面或守恒源项写入SWE2D", viewer)


if __name__ == "__main__":
    unittest.main()
