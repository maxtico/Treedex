"""Dash wiring for the active dataset; all mutations use one store writer."""
import json
from .layouts.data_overview import overview_cards, tree_leaf_button_state
from dash import Input, Output, State, ctx, dcc, html, no_update
from .data_manager import (apply_columns, association, dashboard_records, document_column,
                           dataset_frame, parse_upload, preview, remap_plot_options, FILTER_OPERATORS, missing_tree_leaves, matched_tree_leaves, tree_leaves_selected)


def register_data_callbacks(app, tree):
    leaves = [leaf.name for leaf in tree.leaves()] if tree is not None else []

    @app.callback(
        Output("data-manager-workspace", "style"), Output("plots-layout", "style"),
        Input("open-data-manager", "n_clicks", allow_optional=True), Input("close-data-manager", "n_clicks"),
        prevent_initial_call=True,
    )
    def activate_data_manager(open_clicks, close_clicks):
        if ctx.triggered_id == "open-data-manager" and not open_clicks:
            return no_update, no_update
        opened = ctx.triggered_id == "open-data-manager"
        return ({}, {"display": "none"}) if opened else ({"display": "none"}, {})

    def toggle_tree_group(clicks, dataset, selected, with_data):
        if not clicks or tree is None or not dataset or not dataset.get("tree_key"):
            return no_update
        group = (matched_tree_leaves if with_data else missing_tree_leaves)(dataset, leaves)
        if tree_leaves_selected(group, selected):
            lookup = {str(name).casefold() for name in group}
            return [name for name in (selected or []) if str(name).casefold() not in lookup]
        return group

    def tree_group_button(selected, dataset, with_data):
        available = tree is not None and bool(dataset and dataset.get("tree_key"))
        group = (matched_tree_leaves if with_data else missing_tree_leaves)(dataset, leaves)
        active = available and tree_leaves_selected(group, selected)
        state = tree_leaf_button_state(active, available, with_data)
        return tuple(state[key] for key in ("children", "className", "title", "aria-pressed", "aria-label", "style"))

    @app.callback(Output("selected-species", "data", allow_duplicate=True),
                  Input("highlight-missing-tree-leaves", "n_clicks", allow_optional=True),
                  State("dataset-store", "data"), State("selected-species", "data"), prevent_initial_call=True)
    def highlight_missing_tree_leaves(clicks, dataset, selected=None):
        return toggle_tree_group(clicks, dataset, selected, with_data=False)

    @app.callback(Output("selected-species", "data", allow_duplicate=True),
                  Input("highlight-matched-tree-leaves", "n_clicks", allow_optional=True),
                  State("dataset-store", "data"), State("selected-species", "data"), prevent_initial_call=True)
    def highlight_matched_tree_leaves(clicks, dataset, selected=None):
        return toggle_tree_group(clicks, dataset, selected, with_data=True)

    @app.callback(Output("highlight-missing-tree-leaves", "children"),
                  Output("highlight-missing-tree-leaves", "className"),
                  Output("highlight-missing-tree-leaves", "title"),
                  Output("highlight-missing-tree-leaves", "aria-pressed"),
                  Output("highlight-missing-tree-leaves", "aria-label"),
                  Output("highlight-missing-tree-leaves", "style"),
                  Input("selected-species", "data"), State("dataset-store", "data"), prevent_initial_call=True)
    def render_missing_tree_button(selected, dataset):
        return tree_group_button(selected, dataset, with_data=False)

    @app.callback(Output("highlight-matched-tree-leaves", "children"),
                  Output("highlight-matched-tree-leaves", "className"),
                  Output("highlight-matched-tree-leaves", "title"),
                  Output("highlight-matched-tree-leaves", "aria-pressed"),
                  Output("highlight-matched-tree-leaves", "aria-label"),
                  Output("highlight-matched-tree-leaves", "style"),
                  Input("selected-species", "data"), State("dataset-store", "data"), prevent_initial_call=True)
    def render_matched_tree_button(selected, dataset):
        return tree_group_button(selected, dataset, with_data=True)

    @app.callback(
        *[Output(f"data-manager-{tab}", "style") for tab in ("overview", "preview", "metadata", "columns")],
        Input("data-manager-tab", "value"),
    )
    def switch_data_tab(active):
        return tuple({} if tab == active else {"display": "none"} for tab in ("overview", "preview", "metadata", "columns"))

    @app.callback(
        Output("dataset-store", "data"), Output("data-manager-status", "children"),
        Input("upload-data", "contents", allow_optional=True), Input("rename-dataset", "n_clicks"),
        Input("delete-dataset", "submit_n_clicks"), Input("save-data-metadata", "n_clicks"),
        Input("apply-data-columns", "n_clicks"),
        State("upload-data", "filename", allow_optional=True), State("dataset-store", "data"), State("dataset-name-input", "value"),
        State("data-columns-editor", "data"), State("data-primary-key", "value"), State("data-tree-key", "value"),
        State("metadata-column", "value"), State("metadata-description", "value"), State("metadata-role", "value"),
        State("metadata-units", "value"), State("metadata-value-meanings", "value"), prevent_initial_call=True,
    )
    def edit_dataset(contents, rename, delete, metadata, columns, filename, dataset, name, column_rows, primary, key, metadata_column, description, role, units, definitions):
        trigger = ctx.triggered_id
        try:
            if trigger == "upload-data":
                if not contents:
                    return (no_update,) * 2
                updated = parse_upload(contents, filename)
                message = f"Loaded {filename}: {len(updated['records']):,} rows × {len(updated['columns'])} columns."
                return updated, message
            if not dataset:
                raise ValueError("Upload a dataset first.")
            if trigger == "delete-dataset":
                return None, "Dataset deleted."
            if trigger == "rename-dataset":
                if not name or not name.strip():
                    raise ValueError("Enter a dataset name.")
                updated = {**dataset, "name": name.strip()}
            elif trigger == "save-data-metadata":
                updated = document_column(dataset, metadata_column, description, role, units, definitions)
                col_name = next(c["name"] for c in dataset["columns"] if c["id"] == metadata_column)
                return updated, f"Description saved for {col_name}."
            elif trigger == "apply-data-columns":
                updated = apply_columns(dataset, column_rows, primary, key)
            else:
                return (no_update,) * 2
            return updated, "Changes saved."
        except (ValueError, TypeError, KeyError, UnicodeError, OverflowError) as exc:
            message = f"Could not apply changes: {exc}"
            return no_update, message

    @app.callback(Output("upload-data-status", "children"), Input("dataset-store", "data"),
                  Input("data-manager-status", "children"))
    def upload_status(dataset, message):
        return message or (f"Active dataset: {dataset['name']}" if dataset else "No dataset loaded.")

    @app.callback(
        Output("data-manager-empty", "style"), Output("data-manager-name", "children"),
        Output("data-manager-summary", "children"), Output("data-manager-association", "children"),
        Output("dataset-name-input", "value"),
        Output("data-columns-editor", "data"), Output("data-primary-key", "options"),
        Output("data-primary-key", "value"), Output("data-tree-key", "options"), Output("data-tree-key", "value"),
        Output("data-preview-table", "columns"), Output("data-preview-visible", "options"),
        Output("data-preview-visible", "value"),
        Input("dataset-store", "data"), State("selected-species", "data"),
    )
    def describe_dataset(dataset, selected=None):
        if not dataset:
            return {}, "No dataset", "", association(None, leaves), "", [], [], None, [], None, [], [], []
        frame = dataset_frame(dataset)
        columns = dataset["columns"]
        choices = [{"label": c["name"], "value": c["id"]} for c in columns]
        table_cols = [{"name": c["name"], "id": c["name"]} for c in columns]
        summary, tree_stats = overview_cards(dataset, frame, leaves, tree_loaded=tree is not None, selected_species=selected)
        return ({"display": "none"}, dataset["name"], summary, tree_stats, dataset["name"],
                columns, choices, dataset["primary_key"], choices, dataset["tree_key"], table_cols,
                [{"label": c["name"], "value": c["name"]} for c in columns],
                [c["name"] for c in columns if c["visible"]])

    @app.callback(Output("columns-validation", "children"), Output("columns-validation", "className"),
                  Input("validate-data-columns", "n_clicks"), State("dataset-store", "data"),
                  State("data-columns-editor", "data"), State("data-primary-key", "value"), State("data-tree-key", "value"),
                  prevent_initial_call=True)
    def validate_column_changes(clicks, dataset, edits, primary, key):
        if not clicks:
            return no_update, no_update
        try:
            apply_columns(dataset, edits, primary, key)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            return str(exc), "columns-validation is-invalid"
        return "All column changes are valid. Click Apply column changes to save them.", "columns-validation is-valid"

    @app.callback(Output("metadata-column", "options"), Output("metadata-column", "value"),
                  Input("dataset-store", "data"), State("metadata-column", "value"))
    def metadata_column_choices(dataset, current):
        options = [{"label": c["name"], "value": c["id"]} for c in (dataset or {}).get("columns", [])]
        return options, current if current in {o["value"] for o in options} else (options[0]["value"] if options else None)

    @app.callback(Output("metadata-column-name", "children"), Output("metadata-column-facts", "children"),
                  Output("metadata-column-examples", "children"), Output("metadata-description", "value"),
                  Output("metadata-role", "value"), Output("metadata-units", "value"),
                  Output("metadata-value-meanings", "value"), Output("save-data-metadata", "disabled"),
                  Input("dataset-store", "data"), Input("metadata-column", "value"))
    def show_metadata_column(dataset, column_id):
        col = next((c for c in (dataset or {}).get("columns", []) if c["id"] == column_id), None)
        if col is None:
            return "No column selected", [], "Choose a column after uploading a dataset.", "", "variable", "", "", True
        series = dataset_frame(dataset)[col["name"]]
        facts = []
        for label, value in (("Data type", col["dtype"].title()), ("Missing values", f"{series.isna().sum():,}"),
                             ("Distinct values", f"{series.nunique():,}")):
            facts.append(html.Div([html.Dt(label), html.Dd(value)]))
        examples = " · ".join(str(v) for v in series.dropna().drop_duplicates().head(3)) or "No nonmissing values"
        definitions = json.loads(col.get("values") or "{}")
        meanings = "\n".join(f"{key} = {value}" for key, value in definitions.items())
        return col["name"], facts, examples, col["description"], col["role"], col["units"], meanings, False

    @app.callback(Output("data-filter-column", "options"), Output("data-filter-column", "value"),
                  Input("dataset-store", "data"), State("data-filter-column", "value"))
    def preview_filter_columns(dataset, current):
        options = [{"label": c["name"], "value": c["id"]} for c in (dataset or {}).get("columns", [])]
        valid = {o["value"] for o in options}
        return options, current if current in valid else (options[0]["value"] if options else None)

    @app.callback(Output("data-filter-operator", "options"), Output("data-filter-operator", "value"),
                  Input("data-filter-column", "value"), Input("dataset-store", "data"), State("data-filter-operator", "value"))
    def preview_filter_conditions(column, dataset, current):
        dtype = next((c["dtype"] for c in (dataset or {}).get("columns", []) if c["id"] == column), None)
        options = [{"label": label, "value": key} for key, label in FILTER_OPERATORS.items()
                   if key not in ("gt", "lt") or dtype in ("integer", "number", "datetime")]
        return options, current if current in {o["value"] for o in options} else "contains"

    @app.callback(Output("data-filter-value", "disabled"), Input("data-filter-operator", "value"))
    def disable_filter_value(operator):
        return operator in ("missing", "present")

    @app.callback(Output("data-preview-filter", "data"), Output("data-filter-status", "children"),
                  Output("data-filter-value", "value"),
                  Input("apply-preview-filter", "n_clicks"), Input("clear-preview-filter", "n_clicks"),
                  Input("dataset-store", "data"), State("data-filter-column", "value"),
                  State("data-filter-operator", "value"), State("data-filter-value", "value"),
                  State("data-preview-filter", "data"), prevent_initial_call=True)
    def apply_preview_filter(apply, clear, dataset, column, operator, value, current):
        if ctx.triggered_id == "clear-preview-filter" or not dataset:
            return None, "", ""
        if ctx.triggered_id == "dataset-store":
            if not current:
                return no_update, no_update, no_update
            proposed = current
        else:
            if not column:
                return no_update, "Choose a column to filter.", no_update
            proposed = {"filter_column": column, "filter_operator": operator, "filter_value": value}
        try:
            preview(dataset, size=1, **proposed)
        except ValueError as exc:
            # Keep the last valid filter when a new draft is invalid. If the
            # dataset changed, discard any saved filter that no longer works.
            return (None if ctx.triggered_id == "dataset-store" else no_update), str(exc), no_update
        name = next(c["name"] for c in dataset["columns"] if c["id"] == proposed["filter_column"])
        label = FILTER_OPERATORS[proposed["filter_operator"]].lower()
        suffix = "" if proposed["filter_operator"] in ("missing", "present") else f" {proposed['filter_value']}"
        return proposed, f"Active filter: {name} · {label}{suffix}", no_update

    @app.callback(
        Output("data-preview-table", "data"), Output("data-preview-pagination", "max_value"),
        Output("data-preview-count", "children"), Output("data-preview-empty", "children"),
        Output("data-preview-table", "page_size"),
        Input("dataset-store", "data"), Input("data-preview-pagination", "active_page"),
        Input("data-preview-table", "sort_by"), Input("data-preview-filter", "data"),
        Input("data-preview-page-size", "value"),
    )
    def preview_dataset(dataset, page, sort, filters, size):
        names = {c["name"] for c in (dataset or {}).get("columns", [])}
        sort = [s for s in (sort or []) if s["column_id"] in names]
        size = size if size in (10, 25, 50, 100) else 10
        try:
            rows, pages, total = preview(dataset, (page or 1) - 1, size, sort, **(filters or {}))
        except ValueError as exc:
            return [], 1, "0 rows", str(exc), size
        start = min(max((page or 1) - 1, 0), pages - 1) * size + 1 if total else 0
        end = start + len(rows) - 1 if rows else 0
        count = f"Showing {start:,}–{end:,} of {total:,} rows"
        original = len((dataset or {}).get("records", []))
        if original != total:
            count += f" (filtered from {original:,})"
        empty = "" if rows else ("No rows match this filter." if dataset else "Upload a dataset to preview its rows.")
        return rows, pages, count, empty, size

    @app.callback(Output("data-preview-table", "hidden_columns"),
                  Input("data-preview-visible", "value"), State("data-preview-table", "columns"))
    def visible_columns(visible, columns):
        return [c["id"] for c in (columns or []) if c["id"] not in (visible or [])]

    @app.callback(Output("data-preview-pagination", "active_page"),
                  Input("dataset-store", "data"), Input("data-preview-filter", "data"),
                  Input("data-preview-table", "sort_by"), Input("data-preview-page-size", "value"),
                  prevent_initial_call=True)
    def reset_preview_page(*_):
        return 1

    @app.callback(Output("data-metadata-download", "data"), Input("export-data-metadata", "n_clicks"),
                  State("dataset-store", "data"), prevent_initial_call=True)
    def export_metadata(clicks, dataset):
        if not dataset:
            return no_update
        return dcc.send_string(json.dumps({k: v for k, v in dataset.items() if k != "records"}, indent=2), "metadata.json")

    @app.callback(
        Output("dashboard-data", "data"),
        Output("selected-species", "data", allow_duplicate=True),
        Output("plot-instances", "data", allow_duplicate=True),
        Output("dataset-schema", "data"),
        Output("scatter-options-store", "data", allow_duplicate=True),
        Output("pie-options-store", "data", allow_duplicate=True),
        Output("basic-options-store", "data", allow_duplicate=True),
        Output("hierarchy-options-store", "data", allow_duplicate=True),
        Input("dataset-store", "data"), State("dashboard-data", "data"), State("selected-species", "data"),
        State("dataset-schema", "data"), State("plot-instances", "data"),
        State("scatter-options-store", "data"), State("pie-options-store", "data"),
        State("basic-options-store", "data"), State("hierarchy-options-store", "data"),
        prevent_initial_call=True,
    )
    def synchronize_dataset(dataset, current_rows, selected, previous_schema=None, instances=None,
                            scatter=None, pie=None, basics=None, hierarchies=None):
        rows, _ = dashboard_records(dataset)
        schema = (dataset or {}).get("columns", [])
        old_names = {c["id"]: c["name"] for c in (previous_schema or [])}
        renames = {old_names[c["id"]]: c["name"] for c in schema
                   if c["id"] in old_names and old_names[c["id"]] != c["name"]}
        plots = no_update
        stores = (no_update,) * 4
        if renames:
            plots = [{**p, "options": remap_plot_options(p.get("options"), renames)} for p in (instances or [])]
            stores = (remap_plot_options(scatter, renames), remap_plot_options(pie, renames),
                      {k: remap_plot_options(v, renames) for k, v in (basics or {}).items()},
                      {k: remap_plot_options(v, renames) for k, v in (hierarchies or {}).items()})
        if not dataset:
            plots = [{"id": "plot_1", "type": None, "options": {}, "visible": True, "pinned": False}]
            stores = ({}, {}, {}, {})
        if rows == (current_rows or []):
            return no_update, no_update, plots, schema, *stores
        return rows, [], plots, schema, *stores
