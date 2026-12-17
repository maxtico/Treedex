"""Overview statistic cards, inspired by compact activity dashboards."""
from dash import html


def stat_card(label, value, detail, accent, *, progress=None, text=False):
    counter = str(value).replace(",", "")
    counter_attributes = {"data-counter-target": counter, "aria-label": str(value)} if not text and counter.isdigit() else {}
    value_node = html.Strong(str(value), className="overview-stat__value" + (" overview-stat__value--text" if text else ""),
                             title=str(value) if text else None, **counter_attributes)
    if progress is not None:
        visual = html.Div(html.Div(value_node, className="overview-stat__ring-center"),
                          className="overview-stat__ring", style={"--stat-progress": f"{progress:.2f}%"},
                          **{"data-progress-target": f"{progress:.2f}"})
    else:
        visual = html.Div(value_node, className="overview-stat__number")
    return html.Div([
        html.Div(label, className="overview-stat__label"), visual,
        html.Div(detail, className="overview-stat__detail"),
    ], className=f"overview-stat overview-stat--{accent}")


def overview_cards(dataset, frame, leaves, tree_loaded=True):
    rows, columns = frame.shape
    missing = int(frame.isna().sum().sum())
    cells = rows * columns
    complete = 100 * (cells - missing) / cells if cells else None
    summary = [
        stat_card("Rows", f"{rows:,}", "Records in this dataset", "forest"),
        stat_card("Columns", f"{columns:,}", "Variables available to explore", "sage"),
        stat_card("Missing values", f"{missing:,}", f"{complete:.1f}% of cells complete" if complete is not None else "No data cells", "moss",
                  progress=complete),
    ]
    key = next((c["name"] for c in dataset["columns"] if c["id"] == dataset.get("tree_key")), None)
    leaf_names = {str(n).casefold() for n in leaves}
    values = [str(row[key]).casefold() for row in dataset["records"] if row.get(key) is not None] if key else []
    matched = sum(v in leaf_names for v in values)
    uncovered = len(leaf_names - set(values))
    available = bool(key) and tree_loaded
    row_percent = 100 * matched / rows if available and rows else None
    uncovered_percent = 100 * uncovered / len(leaf_names) if available and leaf_names else None
    hint = "Choose a tree key in Columns" if not key else "Load a tree to check matches"
    association = [
        stat_card("Tree key", key or "Not set", "Column linked to tree leaf names" if key else hint,
                  "pine", text=True),
        stat_card("Rows matched", f"{matched:,}" if available else "—",
                  f"{row_percent:.1f}% of {rows:,} dataset rows" if row_percent is not None else ("No dataset rows" if available else hint),
                  "forest", progress=row_percent),
        stat_card("Tree leaves without data", f"{uncovered:,}" if available else "—",
                  f"{uncovered_percent:.1f}% of {len(leaf_names):,} unique leaf names" if uncovered_percent is not None else ("No named tree leaves" if available else hint),
                  "moss", progress=uncovered_percent),
    ]
    return summary, association
