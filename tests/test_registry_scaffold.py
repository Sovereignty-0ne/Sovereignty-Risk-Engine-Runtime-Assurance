import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
from scaffold import load_registry, scaffold, selected_modules  # noqa: E402


class RegistryScaffoldTests(unittest.TestCase):
    def test_unknown_selected_module_is_rejected(self):
        registry = {
            "defaults": [],
            "modules": {"core": {"dirs": [], "files": {}}},
        }
        with self.assertRaises(ValueError):
            selected_modules(registry, ["missing"])

    def test_core_is_always_selected(self):
        registry = {
            "defaults": [],
            "modules": {"core": {"dirs": [], "files": {}}},
        }
        self.assertEqual(selected_modules(registry, []), ["core"])

    def test_registry_requires_core(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "modules.json").write_text(
                json.dumps({"defaults": [], "modules": {}}), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                load_registry(root / "modules.json")

    def test_manifest_contains_file_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "modules.json").write_text(
                json.dumps({
                    "defaults": [],
                    "modules": {
                        "core": {"dirs": [], "files": {"README.md": "# Core"}}
                    },
                }), encoding="utf-8"
            )
            manifest = scaffold(root)
            self.assertEqual(manifest["validation"], "PASSED")
            self.assertIn("README.md", manifest["files"])
            self.assertEqual(len(manifest["files"]["README.md"]["sha512"]), 128)


if __name__ == "__main__":
    unittest.main()
