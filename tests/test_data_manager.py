"""Dataset validation, persistence, synchronization and 20k-row preview coverage."""
import base64
from copy import deepcopy
import json
from time import perf_counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import pandas as pd
from dash import Dash, no_update
import plotly.graph_objects as go
from treedex.data_manager import (make_dataset, apply_metadata, apply_columns, dataset_frame,
                                  dashboard_records, parse_upload, preview, association)
from treedex.data_callbacks import register_data_callbacks
from treedex.callbacks import register_callbacks
from treedex.layouts.main_layout import make_layout


class DataManagerTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame({'Species': ['a', 'b', 'c'], 'X': ['1', '2', None], 'Group': ['red', 'blue', 'red']})
        self.dataset = make_dataset(self.frame)
        self.app = Dash(__name__, suppress_callback_exceptions=True)
        self.app.layout = make_layout(self.frame, go.Figure())
        register_callbacks(self.app, self.frame, self.frame)
        register_data_callbacks(self.app, None)
        self.callbacks = {v['callback'].__wrapped__.__name__: v['callback'].__wrapped__
                          for v in self.app.callback_map.values() if 'callback' in v}

    def edit(self, trigger, dataset=None, **kwargs):
        with patch('treedex.data_callbacks.ctx', SimpleNamespace(triggered_id=trigger)):
            return self.callbacks['edit_dataset'](
                kwargs.get('contents'), 1, 1, 1, 1, kwargs.get('filename'),
                self.dataset if dataset is None else dataset, kwargs.get('name'),
                kwargs.get('columns', self.dataset['columns']), kwargs.get('primary'), kwargs.get('key', 'Species'),
                kwargs.get('metadata_column', 'X'), kwargs.get('description', ''), kwargs.get('role', 'variable'),
                kwargs.get('units', ''), kwargs.get('definitions', ''))

    def test_metadata_saved_exported_and_preserved_through_navigation(self):
        saved, message = self.edit('save-data-metadata', description='Body size', units='kg', role='measure', definitions='1 = Small')
        self.assertIn('Description saved for X', message)
        self.callbacks['switch_data_tab']('preview')
        self.callbacks['switch_data_tab']('metadata')
        restored = self.callbacks['show_metadata_column'](saved, 'X')
        self.assertEqual(restored[3], 'Body size')
        self.assertEqual(restored[5], 'kg')
        self.assertEqual(restored[6], '1 = Small')
        self.assertFalse(restored[-1])
        self.assertEqual(self.callbacks['show_metadata_column'](saved, 'Group')[3], '')
        exported = self.callbacks['export_metadata'](1, saved)
        self.assertEqual(json.loads(json.loads(exported['content'])['columns'][1]['values']), {'1': 'Small'})
        self.assertNotIn('records', json.loads(exported['content']))
        self.assertEqual(self.dataset['columns'][1]['description'], '')
        self.assertEqual(saved['records'], self.dataset['records'])
        for definitions in ('missing separator', '0 = Absent\n0 = Present', '1 = '):
            with self.subTest(definitions=definitions):
                result, message = self.edit('save-data-metadata', definitions=definitions)
                self.assertIs(result, no_update)
                self.assertIn('Value meanings', message)
        self.assertTrue(self.callbacks['show_metadata_column'](None, None)[-1])
        renamed = deepcopy(saved)
        renamed['columns'][1]['name'] = 'Body mass'
        self.assertEqual(self.callbacks['metadata_column_choices'](renamed, 'X')[1], 'X')
        self.assertEqual(self.callbacks['show_metadata_column'](renamed, 'X')[3], 'Body size')

    def test_atomic_conversion_duplicate_names_and_identifiers(self):
        edits = deepcopy(self.dataset['columns'])
        edits[1].update(dtype='integer', name='Mass')
        saved = apply_columns(self.dataset, edits, 'Species', 'Species')
        self.assertEqual(str(dataset_frame(saved)['Mass'].dtype), 'Int64')
        self.assertEqual(saved['records'][0]['Mass'], 1)
        self.assertIsNone(saved['records'][2]['Mass'])
        self.assertIn('X', self.dataset['records'][0])
        for change in ({'dtype': 'boolean'}, {'name': 'Species'}, {'position': 1}, {'position': 1.5}):
            invalid = deepcopy(self.dataset['columns'])
            invalid[1].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                apply_columns(self.dataset, invalid, None, 'Species')
        for primary in ('X', 'Group'):
            with self.assertRaises(ValueError):
                apply_columns(self.dataset, self.dataset['columns'], primary, 'Species')
        fractional = make_dataset(pd.DataFrame({'Species': ['a'], 'X': [1.5]}))
        fractional['columns'][1]['dtype'] = 'integer'
        with self.assertRaises((ValueError, TypeError)):
            dataset_frame(fractional)

    def test_columns_validate_and_apply_names_types_roles_order_visibility_and_keys(self):
        original = deepcopy(self.dataset)
        edits = deepcopy(self.dataset['columns'])
        edits[0].update(name='Taxon', position=3)
        edits[1].update(name='Mass', dtype='integer', role='measure', position=1, visible=False)
        edits[2].update(role='category', position=2)
        message, css = self.callbacks['validate_column_changes'](1, self.dataset, edits, 'Species', 'Species')
        self.assertIn('valid', message)
        self.assertEqual(css, 'columns-validation is-valid')
        self.assertEqual(self.dataset, original)
        saved, message = self.edit('apply-data-columns', columns=edits, primary='Species', key='Species')
        self.assertEqual(message, 'Changes saved.')
        self.assertEqual([c['name'] for c in saved['columns']], ['Mass', 'Group', 'Taxon'])
        self.assertEqual([c['role'] for c in saved['columns']], ['measure', 'category', 'tree-key'])
        self.assertEqual(saved['records'][0]['Mass'], 1)
        self.assertEqual((saved['primary_key'], saved['tree_key']), ('Species', 'Species'))
        self.assertNotIn('Mass', self.callbacks['describe_dataset'](saved)[-1])
        self.assertEqual(self.callbacks['show_metadata_column'](saved, 'X')[4], 'measure')
        projected, _ = dashboard_records(saved)
        self.assertEqual(projected[0]['Species'], 'a')
        edits[1]['dtype'] = 'boolean'
        message, css = self.callbacks['validate_column_changes'](1, self.dataset, edits, None, 'Species')
        self.assertEqual(css, 'columns-validation is-invalid')
        self.assertIn('Mass', message)
        rejected, _ = self.edit('apply-data-columns', columns=edits)
        self.assertIs(rejected, no_update)
        self.assertEqual(self.dataset, original)

    def test_column_conversions_and_identifier_validation(self):
        frame = pd.DataFrame({'Species': ['a', 'b', 'c'], 'Flag': [1.0, 0.0, None],
                              'Date': ['2026-01-01', '2026-02-01', None], 'Code': ['01', '1', '2']})
        dataset = make_dataset(frame)
        edits = deepcopy(dataset['columns'])
        edits[1]['dtype'] = 'boolean'
        edits[2]['dtype'] = 'datetime'
        saved = apply_columns(dataset, edits, 'Species', 'Species')
        self.assertEqual([row['Flag'] for row in saved['records']], [True, False, None])
        self.assertEqual(str(dataset_frame(saved)['Date'].dtype), 'datetime64[ns]')
        edits[3]['dtype'] = 'integer'
        with self.assertRaisesRegex(ValueError, 'unique'):
            apply_columns(dataset, edits, 'Code', 'Species')
        for key in ('primary', 'tree'):
            blank = make_dataset(pd.DataFrame({'Species': ['a', ' ']}))
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'blank'):
                apply_columns(blank, blank['columns'], 'Species' if key == 'primary' else None,
                              'Species' if key == 'tree' else None)
        invalid = deepcopy(edits)
        invalid[0]['role'] = 'unsupported'
        with self.assertRaisesRegex(ValueError, 'role'):
            apply_columns(dataset, invalid, None, 'Species')

    def test_tree_key_rename_order_visibility_and_dashboard_sync(self):
        edits = deepcopy(self.dataset['columns'])
        edits[0].update(name='Taxon', position=3)
        edits[1].update(position=1, visible=False)
        edits[2]['position'] = 2
        saved = apply_columns(self.dataset, edits, 'Species', 'Species')
        self.assertEqual([c['name'] for c in saved['columns']], ['X', 'Group', 'Taxon'])
        rows, columns = dashboard_records(saved)
        self.assertEqual([r['Species'] for r in rows], ['a', 'b', 'c'])
        self.assertEqual(rows[0]['Taxon'], 'a')
        self.assertIn('2 / 3 rows matched', association(saved, ['a', 'b', 'd']))
        synced = self.callbacks['synchronize_dataset'](saved, self.dataset['records'], ['a'])
        self.assertEqual(synced[0], rows)
        self.assertEqual(synced[1], [])
        self.assertNotIn('X', self.callbacks['describe_dataset'](saved)[-1])

    def test_renaming_preserves_built_plot_and_draft_column_references(self):
        edits = deepcopy(self.dataset['columns'])
        edits[1]['name'] = 'Mass'
        saved = apply_columns(self.dataset, edits, None, 'Species')
        options = {'x': 'X', 'y': ['X'], 'hover_data': ['X'], 'title': 'X', 'labels': '{"X": "Weight"}'}
        synced = self.callbacks['synchronize_dataset'](
            saved, self.dataset['records'], [], self.dataset['columns'],
            [{'id': 'plot_1', 'type': 'scatter', 'options': options}], options, {}, {'bar': options}, {})
        self.assertEqual(synced[2][0]['options']['x'], 'Mass')
        self.assertEqual(synced[4]['hover_data'], ['Mass'])
        self.assertEqual(synced[6]['bar']['y'], ['Mass'])
        self.assertEqual(synced[4]['title'], 'X')
        self.assertEqual(json.loads(synced[4]['labels']), {'Mass': 'Weight'})

    def test_delete_clears_linked_state_and_does_not_restore_initial_data(self):
        deleted, message = self.edit('delete-dataset')
        self.assertIsNone(deleted)
        rows, selected, plots = self.callbacks['synchronize_dataset'](deleted, self.dataset['records'], ['a'])[:3]
        self.assertEqual((rows, selected), ([], []))
        self.assertIsNone(plots[0]['type'])
        rendered = self.callbacks['render_managed_plots'](plots, [], [])
        self.assertIn('No dataset loaded', rendered.children)
        self.assertEqual(self.callbacks['describe_dataset'](None)[0], {})

    def test_csv_tsv_txt_uploads_and_datasets_without_species(self):
        for name, text in [('a.csv', 'Taxon,X\na,1\nb,2'), ('a.tsv', 'Taxon\tX\na\t1\nb\t2'), ('a.txt', 'Taxon;X\na;1\nb;2')]:
            contents = 'data:text/plain;base64,' + base64.b64encode(text.encode()).decode()
            saved, message = self.edit('upload-data', contents=contents, filename=name)
            self.assertEqual(len(saved['records']), 2)
            self.assertIsNone(saved['tree_key'])
            self.assertEqual(saved['columns'][1]['dtype'], 'integer')
            linked = apply_columns(saved, saved['columns'], 'Taxon', 'Taxon')
            self.assertEqual(dashboard_records(linked)[0][1]['Species'], 'b')
        with self.assertRaises(ValueError):
            make_dataset(pd.DataFrame([[1, 2]], columns=['X', ' X ']))
        failed, message = self.edit('upload-data', contents='data:;base64,bad', filename='a.csv')
        self.assertIs(failed, no_update)

    def test_rename_and_metadata_changes_keep_selection(self):
        renamed, _ = self.edit('rename-dataset', name='Measurements')
        self.assertEqual(renamed['name'], 'Measurements')
        result = self.callbacks['synchronize_dataset'](renamed, dashboard_records(renamed)[0], ['b'])
        self.assertIs(result[0], no_update)
        self.assertIs(result[1], no_update)

    def test_converted_data_builds_plots_and_selection_follows_renamed_tree_key(self):
        edits = deepcopy(self.dataset['columns'])
        edits[0]['name'] = 'Taxon'
        edits[1].update(name='Mass', dtype='integer')
        dataset = apply_columns(self.dataset, edits, None, 'Species')
        rows, _ = dashboard_records(dataset)
        with patch('treedex.callbacks.ctx', SimpleNamespace(triggered_id='build-scatter-plot')):
            instances, error, built = self.callbacks['build_plot'](
                scatter_clicks=1, pie_clicks=0, basic_clicks=0, selected_species=[],
                scatter_options={'x': 'Mass', 'y': 'Mass'}, pie_options={}, table_data=rows,
                built_plot=None, instances=[{'id': 'plot_1', 'type': None}], active_id='plot_1',
                pie_values=[], pie_ids=[], scatter_values=[], scatter_ids=[], selected_plot_type='scatter',
                basic_options={}, basic_values=[], basic_ids=[])
        self.assertEqual(error, '')
        self.assertEqual(built['options']['x'], 'Mass')
        cards = self.callbacks['render_managed_plots'](instances, ['b'], rows)
        figure = cards[0].children[1].children.figure
        self.assertEqual(list(figure.data[0].x)[:2], [1, 2])
        with patch('treedex.callbacks.ctx', SimpleNamespace(triggered_id='tree-graph')):
            selected = self.callbacks['synchronize_selection'](
                {'points': [{'customdata': {'leaf_names': ['b']}}]}, [], rows, [])
        self.assertEqual(selected, ['b'])

    def test_json_serialization_preserves_precision_dates_and_nulls(self):
        frame = pd.DataFrame({'Species': ['a', 'b'], 'Measurement': [1.2345678901234567, None],
                              'Date': pd.to_datetime(['2026-01-01', None])})
        dataset = make_dataset(frame)
        self.assertEqual(dataset['records'][0]['Measurement'], frame.Measurement[0])
        self.assertIsNone(dataset['records'][1]['Measurement'])
        self.assertIsNone(dataset['records'][1]['Date'])
        self.assertEqual(dataset_frame(dataset).Date[0], frame.Date[0])
        json.dumps(dataset, allow_nan=False)

    def test_missing_tree_card_selects_unrepresented_species_in_both_shapes(self):
        from ete4 import PhyloTree
        from treedex.app import create_app
        from treedex.layouts.data_overview import overview_cards
        from treedex.data_manager import missing_tree_leaves
        frame = pd.DataFrame({'Species': ['A', 'b'], 'X': [1, 2]})
        tree = PhyloTree('(a:1,b:1,c:1):0;')
        app = create_app(frame, tree)
        callbacks = {v['callback'].__wrapped__.__name__: v['callback'].__wrapped__
                     for v in app.callback_map.values() if 'callback' in v}
        dataset = make_dataset(frame)
        card = overview_cards(dataset, frame, ['a', 'b', 'c'])[1][-1]
        self.assertEqual(card.to_plotly_json()['type'], 'Div')
        button = card.children[-1].children[-1]
        self.assertEqual(button.to_plotly_json()['type'], 'Button')
        self.assertEqual(button.id, 'highlight-missing-tree-leaves')
        self.assertEqual(button.children, 'Show')
        self.assertFalse(button.disabled)
        self.assertIs(callbacks['highlight_missing_tree_leaves'](0, dataset), no_update)
        selected = callbacks['highlight_missing_tree_leaves'](1, dataset)
        self.assertEqual(selected, ['c'])
        for shape in ('rectangular', 'circular'):
            figure = callbacks['render_tree_shape']({'shape': shape}, selected)[0]
            highlighted = []
            for trace in figure.data:
                nodes = getattr(trace, 'customdata', None)
                if not nodes or 'markers' not in (getattr(trace, 'mode', '') or ''):
                    continue
                for node, color in zip(nodes, trace.marker.color):
                    if isinstance(node, dict) and color == '#b3004b':
                        highlighted.append(node['name'])
            self.assertEqual(highlighted, ['c'])
        hide_state = callbacks['render_missing_tree_button'](selected, dataset)
        self.assertEqual(hide_state[0], 'Hide')
        self.assertIn('overview-stat__show--active', hide_state[1])
        self.assertEqual(hide_state[3], 'true')
        self.assertEqual(hide_state[5]['--control-accent'], '#347fc4')
        self.assertEqual(hide_state[5]['--control-accent-dark'], '#2564a3')
        hidden = callbacks['highlight_missing_tree_leaves'](2, dataset, selected)
        self.assertEqual(hidden, [])
        show_state = callbacks['render_missing_tree_button'](hidden, dataset)
        self.assertEqual(show_state[0], 'Show')
        self.assertNotIn('overview-stat__show--active', show_state[1])
        self.assertEqual(show_state[3], 'false')
        self.assertEqual(show_state[5], {})
        for shape in ('rectangular', 'circular'):
            figure = callbacks['render_tree_shape']({'shape': shape}, hidden)[0]
            for trace in figure.data:
                if 'markers' in (getattr(trace, 'mode', '') or ''):
                    self.assertNotIn('#b3004b', trace.marker.color or [])
        self.assertEqual(callbacks['highlight_missing_tree_leaves'](3, dataset, hidden), ['c'])
        self.assertEqual(callbacks['highlight_missing_tree_leaves'](2, dataset, ['a', 'C']), ['a'])
        # Refreshing the cards must preserve Hide when those leaves remain selected.
        refreshed = callbacks['describe_dataset'](dataset, selected)[3][-1].children[-1].children[-1]
        self.assertEqual(refreshed.children, 'Hide')
        self.assertEqual(refreshed.style['--control-accent'], '#347fc4')
        self.assertIn('overview-stat__show--active', refreshed.className)
        self.assertEqual(callbacks['render_missing_tree_button'](['a'], dataset)[0], 'Show')
        edits = deepcopy(dataset['columns'])
        edits[0]['name'] = 'Taxon'
        renamed = apply_columns(dataset, edits, None, 'Species')
        self.assertEqual(callbacks['highlight_missing_tree_leaves'](1, renamed), ['c'])
        self.assertEqual(missing_tree_leaves(dataset, ['c', 'C', 'b']), ['c'])
        complete = make_dataset(pd.DataFrame({'Species': ['a', 'b', 'c']}))
        self.assertEqual(callbacks['highlight_missing_tree_leaves'](1, complete), [])
        unlinked = apply_columns(dataset, dataset['columns'], None, None)
        self.assertIs(callbacks['highlight_missing_tree_leaves'](1, unlinked), no_update)
        self.assertTrue(overview_cards(unlinked, frame, ['a', 'b', 'c'])[1][-1].children[-1].children[-1].disabled)

    def test_matched_rows_show_hide_highlights_unique_associated_tree_leaves(self):
        from ete4 import PhyloTree
        from treedex.app import create_app
        from treedex.data_manager import matched_tree_leaves
        from treedex.layouts.data_overview import overview_cards
        frame = pd.DataFrame({'Species': ['A', 'a', 'b', 'unknown'], 'X': [1, 2, 3, 4]})
        tree = PhyloTree('(a:1,b:1,c:1,d:1):0;')
        app = create_app(frame, tree)
        callbacks = {v['callback'].__wrapped__.__name__: v['callback'].__wrapped__
                     for v in app.callback_map.values() if 'callback' in v}
        dataset = make_dataset(frame)
        self.assertEqual(matched_tree_leaves(dataset, ['a', 'A', 'b', 'c', 'd']), ['a', 'b'])
        card = overview_cards(dataset, frame, ['a', 'b', 'c', 'd'])[1][1]
        button = card.children[-1].children[-1]
        self.assertEqual(button.id, 'highlight-matched-tree-leaves')
        self.assertEqual(button.children, 'Show')
        self.assertIn('with data', button.title)
        self.assertIs(callbacks['highlight_matched_tree_leaves'](0, dataset), no_update)
        selected = callbacks['highlight_matched_tree_leaves'](1, dataset, ['c', 'd'])
        self.assertEqual(selected, ['a', 'b'])
        hide = callbacks['render_matched_tree_button'](selected, dataset)
        self.assertEqual(hide[0], 'Hide')
        self.assertEqual(hide[5]['--control-accent'], '#347fc4')
        self.assertEqual(callbacks['render_missing_tree_button'](selected, dataset)[0], 'Show')
        for shape in ('rectangular', 'circular'):
            figure = callbacks['render_tree_shape']({'shape': shape}, selected)[0]
            highlighted = []
            for trace in figure.data:
                nodes = getattr(trace, 'customdata', None)
                if not nodes or 'markers' not in (getattr(trace, 'mode', '') or ''):
                    continue
                highlighted += [node['name'] for node, color in zip(nodes, trace.marker.color)
                                if isinstance(node, dict) and color == '#b3004b']
            self.assertEqual(highlighted, ['a', 'b'])
        hidden = callbacks['highlight_matched_tree_leaves'](2, dataset, selected)
        self.assertEqual(hidden, [])
        self.assertEqual(callbacks['render_matched_tree_button'](hidden, dataset)[0], 'Show')
        self.assertEqual(callbacks['render_matched_tree_button'](hidden, dataset)[5], {})
        self.assertEqual(callbacks['highlight_matched_tree_leaves'](2, dataset, ['A', 'b', 'c']), ['c'])
        refreshed = callbacks['describe_dataset'](dataset, selected)[3][1].children[-1].children[-1]
        self.assertEqual(refreshed.children, 'Hide')
        self.assertEqual(refreshed.style['--control-accent'], '#347fc4')
        edits = deepcopy(dataset['columns'])
        edits[0]['name'] = 'Taxon'
        renamed = apply_columns(dataset, edits, None, 'Species')
        self.assertEqual(callbacks['highlight_matched_tree_leaves'](1, renamed), ['a', 'b'])
        unlinked = apply_columns(dataset, dataset['columns'], None, None)
        self.assertEqual(matched_tree_leaves(unlinked, ['a', 'b']), [])
        self.assertIs(callbacks['highlight_matched_tree_leaves'](1, unlinked), no_update)

    def test_preview_search_sort_and_20000_rows(self):
        big = make_dataset(pd.DataFrame({'Species': [f's{i}' for i in range(20000)], 'X': range(20000),
                                        'Group': ['a', 'b'] * 10000}))
        start = perf_counter()
        rows, pages, total = preview(big, 1, filter_column='Group', filter_value='b', sort=[{'column_id': 'X', 'direction': 'desc'}])
        elapsed = perf_counter() - start
        self.assertEqual((len(rows), pages, total), (50, 200, 10000))
        self.assertEqual(rows[0]['X'], 19899)
        self.assertLess(len(json.dumps(rows)), 6000)
        self.assertLess(elapsed, 2.0)
        self.assertEqual(preview(big, filter_column='Group', filter_value='[')[2], 0)
        print(f'\n20,000-row search/sort/page: {elapsed:.3f}s; page payload {len(json.dumps(rows)):,} bytes')

    def test_preview_filters_only_selected_column_and_handles_missing_values(self):
        rows, _, total = preview(self.dataset, filter_column='Group', filter_value='B', filter_operator='contains')
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]['Species'], 'b')
        self.assertEqual(preview(self.dataset, filter_column='Species', filter_value='blue')[2], 0)
        self.assertEqual(preview(self.dataset, filter_column='X', filter_operator='missing')[0][0]['Species'], 'c')
        self.assertEqual(preview(self.dataset, filter_column='X', filter_operator='present')[2], 2)
        self.assertEqual(preview(self.dataset, filter_column='Group', filter_operator='equals', filter_value='RED')[2], 2)
        edits = deepcopy(self.dataset['columns'])
        edits[1].update(name='Mass', dtype='number')
        saved = apply_columns(self.dataset, edits, None, 'Species')
        self.assertEqual(preview(saved, filter_column='X', filter_operator='gt', filter_value='1')[0][0]['Species'], 'b')
        self.assertEqual(preview(saved, filter_column='X', filter_operator='equals', filter_value='1.0')[2], 1)
        for overrides in ({'filter_column': 'absent'}, {'filter_column': 'X', 'filter_value': ''},
                          {'filter_column': 'Group', 'filter_operator': 'gt', 'filter_value': 'red'},
                          {'filter_column': 'X', 'filter_operator': 'gt', 'filter_value': 'oops'}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                preview(saved, **overrides)
        dates = make_dataset(pd.DataFrame({'Date': pd.to_datetime(['2026-01-01', '2026-03-01'])}))
        self.assertEqual(preview(dates, filter_column='Date', filter_operator='lt', filter_value='2026-02-01')[2], 1)

    def test_preview_apply_clear_pagination_and_invalid_filter(self):
        callback = self.callbacks['apply_preview_filter']
        with patch('treedex.data_callbacks.ctx', SimpleNamespace(triggered_id='apply-preview-filter')):
            saved, message, _ = callback(1, 0, self.dataset, 'Group', 'equals', 'red', None)
            self.assertEqual(saved['filter_column'], 'Group')
            self.assertIn('Active filter: Group', message)
            rejected, error, _ = callback(1, 0, self.dataset, 'Group', 'gt', 'red', saved)
            self.assertIs(rejected, no_update)
            self.assertIn('numeric or date', error)
        with patch('treedex.data_callbacks.ctx', SimpleNamespace(triggered_id='clear-preview-filter')):
            cleared, _, value = callback(1, 1, self.dataset, 'Group', 'equals', 'red', saved)
            self.assertIsNone(cleared)
            self.assertEqual(value, '')
        big = make_dataset(pd.DataFrame({'Species': [f's{i}' for i in range(125)], 'X': range(125)}))
        rows, pages, count, empty, size = self.callbacks['preview_dataset'](big, 3, [], None, 50)
        self.assertEqual((len(rows), pages, empty, size), (25, 3, '', 50))
        self.assertIn('101–125 of 125', count)
        filters = {'filter_column': 'X', 'filter_operator': 'gt', 'filter_value': '120'}
        rows, pages, count, _, _ = self.callbacks['preview_dataset'](big, 1, [], filters, 10)
        self.assertEqual(len(rows), 4)
        self.assertIn('filtered from 125', count)
        filters['filter_value'] = '1000'
        self.assertEqual(self.callbacks['preview_dataset'](big, 1, [], filters, 10)[3], 'No rows match this filter.')
        self.assertEqual(self.callbacks['reset_preview_page'](), 1)
        options, operator = self.callbacks['preview_filter_conditions']('Group', self.dataset, 'gt')
        self.assertNotIn('gt', [o['value'] for o in options])
        self.assertEqual(operator, 'contains')

    def test_http_layout_and_dataset_mutation(self):
        client = self.app.server.test_client()
        for url in ('/', '/_dash-layout', '/_dash-dependencies'):
            self.assertEqual(client.get(url).status_code, 200)
        output, spec = next((k,v) for k,v in self.app.callback_map.items()
                            if 'callback' in v and v['callback'].__wrapped__.__name__ == 'edit_dataset')
        values = {'upload-data.contents': None, 'rename-dataset.n_clicks': 1,
                  'delete-dataset.submit_n_clicks': None, 'save-data-metadata.n_clicks': None,
                  'apply-data-columns.n_clicks': None, 'upload-data.filename': None,
                  'dataset-store.data': self.dataset, 'dataset-name-input.value': 'Renamed via HTTP',
                  'data-columns-editor.data': self.dataset['columns'], 'metadata-column.value': 'X',
                  'metadata-description.value': '', 'metadata-role.value': 'variable',
                  'metadata-units.value': '', 'metadata-value-meanings.value': '',
                  'data-primary-key.value': None, 'data-tree-key.value': 'Species'}
        def entry(item):
            return {'id': item['id'], 'property': item['property'], 'value': values[item['id'] + '.' + item['property']]}
        response = client.post('/_dash-update-component', json={
            'output': output, 'outputs': [{'id': o.component_id, 'property': o.component_property} for o in spec['output']],
            'inputs': [entry(x) for x in spec['inputs']], 'state': [entry(x) for x in spec['state']],
            'changedPropIds': ['rename-dataset.n_clicks']})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.json['response']['dataset-store']['data']['name'], 'Renamed via HTTP')


if __name__ == '__main__':
    unittest.main()
