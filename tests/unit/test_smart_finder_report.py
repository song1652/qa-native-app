import importlib.util
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]


def test_intervention_attribution_through_pytest_and_report(tmp_path, monkeypatch):
    source = tmp_path / "test_cases.py"
    source.write_text("""
from scripts.smart_finder_reporting import record_intervention

class TestCases:
    def test_direct(self):
        pass

    def test_recovered(self):
        record_intervention()

    def test_failed(self):
        record_intervention()
        record_intervention()
        assert False, 'expected failure after intervention'
""")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "scripts.smart_finder_reporting",
         "--json-report", "--json-report-file=report.json", "--junitxml=report.xml", source.name],
        cwd=tmp_path, env={**os.environ, "PYTHONPATH": str(ROOT)}, capture_output=True, text=True,
    )
    assert result.returncode == 1 and "1 failed, 2 passed" in result.stdout, result.stdout
    sys_path = str(ROOT / "scripts")
    monkeypatch.syspath_prepend(sys_path)
    spec = importlib.util.spec_from_file_location("execute_for_finder", ROOT / "scripts/05_execute.py")
    execute = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(execute)

    from scripts import report_html
    for data in (execute.parse_json_report(tmp_path / "report.json"),
                 execute.parse_junit_xml(tmp_path / "report.xml")):
        counts = data["smart_finder_counts"]
        assert counts == {"test_cases.py::TestCases::test_direct": 0,
                          "test_cases.py::TestCases::test_recovered": 1,
                          "test_cases.py::TestCases::test_failed": 2}
        groups = report_html.parse_pipeline_to_groups({"execute_results": data})
        assert len(groups) == 1
        html = groups[0]["rows_html"]
        assert html.count('<span class="finder-badge">') == 2
        assert "개입 1회" in html and "개입 2회" in html and "미개입" in html
        assert {(c["outcome"], c["smart_finder_count"]) for c in groups[0]["cases"]} == {
            ("passed", 0), ("passed", 1), ("failed", 2)}
    legacy = report_html.case_row({}, "old", "passed")
    assert "기록 없음" in legacy and "미개입" not in legacy
