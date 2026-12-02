import tempfile
import unittest
from pathlib import Path
from autotopic.configuration import ConfigStore
from autotopic.control import Mode

class ConfigurationTests(unittest.TestCase):
    def test_defaults_persistence_and_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'state.sqlite'
            configs = ConfigStore(db)
            self.assertEqual(configs.get().mode, Mode.FREE_ONLY)
            value = {'mode':'OFFLINE_LOCAL', 'compute':'CPU', 'max_external_inr':0}
            configs.save(value)
            self.assertEqual(ConfigStore(db).get().mode, Mode.OFFLINE_LOCAL)
            for invalid in ({**value, 'max_external_inr':1}, {**value, 'mode':'PAID'}, {**value, 'extra':1}):
                with self.assertRaises(ValueError):
                    configs.save(invalid)
            self.assertEqual(ConfigStore(db).get().mode, Mode.OFFLINE_LOCAL)
