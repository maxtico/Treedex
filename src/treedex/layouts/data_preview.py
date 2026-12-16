"""Read-only dataset preview with column filters and compact pagination."""
import dash_bootstrap_components as dbc
from dash import dash_table, dcc, html
from ..data_manager import FILTER_OPERATORS


def data_preview_layout():
    return html.Div([
        dcc.Store(id="data-preview-filter"),
        html.Div([
            html.Div([html.H3("Data Preview"), html.Span("Inspect, filter and sort your dataset")], className="preview-heading"),
            html.Div([
                html.Div([html.Label("Filter column", htmlFor="data-filter-column"),
                          dcc.Dropdown(id="data-filter-column", placeholder="Choose a column", clearable=False,
                                       className="plot-control__dropdown preview-dropdown")], className="preview-filter-column"),
                html.Div([html.Label("Condition", htmlFor="data-filter-operator"),
                          dcc.Dropdown(id="data-filter-operator", value="contains", clearable=False, searchable=False,
                                       options=[{"label": label, "value": key} for key, label in FILTER_OPERATORS.items()],
                                       className="plot-control__dropdown preview-dropdown")], className="preview-filter-condition"),
                html.Div([html.Label("Value", htmlFor="data-filter-value"),
                          dcc.Input(id="data-filter-value", type="text", placeholder="Enter a value…", debounce=True)],
                         className="preview-filter-value"),
                html.Button("Apply filter", id="apply-preview-filter", className="upload-data-button"),
                html.Button("Clear", id="clear-preview-filter", className="preview-clear-filter"),
            ], className="preview-filter-controls"),
            html.Div(id="data-filter-status", role="status", className="preview-filter-status"),
            html.Div([
                html.Label("Visible columns", htmlFor="data-preview-visible"),
                dcc.Dropdown(id="data-preview-visible", multi=True, placeholder="Choose columns to display…",
                             className="plot-control__dropdown preview-dropdown preview-visible-columns"),
            ], className="preview-visibility"),
        ], className="preview-toolbar"),
        dash_table.DataTable(
            id="data-preview-table", data=[], columns=[], page_action="custom", page_size=10,
            sort_action="custom", sort_mode="multi", sort_by=[], cell_selectable=False,
            style_table={"overflowX": "auto", "minWidth": "100%"},
            style_cell={"textAlign": "left", "padding": "12px 16px", "minWidth": "120px", "maxWidth": "280px",
                        "fontFamily": "inherit", "fontSize": "13px", "color": "#263b30", "height": "46px",
                        "border": "none", "borderRight": "1px solid #edf1ee", "whiteSpace": "nowrap",
                        "overflow": "hidden", "textOverflow": "ellipsis"},
            style_header={"backgroundColor": "#ffffff", "fontWeight": "700", "color": "#172f22",
                          "height": "52px", "whiteSpace": "normal", "borderBottom": "1px solid #dfe6e2"},
            style_data_conditional=[{"if": {"row_index": "even"}, "backgroundColor": "#f2f6f3"}],
        ),
        html.Div(id="data-preview-empty", className="preview-empty", role="status"),
        html.Div([
            html.Span(id="data-preview-count"),
            html.Div([html.Label("Rows per page", htmlFor="data-preview-page-size"),
                      dcc.Dropdown(id="data-preview-page-size", options=[10, 25, 50, 100], value=10,
                                   clearable=False, searchable=False, className="plot-control__dropdown preview-dropdown")],
                     className="preview-page-size"),
            dbc.Pagination(id="data-preview-pagination", active_page=1, max_value=1,
                           fully_expanded=False, previous_next=True, size="sm"),
        ], className="preview-footer"),
    ], id="data-manager-preview", className="data-manager-tab data-preview", style={"display": "none"})
