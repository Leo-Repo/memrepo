import unittest

from memrepo.maimemo import apply_actions


class MaimemoApplyTests(unittest.TestCase):
    def test_dry_run_does_not_require_token(self):
        results = apply_actions([{"operation": "create_card", "confirm_apply": False}], execute=False)
        self.assertEqual(results[0].status, "dry-run")

    def test_execute_requires_confirmation(self):
        results = apply_actions([{"operation": "create_card", "confirm_apply": False}], execute=True)
        self.assertEqual(results[0].status, "blocked")


if __name__ == "__main__":
    unittest.main()
