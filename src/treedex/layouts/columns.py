"""Column schema editing and explicit identifier configuration."""
from dash import dash_table, dcc, html
from ..data_manager import TYPES
from .metadata import ROLE_LABELS

TYPE_LABELS = {"text": "Text", "integer": "Whole number", "number": "Decimal number", "boolean": "True / false", "datetime": "Date / time"}


def columns_layout():
    return html.Div([
        html.Div([html.H3("Columns"), html.Span("Define the structure and identifiers of your dataset")], className="preview-heading"),
        html.P("Edit column names, data types, roles, display order and visibility. Apply changes together when you are ready.",
               className="columns-intro"),
        html.Div([
            html.Span("Click a name or order to edit it. Use the dropdowns for type, role and visibility."),
            html.Span("Order values must be different positive whole numbers; lower numbers appear first."),
        ], className="columns-guide"),
        dash_table.DataTable(
            id="data-columns-editor", data=[], editable=True, page_size=20,
            columns=[
                {"id": "id", "name": "ID", "editable": False},
                {"id": "name", "name": "Column name"},
                {"id": "dtype", "name": "Data type", "presentation": "dropdown"},
                {"id": "role", "name": "Role", "presentation": "dropdown"},
                {"id": "position", "name": "Order", "type": "numeric"},
                {"id": "visible", "name": "Preview visibility", "presentation": "dropdown"},
            ], hidden_columns=["id"],
            dropdown={
                "dtype": {"options": [{"label": TYPE_LABELS[t], "value": t} for t in TYPES]},
                "role": {"options": [{"label": label, "value": key} for key, label in ROLE_LABELS.items()]},
                "visible": {"options": [{"label": "Shown", "value": True}, {"label": "Hidden", "value": False}]},
            },
            style_table={"overflowX": "auto", "minHeight": "280px"},
            style_cell={"textAlign": "left", "fontFamily": "inherit", "fontSize": "13px", "padding": "10px 12px",
                        "height": "44px", "minWidth": "115px", "border": "none", "borderRight": "1px solid #edf1ee",
                        "color": "#263b30"},
            style_header={"backgroundColor": "#ffffff", "fontWeight": "700", "height": "48px", "color": "#172f22",
                          "borderBottom": "1px solid #dfe6e2"},
            style_cell_conditional=[{"if": {"column_id": "name"}, "minWidth": "170px"},
                                    {"if": {"column_id": "position"}, "minWidth": "70px", "width": "70px"}],
            style_data_conditional=[{"if": {"row_index": "even"}, "backgroundColor": "#f2f6f3"}],
        ),
        html.Div([
            html.Div([
                html.H4("Primary identifier"),
                html.P("The column that uniquely identifies each row. Values must be unique and nonmissing."),
                html.Label("Identifier column", htmlFor="data-primary-key"),
                dcc.Dropdown(id="data-primary-key", placeholder="No primary identifier", clearable=True,
                             className="plot-control__dropdown columns-dropdown"),
            ], className="columns-key-card"),
            html.Div([
                html.H4("Tree key"),
                html.P("The column whose values match tree leaf names. Matching ignores letter case; partial matches are allowed."),
                html.Label("Tree-key column", htmlFor="data-tree-key"),
                dcc.Dropdown(id="data-tree-key", placeholder="No tree association", clearable=True,
                             className="plot-control__dropdown columns-dropdown"),
            ], className="columns-key-card"),
        ], className="columns-keys"),
        html.Div([
            html.P([html.Strong("Roles and keys. "), "Roles describe variables and are shared with Metadata. Use the two selectors above to configure the actual identifiers."]),
            html.P([html.Strong("Visibility. "), "Shown / Hidden sets the visible columns in Data Preview. Hidden columns remain available to plots and filters."]),
            html.P([html.Strong("Tree labels. "), "Plots expose the tree key as Species. Rename an existing Species column before choosing a different tree key. Tree keys cannot be missing or blank."]),
        ], className="columns-notes"),
        html.Div([
            html.Button("Validate changes", id="validate-data-columns", className="columns-validate"),
            html.Button("Apply column changes", id="apply-data-columns", className="upload-data-button"),
            html.Span("Invalid changes leave the dataset unchanged. Names in saved plots follow column renaming."),
        ], className="columns-actions"),
        html.Div(id="columns-validation", role="status", className="columns-validation"),
    ], id="data-manager-columns", className="data-manager-tab columns-workspace", style={"display": "none"})
