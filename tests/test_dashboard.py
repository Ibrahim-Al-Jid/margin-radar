from margin_radar.dashboard import write_dashboard


def test_dashboard_is_self_contained(catalog, tmp_path):
    path = write_dashboard(catalog, tmp_path / "dashboard.html")
    html = path.read_text()
    assert html.startswith("<!doctype html>")
    assert "const PRODS = [" in html
    assert "losing" in html
    assert "http://" not in html and "https://" not in html, "no external assets"
