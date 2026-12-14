import pytest

from filelocator.distribution import STORE_NAME, STORE_VERSION
from scripts.wack_release_gate import BLOCKED_EXECUTABLES, assess, summarize


def test_desktop_bridge_optional_process_finding_is_retained(tmp_path):
    path = tmp_path / "test.xml"
    path.write_text(f"""
<REPORT OVERALL_RESULT="PASS" APP_TYPE="Centennial" APP_NAME="{STORE_NAME}" APP_VERSION="{STORE_VERSION}"
        VERSION="10.0.26100.9457" PARTIAL_RUN="FALSE">
  <TEST NAME="App manifest" OPTIONAL="FALSE"><RESULT>PASS</RESULT></TEST>
  <TEST NAME="{BLOCKED_EXECUTABLES}" OPTIONAL="TRUE"><RESULT>FAIL</RESULT>
    <MESSAGE TEXT='File Kezunor.exe contains a reference to a "Launch Process" related API kernel32.dll!CreateProcessW'/>
  </TEST>
</REPORT>
""", encoding="utf-8")
    report = summarize(path, 0)
    assert report["checks"][1]["process_findings"][0]["api"] == "kernel32.dll!CreateProcessW"
    assert assess(report) == [BLOCKED_EXECUTABLES]
    report["checks"][0]["result"] = "WARNING"
    with pytest.raises(ValueError, match="App manifest"):
        assess(report)
    report["checks"][0]["result"] = "PASS"
    report["checks"][1]["optional"] = "FALSE"
    with pytest.raises(ValueError, match=BLOCKED_EXECUTABLES):
        assess(report)
    report["app_type"] = "UWP"
    with pytest.raises(ValueError, match="mismatched"):
        assess(report)
