import tempfile
import unittest
from pathlib import Path
from autotopic.control import Store
from autotopic.plans import PlanStore, validate_plan

class PlanTests(unittest.TestCase):
    def test_validate_and_persist_across_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'state.sqlite'
            store = Store(path)
            ident = store.create({'objective':'sort', 'intended_use':'review', 'task':'image_classification'})
            plan = {'steps':['inspect', 'train'], 'max_attempts':2}
            PlanStore(path).save(ident, plan)
            self.assertEqual(PlanStore(path).get(ident), plan)
            self.assertEqual(Store(path).get(ident)['events'][-1]['event'], 'PLAN_CREATED')
            with self.assertRaises(ValueError):
                PlanStore(path).save(ident, plan)
            Store(path).transition(ident, 'CANCELLED', 0)
            self.assertEqual(Store(path).get(ident)['state'], 'CANCELLED')

    def test_invalid_plans_are_rejected(self):
        for plan in ({'steps':['shell'], 'max_attempts':1}, {'steps':['train','train'], 'max_attempts':1}, {'steps':['train'], 'max_attempts':4}, {'steps':['train'], 'max_attempts':True}, {'steps':[], 'max_attempts':1}):
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                validate_plan(plan)
