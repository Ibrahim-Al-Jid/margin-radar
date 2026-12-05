import json

from margin_radar.report import build_report


def test_report_writes_every_output(catalog, tables, tmp_path):
    result = build_report(catalog, tmp_path, tables)
    for key in ("report", "summary", "products", "categories", "loss_lines", "guidance"):
        assert result[key].exists(), key
    text = result["report"].read_text()
    assert "Margin Radar report" in text
    assert "R$ 78.94" in text  # revenue of the fixture: 3 x 21.33 + 14.95
    summary = json.loads(result["summary"].read_text())
    assert summary["line_items"] == 4
    assert summary["loss_lines"] == 1
    assert summary["loss_lines_net_cents"] == -328
    assert summary["payments"]["available"] is False


def test_report_mentions_the_cost_proxy(catalog, tables, tmp_path):
    result = build_report(catalog, tmp_path, tables)
    text = result["report"].read_text()
    assert "What the cost proxy is" in text
    assert "purchase cost" in text.lower()
