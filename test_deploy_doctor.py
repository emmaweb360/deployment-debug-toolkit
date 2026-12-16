"""Tests: python3 -m unittest test_deploy_doctor -v"""

import unittest
from pathlib import Path

from deploy_doctor import run_checks

HERE = Path(__file__).parent
GOOD_ENV = {"DATABASE_URL": "x", "OPENAI_API_KEY": "x"}


def by_check(report):
    return {c["check"]: c["pass"] for c in report["checks"]}


class DeployDoctorTests(unittest.TestCase):
    def test_good_sample_passes_with_env_present(self):
        report = run_checks(HERE / "sample_configs" / "good",
                            environ=GOOD_ENV)
        self.assertTrue(report["pass"], report)

    def test_broken_sample_fails_env_port_and_cors(self):
        report = run_checks(HERE / "sample_configs" / "broken",
                            environ={})
        self.assertFalse(report["pass"])
        checks = by_check(report)
        self.assertFalse(checks["env_vars"])       # missing secrets
        self.assertFalse(checks["port_binding"])   # hardcoded 8000
        self.assertFalse(checks["cors"])           # wildcard + credentials
        self.assertTrue(checks["build_output"])    # main.py exists

    def test_secret_values_never_printed(self):
        report = run_checks(HERE / "sample_configs" / "good",
                            environ={"DATABASE_URL": "super-secret-value"})
        details = " ".join(c["detail"] for c in report["checks"])
        self.assertNotIn("super-secret-value", details)


if __name__ == "__main__":
    unittest.main()
