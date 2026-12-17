"""A column-focused data dictionary rather than a second data table."""
from dash import dcc, html

ROLE_LABELS = {
    "variable": "General variable", "measure": "Measurement", "category": "Category",
    "identifier": "Identifier", "tree-key": "Tree label",
}


def metadata_layout():
    return html.Div([
        html.Div([
            html.Div([
                html.H3("Metadata"),
                html.Span("Document the meaning of your columns"),
            ], className="preview-heading"),
            html.P("Describe the meaning of your variables so you and others can interpret the dataset later."),
            html.Div([
                html.Strong("For example"),
                html.Span(" Weight → Body mass of the sampled individual · Units: kg"),
            ], className="metadata-example"),
        ], className="metadata-intro"),
        html.Div([
            html.Label("Choose a column to document", htmlFor="metadata-column"),
            dcc.Dropdown(id="metadata-column", clearable=False, placeholder="Choose a column…",
                         className="plot-control__dropdown metadata-dropdown"),
        ], className="metadata-column-picker"),
        html.Div([
            html.Aside([
                html.Span("SELECTED COLUMN", className="overview-eyebrow"),
                html.H4(id="metadata-column-name"),
                html.Dl(id="metadata-column-facts", className="metadata-facts"),
                html.Div([html.Strong("Example values"), html.P(id="metadata-column-examples")], className="metadata-samples"),
                html.P("These facts come from your data. To rename a column, change its type or configure the tree key, use Columns.",
                       className="metadata-hint"),
            ], className="metadata-context"),
            html.Div([
                html.Label("Description", htmlFor="metadata-description"),
                html.P("What does this column record? Include how it was measured, if relevant.", className="metadata-field-help"),
                dcc.Textarea(id="metadata-description", placeholder="e.g. Body mass of the sampled individual at the time of collection", rows=3),
                html.Div([
                    html.Div([
                        html.Label("Units (optional)", htmlFor="metadata-units"),
                        dcc.Input(id="metadata-units", type="text", placeholder="e.g. kg, years, °C"),
                    ]),
                    html.Div([
                        html.Label("Variable kind", htmlFor="metadata-role"),
                        dcc.Dropdown(id="metadata-role", options=[{"label": label, "value": key} for key, label in ROLE_LABELS.items()],
                                     value="variable", clearable=False, searchable=False,
                                     className="plot-control__dropdown metadata-dropdown"),
                    ]),
                ], className="metadata-field-row"),
                html.P("Variable kind is a descriptive label. Identifier and tree-key settings are configured in Columns.", className="metadata-field-help"),
                html.Label("Value meanings (optional)", htmlFor="metadata-value-meanings"),
                html.P("Use this for codes or abbreviations. Write one value = meaning per line; leave empty for ordinary measurements.",
                       className="metadata-field-help"),
                dcc.Textarea(id="metadata-value-meanings", placeholder="0 = Absent\n1 = Present", rows=3),
                html.Div([
                    html.Button("Save column description", id="save-data-metadata", className="upload-data-button", disabled=True),
                    html.Span("Save before choosing another column. Saved descriptions stay with the dataset."),
                ], className="metadata-save-row"),
            ], className="metadata-form"),
        ], className="metadata-editor"),
        html.Div([
            html.Div([html.Strong("Keep a copy of your data dictionary"),
                      html.P("Download the saved descriptions for every column as a JSON file. Dataset rows are not included.")]),
            html.Button("Export saved metadata", id="export-data-metadata", className="upload-data-button"),
            dcc.Download(id="data-metadata-download"),
        ], className="metadata-export"),
    ], id="data-manager-metadata", className="data-manager-tab metadata-workspace", style={"display": "none"})
