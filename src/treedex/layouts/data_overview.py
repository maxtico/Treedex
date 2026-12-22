"""Overview statistic cards, inspired by compact activity dashboards."""
from dash import html
from ..data_manager import missing_tree_leaves, matched_tree_leaves, tree_leaves_selected


def tree_leaf_button_state(active, available=True, with_data=False):
    group = "tree leaves with data" if with_data else "tree leaves without data"
    return {
        "children": "Hide" if active else "Show",
        "className": "upload-data-button overview-stat__show" + (" overview-stat__show--active" if active else ""),
        "title": (f"Hide highlights for {group}" if active else f"Highlight {group}")
                 if available else "Load a dataset and configure its tree key first",
        "style": {
            "--control-accent": "#347fc4",
            "--control-accent-dark": "#2564a3",
            "--control-focus": "rgba(52,127,196,.3)",
        } if active else {},
        "aria-pressed": str(active).lower(),
        "aria-label": f"Hide highlights for {group}" if active else f"Highlight {group} in the tree",
    }


def stat_card(label, value, detail, accent, *, progress=None, text=False, button_id=None, disabled=False, button_active=False):
    body = html.Div
    counter = str(value).replace(",", "")
    counter_attributes = {"data-counter-target": counter, "aria-label": str(value)} if not text and counter.isdigit() else {}
    value_node = html.Strong(str(value), className="overview-stat__value" + (" overview-stat__value--text" if text else ""),
                             title=str(value) if text else None, **counter_attributes)
    if progress is not None:
        visual = body(body(value_node, className="overview-stat__ring-center"),
                          className="overview-stat__ring", style={"--stat-progress": f"{progress:.2f}%"},
                          **{"data-progress-target": f"{progress:.2f}"})
    else:
        visual = body(value_node, className="overview-stat__number")
    detail_node = body(detail, className="overview-stat__detail")
    if button_id:
        detail_node = html.Div([
            html.Span(detail),
            html.Button(id=button_id, type="button", n_clicks=0, disabled=disabled,
                        **tree_leaf_button_state(button_active, not disabled, with_data=button_id == "highlight-matched-tree-leaves")),
        ], className="overview-stat__detail overview-stat__detail--action")
    return html.Div([body(label, className="overview-stat__label"), visual, detail_node],
                    className=f"overview-stat overview-stat--{accent}")



def overview_cards(dataset, frame, leaves, tree_loaded=True, selected_species=None):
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
    unmatched = missing_tree_leaves(dataset, leaves)
    uncovered = len(unmatched)
    available = bool(key) and tree_loaded
    row_percent = 100 * matched / rows if available and rows else None
    uncovered_percent = 100 * uncovered / len(leaf_names) if available and leaf_names else None
    hint = "Choose a tree key in Columns" if not key else "Load a tree to check matches"
    association = [
        stat_card("Tree key", key or "Not set", "Column linked to tree leaf names" if key else hint,
                  "pine", text=True),
        stat_card("Rows matched", f"{matched:,}" if available else "—",
                  f"{row_percent:.1f}% of {rows:,} dataset rows" if row_percent is not None else ("No dataset rows" if available else hint),
                  "forest", progress=row_percent, button_id="highlight-matched-tree-leaves", disabled=not available,
                  button_active=available and tree_leaves_selected(matched_tree_leaves(dataset, leaves), selected_species)),
        stat_card("Tree leaves without data", f"{uncovered:,}" if available else "—",
                  f"{uncovered_percent:.1f}% of {len(leaf_names):,} unique leaf names" if uncovered_percent is not None else ("No named tree leaves" if available else hint),
                  "moss", progress=uncovered_percent, button_id="highlight-missing-tree-leaves", disabled=not available,
                  button_active=available and tree_leaves_selected(unmatched, selected_species)),
    ]
    return summary, association
