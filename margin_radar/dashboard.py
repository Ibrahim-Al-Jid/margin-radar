"""A single self-contained HTML page: the tables, the loss rows, the price points.

No CDN, no build step, no server. Open the file in a browser and it works,
including offline.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from . import losses, metrics
from .load import Catalog
from .money import format_brl, format_pct

STATUS_LABELS = {
    "losing": "loses money",
    "thin": "freight >= half the price",
    "watch": "freight >= 30% of price",
    "healthy": "healthy",
}


def _cents(value) -> int:
    return int(round(float(value)))


def _product_rows(products: pd.DataFrame, categories: list[str]) -> list[list]:
    index = {name: i for i, name in enumerate(categories)}
    rows = []
    for product_id, row in products.iterrows():
        rows.append([
            str(product_id),
            index.get(str(row["category"]), 0),
            int(row["units"]),
            _cents(row["revenue_cents"]),
            _cents(row["freight_cents"]),
            _cents(row["net_cents"]),
            _cents(row["breakeven_price_cents"]),
            _cents(row["suggested_price_cents"]),
            str(row["status"]),
        ])
    return rows


def _category_rows(categories: pd.DataFrame) -> list[list]:
    rows = []
    for name, row in categories.iterrows():
        rows.append([
            str(name),
            int(row["units"]),
            int(row["products"]),
            _cents(row["revenue_cents"]),
            _cents(row["freight_cents"]),
            _cents(row["net_cents"]),
            round(float(row["net_margin_pct"]), 1),
            round(float(row["freight_share_pct"]), 1),
            str(row["status"]),
        ])
    return rows


def _loss_rows(losing: pd.DataFrame, limit: int) -> list[list]:
    rows = []
    for _, row in losing.head(limit).iterrows():
        rows.append([
            str(row["order_id"]),
            str(row["product_id"]),
            str(row["category"]),
            int(row["price_cents"]),
            int(row["freight_cents"]),
            int(row["net_cents"]),
        ])
    return rows


HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Margin Radar - Olist catalog</title>
<style>
  :root {{
    --ink: #16181d; --muted: #5d6470; --line: #e3e6ec; --bg: #f6f7f9; --card: #ffffff;
    --loss: #b3261e; --loss-bg: #fdecea; --thin: #a15c00; --thin-bg: #fff4e0;
    --watch: #5c5f00; --watch-bg: #fbfbd6; --ok: #1f5f3f;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--ink);
    font: 15px/1.5 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
  header {{ padding: 32px 28px 8px; max-width: 1240px; margin: 0 auto; }}
  h1 {{ font-size: 26px; margin: 0 0 6px; letter-spacing: -0.2px; }}
  .sub {{ color: var(--muted); max-width: 780px; }}
  main {{ max-width: 1240px; margin: 0 auto; padding: 12px 28px 64px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
    gap: 12px; margin: 20px 0 28px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; }}
  .kpi .label {{ font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); }}
  .kpi .value {{ font-size: 18px; font-weight: 600; margin-top: 4px; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .kpi .note {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
  section {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px;
    padding: 18px 18px 8px; margin-bottom: 22px; }}
  h2 {{ font-size: 17px; margin: 2px 0 4px; }}
  .hint {{ color: var(--muted); font-size: 13px; margin: 0 0 12px; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 10px; }}
  input[type=search], select {{ font: inherit; padding: 7px 10px; border: 1px solid var(--line);
    border-radius: 8px; background: #fff; color: var(--ink); }}
  input[type=search] {{ min-width: 260px; }}
  .tablewrap {{ overflow: auto; max-height: 560px; border-top: 1px solid var(--line); }}
  table {{ border-collapse: collapse; width: 100%; font-size: 13.5px; }}
  th, td {{ padding: 7px 10px; text-align: right; white-space: nowrap; border-bottom: 1px solid var(--line); }}
  th:first-child, td:first-child {{ text-align: left; }}
  th {{ position: sticky; top: 0; background: #fbfcfd; font-weight: 600; cursor: pointer; user-select: none; }}
  th:hover {{ background: #f1f4f8; }}
  tbody tr:hover {{ background: #f7f9fb; }}
  tr.losing {{ background: var(--loss-bg); }}
  tr.losing td {{ color: var(--loss); }}
  tr.thin {{ background: var(--thin-bg); }}
  .num {{ font-variant-numeric: tabular-nums; }}
  .text {{ text-align: left; }}
  .pill {{ display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: 11.5px; border: 1px solid var(--line); }}
  .pill.losing {{ background: var(--loss-bg); color: var(--loss); border-color: #f2c7c2; }}
  .pill.thin {{ background: var(--thin-bg); color: var(--thin); border-color: #f0d7a8; }}
  .pill.watch {{ background: var(--watch-bg); color: var(--watch); border-color: #e6e6a8; }}
  .pill.healthy {{ background: #eef6f1; color: var(--ok); border-color: #cfe4d8; }}
  .pager {{ display: flex; gap: 10px; align-items: center; padding: 10px 2px 12px; color: var(--muted); font-size: 13px; }}
  button {{ font: inherit; padding: 6px 12px; border-radius: 8px; border: 1px solid var(--line);
    background: #fff; cursor: pointer; }}
  button:disabled {{ opacity: .45; cursor: default; }}
  footer {{ max-width: 1240px; margin: 0 auto; padding: 0 28px 48px; color: var(--muted); font-size: 13px; }}
  code {{ background: #eef1f5; padding: 1px 5px; border-radius: 4px; font-size: 12.5px; }}
</style>
</head>
<body>
<header>
  <h1>Margin Radar</h1>
  <p class="sub">Olist Brazilian e-commerce, {period}. Every figure is <strong>price minus the freight recorded on the same line</strong>.
  The dataset records no purchase cost, so this page never pretends to know one.</p>
</header>
<main>
  <div class="kpis">
    <div class="kpi"><div class="label">Revenue</div><div class="value num">{revenue}</div><div class="note">{units} line items</div></div>
    <div class="kpi"><div class="label">Freight recorded</div><div class="value num">{freight}</div><div class="note">{freight_share} of price</div></div>
    <div class="kpi"><div class="label">Net after freight</div><div class="value num">{net}</div><div class="note">{net_margin} of price</div></div>
    <div class="kpi"><div class="label">Lines that lose money</div><div class="value num">{loss_lines}</div><div class="note">{loss_share} of lines, {loss_net} net</div></div>
    <div class="kpi"><div class="label">Products losing money</div><div class="value num">{loss_products}</div><div class="note">of {products} products</div></div>
    <div class="kpi"><div class="label">Recoverable at breakeven</div><div class="value num">{recoverable}</div><div class="note">if losing products price at cost</div></div>
  </div>

  <section>
    <h2>Categories</h2>
    <p class="hint">Sorted by net margin. Click a header to re-sort. No category loses money in total, which is the point: the loss hides inside products and lines.</p>
    <div class="tablewrap"><table id="catTable">
      <thead><tr>
        <th data-k="0" class="text">Category</th><th data-k="1">Units</th><th data-k="2">Products</th>
        <th data-k="3">Revenue</th><th data-k="4">Freight</th><th data-k="5">Net</th>
        <th data-k="6">Net margin</th><th data-k="7">Freight share</th><th data-k="8">Status</th>
      </tr></thead><tbody></tbody>
    </table></div>
  </section>

  <section>
    <h2>Products</h2>
    <p class="hint">Search by product id or category. Rows that lose money are red; freight-heavy rows are amber. Breakeven is the average freight per unit; the suggested price clears {target_margin} net and ends in .90.</p>
    <div class="controls">
      <input type="search" id="q" placeholder="Search product id or category">
      <select id="statusFilter">
        <option value="">All statuses</option>
        <option value="losing">Loses money</option>
        <option value="thin">Freight >= half the price</option>
        <option value="watch">Freight >= 30% of price</option>
        <option value="healthy">Healthy</option>
      </select>
      <span class="hint" id="prodCount" style="margin:0"></span>
    </div>
    <div class="tablewrap"><table id="prodTable">
      <thead><tr>
        <th data-k="0" class="text">Product</th><th data-k="1" class="text">Category</th><th data-k="2">Units</th>
        <th data-k="3">Revenue</th><th data-k="4">Freight</th><th data-k="5">Net</th>
        <th data-k="6">Breakeven</th><th data-k="7">Suggested</th><th data-k="8">Status</th>
      </tr></thead><tbody></tbody>
    </table></div>
    <div class="pager">
      <button id="prev">Previous</button><span id="pageInfo"></span><button id="next">Next</button>
    </div>
  </section>

  <section>
    <h2>Line items that lose money</h2>
    <p class="hint">The worst {loss_limit} of {loss_lines_total} lines where freight is larger than the price.</p>
    <div class="tablewrap"><table id="lossTable">
      <thead><tr>
        <th data-k="0" class="text">Order</th><th data-k="1" class="text">Product</th><th data-k="2" class="text">Category</th>
        <th data-k="3">Price</th><th data-k="4">Freight</th><th data-k="5">Net</th>
      </tr></thead><tbody></tbody>
    </table></div>
  </section>
</main>
<footer>
  <p>Built from the public Olist dataset. Freight here is money recorded on the line, and payments reconcile to price plus freight,
  so this is revenue after freight, not profit: purchase cost, taxes, payment fees and refunds are not in the data.
  Method and caveats: <code>docs/methodology.md</code> and <code>docs/limitations.md</code>. Generated {generated}.</p>
</footer>
<script>
const CATS = {categories};
const PRODS = {product_data};
const LOSS = {loss};
const STATUS_LABEL = {status_labels};
const money = c => {{
  const sign = c < 0 ? "-" : "";
  const v = Math.abs(c);
  return sign + "R$ " + (v / 100).toLocaleString("en-US", {{minimumFractionDigits: 2, maximumFractionDigits: 2}});
}};
const pct = v => (v === null || v === undefined) ? "-" : v.toFixed(1) + "%";

function sortRows(rows, key, dir) {{
  return rows.slice().sort((a, b) => {{
    const x = a[key], y = b[key];
    if (typeof x === "number" && typeof y === "number") return dir * (x - y);
    return dir * String(x).localeCompare(String(y));
  }});
}}

function renderCategories() {{
  const body = document.querySelector("#catTable tbody");
  body.innerHTML = "";
  CATS.forEach(r => {{
    const tr = document.createElement("tr");
    tr.className = r[8] === "losing" ? "losing" : (r[8] === "thin" ? "thin" : "");
    tr.innerHTML = `<td class="text">${{r[0]}}</td><td class="num">${{r[1].toLocaleString()}}</td><td class="num">${{r[2].toLocaleString()}}</td>
      <td class="num">${{money(r[3])}}</td><td class="num">${{money(r[4])}}</td><td class="num">${{money(r[5])}}</td>
      <td class="num">${{pct(r[6])}}</td><td class="num">${{pct(r[7])}}</td>
      <td><span class="pill ${{r[8]}}">${{STATUS_LABEL[r[8]]}}</span></td>`;
    body.appendChild(tr);
  }});
}}

let prodRows = PRODS.slice();
let page = 0;
const PAGE = 60;

function renderProducts() {{
  const q = document.getElementById("q").value.trim().toLowerCase();
  const st = document.getElementById("statusFilter").value;
  prodRows = PRODS.filter(r => {{
    if (st && r[8] !== st) return false;
    if (!q) return true;
    return r[0].toLowerCase().includes(q) || CATS[r[1]][0].toLowerCase().includes(q);
  }});
  page = 0;
  drawProducts();
}}

function drawProducts() {{
  const body = document.querySelector("#prodTable tbody");
  body.innerHTML = "";
  const start = page * PAGE;
  prodRows.slice(start, start + PAGE).forEach(r => {{
    const tr = document.createElement("tr");
    tr.className = r[8] === "losing" ? "losing" : (r[8] === "thin" ? "thin" : "");
    tr.innerHTML = `<td class="text"><code>${{r[0].slice(0, 12)}}</code></td><td class="text">${{CATS[r[1]][0]}}</td>
      <td class="num">${{r[2].toLocaleString()}}</td><td class="num">${{money(r[3])}}</td><td class="num">${{money(r[4])}}</td>
      <td class="num">${{money(r[5])}}</td><td class="num">${{money(r[6])}}</td><td class="num">${{money(r[7])}}</td>
      <td><span class="pill ${{r[8]}}">${{STATUS_LABEL[r[8]]}}</span></td>`;
    body.appendChild(tr);
  }});
  document.getElementById("prodCount").textContent = prodRows.length.toLocaleString() + " products";
  const pages = Math.max(1, Math.ceil(prodRows.length / PAGE));
  document.getElementById("pageInfo").textContent = `Page ${{page + 1}} of ${{pages}}`;
  document.getElementById("prev").disabled = page === 0;
  document.getElementById("next").disabled = page >= pages - 1;
}}

function renderLoss() {{
  const body = document.querySelector("#lossTable tbody");
  body.innerHTML = "";
  LOSS.forEach(r => {{
    const tr = document.createElement("tr");
    tr.className = "losing";
    tr.innerHTML = `<td class="text"><code>${{r[0].slice(0, 10)}}</code></td><td class="text"><code>${{r[1].slice(0, 12)}}</code></td>
      <td class="text">${{r[2]}}</td><td class="num">${{money(r[3])}}</td><td class="num">${{money(r[4])}}</td><td class="num">${{money(r[5])}}</td>`;
    body.appendChild(tr);
  }});
}}

function wireSort(tableId, draw) {{
  const table = document.getElementById(tableId);
  let dir = 1, last = null;
  table.querySelectorAll("th").forEach(th => {{
    th.addEventListener("click", () => {{
      const k = Number(th.dataset.k);
      dir = (last === k) ? -dir : 1;
      last = k;
      if (tableId === "prodTable") {{ prodRows = sortRows(prodRows, k, dir); page = 0; draw(); }}
      else {{
        const body = table.querySelector("tbody");
        const rows = Array.from(body.children).map(tr => Array.from(tr.children).map(td => td.textContent));
        const sorted = sortRows(rows, k, dir);
        body.innerHTML = "";
        sorted.forEach(cells => {{
          const tr = document.createElement("tr");
          if (tableId === "lossTable") tr.className = "losing";
          tr.innerHTML = cells.map(c => `<td>${{c}}</td>`).join("");
          body.appendChild(tr);
        }});
      }}
    }});
  }});
}}

renderCategories();
drawProducts();
renderLoss();
wireSort("prodTable", drawProducts);
wireSort("lossTable", null);
document.getElementById("q").addEventListener("input", renderProducts);
document.getElementById("statusFilter").addEventListener("change", renderProducts);
document.getElementById("prev").addEventListener("click", () => {{ page = Math.max(0, page - 1); drawProducts(); }});
document.getElementById("next").addEventListener("click", () => {{ page += 1; drawProducts(); }});
</script>
</body>
</html>
"""


def write_dashboard(catalog: Catalog,
                    path: Path,
                    target_margin: float = losses.DEFAULT_TARGET_MARGIN,
                    loss_limit: int = 300) -> Path:
    line_items = catalog.line_items
    totals = metrics.totals(line_items)
    products = losses.add_price_guidance(metrics.product_table(line_items), target_margin)
    categories = losses.add_price_guidance(metrics.category_table(line_items), target_margin)
    losing_lines = losses.loss_lines(line_items)

    months = line_items["purchase_month"].dropna()
    period = f"{months.min()} to {months.max()}" if len(months) else "unknown"

    categories = categories.sort_values("net_margin_pct")
    category_names = [str(name) for name in categories.index]
    category_rows = _category_rows(categories)
    product_rows = _product_rows(products.sort_values("net_cents"), category_names)
    loss_rows = _loss_rows(losing_lines, loss_limit)

    html = HTML.format(
        period=period,
        generated=date.today().isoformat(),
        revenue=format_brl(totals["revenue_cents"]),
        freight=format_brl(totals["freight_cents"]),
        net=format_brl(totals["net_cents"]),
        units=f"{totals['line_items']:,}",
        freight_share=format_pct(totals["freight_share_pct"]),
        net_margin=format_pct(totals["net_margin_pct"]),
        loss_lines=f"{totals['loss_lines']:,}",
        loss_share=format_pct(totals["loss_lines_pct"]),
        loss_net=format_brl(totals["loss_lines_net_cents"]),
        loss_products=f"{int((products['net_cents'] < 0).sum()):,}",
        products=f"{len(products):,}",
        recoverable=format_brl(-products.loc[products["net_cents"] < 0, "net_cents"].sum()),
        loss_lines_total=f"{totals['loss_lines']:,}",
        loss_limit=loss_limit,
        target_margin=format_pct(target_margin * 100, 0),
        categories=json.dumps(category_rows, separators=(",", ":")),
        product_data=json.dumps(product_rows, separators=(",", ":")),
        loss=json.dumps(loss_rows, separators=(",", ":")),
        status_labels=json.dumps(STATUS_LABELS),
    )
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html)
    return path
