import tempfile
import unittest
from pathlib import Path
from autotopic.control import Mode, Settings, Store, authorize_provider, resources
from autotopic.review import create_manifest

class ControlTests(unittest.TestCase):
    def test_policy_denies_external(self):
        for mode in Mode:
            policy = Settings(mode=mode)
            policy.authorize("local_compute")
            with self.assertRaises(PermissionError):
                policy.authorize("network")
        with self.assertRaises(ValueError):
            Settings(max_external_inr=1)

    def test_provider_registry_is_default_deny(self):
        self.assertFalse(authorize_provider(Settings(), "local")["external"])
        for name in ("unknown", "huggingface", ""):
            with self.assertRaises(PermissionError):
                authorize_provider(Settings(), name)
        with self.assertRaises(TypeError):
            authorize_provider(None, "local")
        for value in (False, 0.0, "0", 1):
            with self.assertRaises(ValueError):
                Settings(max_external_inr=value)
        self.assertEqual(resources()["selected_compute"], "CPU")

    def test_state_persists_and_prevents_invalid_or_stale_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.sqlite"
            store = Store(path)
            ident = store.create({"objective": "sort waste", "intended_use": "human review", "task": "image_classification"})
            with self.assertRaises(ValueError):
                store.transition(ident, "SUCCEEDED", 0)
            store.transition(ident, "READY", 0)
            with self.assertRaises(ValueError):
                store.transition(ident, "CANCELLED", 0)
            restarted = Store(path)
            self.assertEqual(restarted.get(ident)["state"], "READY")
            restarted.transition(ident, "CANCELLED", 1)
            self.assertEqual(len(restarted.get(ident)["events"]), 3)

    def test_manifest_requires_rights_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            root.mkdir()
            output = Path(tmp) / "manifest.json"
            with self.assertRaises(ValueError):
                create_manifest(root, output, "local", "unknown")
            with self.assertRaises(ValueError):
                create_manifest(root, root / "manifest.json", "local", "owned")
            create_manifest(root, output, "local", "owned")
            with self.assertRaises(FileExistsError):
                create_manifest(root, output, "local", "owned")

if __name__ == "__main__":
    unittest.main()
