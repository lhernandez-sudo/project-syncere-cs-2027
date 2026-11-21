"""Standard-library launcher checks for the standalone city show."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from snack_city_royale import build_page


class CityLauncherTests(unittest.TestCase):
    def test_standalone_three_minute_show(self):
        page = build_page()
        self.assertIn("const DURATION=180", page)
        self.assertIn("SNACK CITY SHOOTOUT", page)
        self.assertIn("const FPS_PANES=", page)
        self.assertIn("function fpsGun(", page)
        for name in ("CHEESY", "JUICY", "CRISPY", "SPICY"):
            self.assertIn(name, page)
        self.assertNotIn('<script src=', page)
        for placeholder in ("__HELPERS__", "__TEAMS__", "__SOUND__", "__DURATION_LABEL__"):
            self.assertNotIn(placeholder, page)

    def test_exports_from_any_directory(self):
        with tempfile.TemporaryDirectory(prefix="city-launch-test-") as folder:
            output=Path(folder)/"show.html"
            result=subprocess.run([sys.executable,str(Path(__file__).with_name("snack_city_royale.py")),
                "--output",str(output),"--no-browser"],cwd=folder,capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(output.read_text(encoding="utf-8"),build_page())


if __name__ == "__main__":
    unittest.main()
