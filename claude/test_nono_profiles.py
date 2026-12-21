import json
import unittest
from pathlib import Path

PROFILES = Path(__file__).parent.parent / "nono" / "profiles"
SECRET_VARIABLES = ["*_TOKEN", "*_API_KEY", "*_ACCESS_KEY*", "*SECRET*", "*PASSWORD*", "*_PAT"]


def load(name):
    return json.loads((PROFILES / f"{name}.json").read_text())


class CommandsAndVariablesTest(unittest.TestCase):
    def setUp(self):
        self.profile = load("claude-code-local")

    def test_op_is_denied(self):
        self.assertEqual(self.profile["command_policies"]["commands"]["op"], {"from": {"session": "deny"}})

    def test_secret_variables_are_stripped_whatever_their_case(self):
        environment = self.profile["environment"]
        self.assertEqual(environment["deny_vars"], SECRET_VARIABLES)
        self.assertIs(environment["case_insensitive_vars"], True)


if __name__ == "__main__":
    unittest.main()
