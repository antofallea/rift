import subprocess
import sys
import unittest

from rift import loads


class CLI(unittest.TestCase):
    def test_batch(self):
        run = subprocess.run([sys.executable, "-m", "rift", "examples/echo.json", "--explain"],
                             capture_output=True, text=True, check=True)
        data = loads(run.stdout)
        self.assertEqual(data["archive"]["worlds"], 12)
        self.assertEqual(data["archive"]["yes"], 4)
        self.assertEqual(data["single"]["status"], "true")

    def test_bad_case(self):
        run = subprocess.run([sys.executable, "-m", "rift", "-"], input="[]",
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertNotIn("Traceback", run.stderr)
