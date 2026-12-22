"""Persistent workspace for inspecting and documenting the active dataset."""
from dash import dcc, html
from .data_preview import data_preview_layout
from .metadata import metadata_layout
from .columns import columns_layout


def data_manager_layout():
    return html.Section([
        html.Div([html.H2("Data Manager"), html.Button("Back to plots", id="close-data-manager", className="upload-data-button")],
                 className="data-manager-heading"),
        html.P("Inspect and document the active dataset. Uploading a file replaces it."),
        html.Div(id="data-manager-empty", children="No dataset loaded. Use Data → Upload data to get started."),
        html.Div(id="data-manager-status", role="status"),
        dcc.Tabs(id="data-manager-tab", value="overview", mobile_breakpoint=0,
                 className="data-manager-tabs", parent_className="data-manager-tabs-container", children=[
            dcc.Tab(label=label, value=value, className="data-manager-nav-tab",
                    selected_className="data-manager-nav-tab--selected") for value, label in
            (("overview", "Overview"), ("preview", "Data Preview"), ("metadata", "Metadata"), ("columns", "Columns"))
        ]),
        html.Div([
            html.Div([
                html.H3("Overview"),
                html.Span("Dataset summary and tree association"),
            ], className="preview-heading"),
            html.Div([
                html.Span("ACTIVE DATASET", className="overview-eyebrow"),
                html.H3(id="data-manager-name"),
            ], className="overview-heading"),
            html.Div(id="data-manager-summary", className="overview-stats", role="group",
                     **{"aria-label": "Dataset statistics"}),
            html.Div([
                html.H4("Tree association"),
                html.Span("How your dataset connects to the phylogeny"),
            ], className="overview-section-heading"),
            html.Div(id="data-manager-association", className="overview-stats", role="group",
                     **{"aria-label": "Tree association statistics"}),
            html.Div([
                html.Div([
                    html.Label("Dataset name", htmlFor="dataset-name-input"),
                    html.Div([
                        dcc.Input(id="dataset-name-input", type="text", maxLength=200),
                        html.Button("Rename dataset", id="rename-dataset", className="upload-data-button"),
                    ], className="overview-rename"),
                ], className="overview-settings__name"),
                dcc.ConfirmDialogProvider(html.Button("Delete dataset", className="data-manager-danger"),
                    id="delete-dataset", message="Delete the active dataset and its metadata? This clears linked plots and selections."),
            ], className="overview-settings"),
        ], id="data-manager-overview", className="data-manager-tab data-overview"),
        data_preview_layout(),
        metadata_layout(),
        columns_layout(),
    ], id="data-manager-workspace", className="data-manager", style={"display": "none"})
