import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from io import BytesIO

from analyzer import Job, analyze, clean, extract, load_rows, unpack
from dashboard import render


class AnalyzerTests(unittest.TestCase):
    def test_aliases_and_boundaries(self):
        self.assertEqual(extract("NoSQL GitHub baggage C++ Python3 k8s SKLEARN"),
                         {"C++", "Python", "Kubernetes", "scikit-learn"})

    def test_demo_quality(self):
        jobs, invalid, duplicates = clean(load_rows("data/demo.csv"))
        self.assertEqual((len(jobs), invalid, duplicates), (12, 1, 1))

    def test_first_valid_id_wins(self):
        row = dict(id=0, title="ML Engineer", description="Python")
        jobs, invalid, duplicates = clean([None, {}, row, dict(row, id=" 0 ", description="SQL")])
        self.assertEqual((jobs[0].description, invalid, duplicates), ("Python", 2, 1))

    def test_denominators(self):
        jobs = [Job("1", "Junior AI Engineer", "Python python"),
                Job("2", "Analyst", "Spreadsheets")]
        groups = analyze(jobs, {"Python"})
        self.assertEqual(groups["All"]["skills"][0]["percent"], 50)
        self.assertEqual(groups["Junior"]["skills"][0]["percent"], 100)
        self.assertTrue(groups["AI Engineer"]["skills"][0]["known"])
        self.assertEqual(groups["ML Engineer"]["skills"], [])

    def test_bad_schema(self):
        with self.assertRaises(ValueError):
            unpack({"jobs": "wrong"})

    @patch("analyzer.urlopen")
    def test_api(self, request):
        request.return_value = BytesIO(b'{"jobs":[{"id":1}]}')
        self.assertEqual(load_rows("https://example.org/jobs"), [{"id": 1}])

    def test_escape(self):
        page = render(dict(groups=analyze([], set()), source="<script>bad",
                           input_rows=0, invalid=0, duplicates=0, known=[]))
        self.assertIn("&lt;script&gt;bad", page)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([sys.executable, "analyzer.py", "--know", "Python,SQL",
                            "--out", folder], check=True, capture_output=True)
            path = Path(folder)
            data = json.loads((path / "summary.json").read_text())
            self.assertEqual(data["groups"]["All"]["skills"][0]["count"], 9)
            self.assertIn("Python,9,75.0", (path / "skills.csv").read_text())
            self.assertIn("Synthetic example", (path / "index.html").read_text(encoding="utf-8"))
