import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_simple_navigation_preserves_secondary_pages():
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    nav = re.search(r'<nav class="bottom-nav"[^>]*>(.*?)</nav>', html, re.S)
    assert nav is not None
    assert re.findall(r'data-nav="([^"]+)"', nav.group(1)) == [
        "home", "chart", "opportunities", "positions", "settings",
    ]
    assert 'data-nav="history" type="button"' in html
    assert 'data-nav="research"' in html
    assert 'data-screen="history"' in html
    assert 'data-screen="research"' in html


def test_home_runner_failure_clears_cached_snapshot():
    js = (ROOT / "web/scanner_heartbeat.js").read_text(encoding="utf-8")
    css = (ROOT / "web/app.css").read_text(encoding="utf-8")
    assert "latestStatus = null;\n      renderHomeConnection(false);" in js
    assert "renderHomeConnection(true);" in js
    assert 'data-runner-state="reachable"' in css
    assert ".metric-grid{display:none}" in css
