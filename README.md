# Treedex

Treedex is an interactive Dash application for exploring phylogenetic trees
together with tables and other data visualizations. Tree rendering is provided
by the Dashview backend from the ETE fork maintained for Treedex.

## Requirements

- Git
- Python 3.12 or newer
- Conda or another Python virtual-environment tool
- A modern web browser such as Firefox, Chrome, or Safari

## Installation with Conda

Clone Treedex and enter the repository:

```bash
git clone https://github.com/maxtico/Treedex.git
cd Treedex
```

Create and activate an isolated environment:

```bash
conda create --name treedex python=3.12
conda activate treedex
```

Install the `ete4` branch of the ETE fork used by Treedex:

```bash
python -m pip install "ete4 @ git+https://github.com/maxtico/ete.git@ete4"
```

Install Treedex and its remaining dependencies in editable mode:

```bash
python -m pip install -e .
```

Editable mode means changes made under `src/treedex` are used the next time
the application starts, without reinstalling Treedex.

## Run the included example

The repository includes both example inputs:

- `mammal_tree.nw`: phylogenetic tree in Newick format
- `species_information.csv`: metadata used by the table and plots

From the root of the Treedex repository, run:

```bash
treedex \
  --tree mammal_tree.nw \
  --data species_information.csv
```

Dash will print the local address in the terminal. It is normally:

```text
http://127.0.0.1:8050
```

Open that address in a browser. Move the pointer over the **Controls** handle
at the top of the page to open the control panel. The **Rectangular** and
**Circular** options change the tree shape using ETE's Dashview renderer.

Stop the application with `Ctrl+C` in the terminal.

## Part-of-Whole plots

In **Controls → Plots → Plot type → Part-of-Whole**, choose **Pie**, **Sunburst**,
**Treemap**, or **Icicle**. Pie keeps its existing slice and donut controls.

For the other three charts, select **Hierarchy levels** from root to leaves,
such as `Order`, `Family`, then `Species`. The selection order defines the
hierarchy; remove and reselect a level to change its position. A single
`Species` level also works with the included example table. Choose a numeric
**Sector values** column to size sectors by a measure, or leave it empty to
count rows. **Root label** adds an optional common root. These charts use
the uploaded table's metadata columns as levels.

For a table that already describes nodes, choose **Node and parent rows** as
the hierarchy source, then select node names, optional unique node IDs, and
the parent column. Parent references must match IDs (or names when IDs are
omitted); empty parents identify roots. **Total** parent values include their
children, while **Additional to children** values are added to child values.

The numbered option pages provide colors, hover fields, titles, visible depth,
and sizing. Settings and page positions are saved separately for each chart.
Click **Build plot** to apply edits. Clicking a sector selects all species in
that branch in the tree; tree selections highlight the corresponding sectors
using the last built settings. Inspect the data table in
**Data Manager → Data Preview**.

## Verify the installation

These commands confirm that ETE, Treedex, and the command-line entry point are
available in the active environment:

```bash
python -c "import ete4, treedex; print('ETE and Treedex are available')"
treedex --help
```

## Editable development of both ETE and Treedex

Use this setup when changing the ETE Dashview code and testing those changes
immediately in Treedex. Clone both repositories into the same parent directory:

```bash
mkdir treedex-development
cd treedex-development

git clone --branch ete4 https://github.com/maxtico/ete.git ete4
git clone https://github.com/maxtico/Treedex.git

conda create --name treedex python=3.12
conda activate treedex

python -m pip install -e ./ete4
python -m pip install -e ./Treedex
```

Then start the example from the Treedex directory:

```bash
cd Treedex
treedex --tree mammal_tree.nw --data species_information.csv
```

With both packages installed in editable mode, source changes in either
repository are picked up after restarting the application.

## Alternative virtual environment

If Conda is unavailable, create a standard Python environment instead:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install "ete4 @ git+https://github.com/maxtico/ete.git@ete4"
python -m pip install -e .
```

On Windows, activate it with:

```powershell
.venv\Scripts\Activate.ps1
```

Then use the same `treedex --tree ... --data ...` command shown above.

## Data Manager

Open **Controls → Data → Open Data Manager** to inspect the active dataset in
its own workspace. **Back to plots** restores the plot workspace. This first
version manages one active dataset: uploading CSV, TSV or UTF-8 TXT replaces
it and its metadata. Tables without a `Species` column can also be loaded.

- **Overview** shows row and column counts, missing values and tree matches.
  Counters and percentage rings animate for one second when opening Overview;
  reduced-motion preferences show the final values immediately. Click **Show** beside the
  **Tree leaves without data** percentage to highlight those species in the tree.
  The button turns blue and reads **Hide** while those leaves are highlighted;
  clicking it removes their highlights. **Rows matched** has the same control
  for the tree leaves represented in the dataset. Multiple rows for one species
  count separately in the statistic but highlight that species only once.
  Rename the dataset here, or delete it after confirming. Deletion clears the
  plot data, plot instances and selections.
- **Data Preview** filters one selected column at a time. Choose a column,
  condition and value, then **Apply filter**; **Clear** removes the active filter.
  Text matching is literal and case-insensitive. Numeric/date columns also
  support greater/less than; missing-value conditions need no value. Sort on
  multiple columns and choose 10, 25, 50 or 100 rows per page. The visible-column
  dropdown uses green removable labels; hiding a column does not remove its data.
- **Metadata** is a data dictionary. Select a column, describe what it records,
  add optional units and a variable-kind label, then **Save column description**.
  Codes can be documented as one `value = meaning` per line (e.g. `0 = Absent`),
  without editing JSON. Column facts and sample values provide context; they are
  read-only. Save before selecting another column. Saved descriptions survive
  navigation and column renaming and do not change the dataset values.
  **Export saved metadata** downloads descriptions for every column as a JSON
  document without the data rows.
- **Columns** supports renaming, explicit type conversion, role assignment,
  ordering and default preview visibility. Edit names and order in the table;
  use dropdowns for type, role and visibility. Positions must be distinct
  positive integers. Roles are shared with Metadata and describe variables;
  the separate Primary identifier and Tree key selectors configure actual keys.
  A primary identifier must be unique, nonmissing and nonblank. The tree key
  must be nonmissing and nonblank and links rows to leaf names (case-insensitive,
  with partial matches allowed). **Validate changes** checks the proposed schema
  without saving. **Apply column changes** validates again and applies one
  transaction; invalid changes preserve the previous dataset. Hidden columns
  remain available to plots and filters. Boolean conversion accepts true/false
  and numeric 0/1.

The tree key remains linked when its column is renamed. Plots expose that key
as `Species`; rename an existing `Species` column before selecting a different key to avoid name conflicts. Built plots
and saved plot drafts follow renamed columns. Existing plot normalizers
reconcile settings after uploads and type conversions. Data changes clear
selection; metadata edits and dataset renaming preserve it.

Saved metadata persists when switching tabs or workspaces in the current page.
Reloading the page restores the command-line dataset. Unsaved editor changes
should be saved before another dataset operation. Multiple datasets, metadata
import, disk persistence and out-of-core processing are future work. Preview
pagination limits rendered rows, but the active dataset is still held in a Dash
memory store and transferred with callback requests.

Run the Data Manager validation and 20,000-row preview check with:

```bash
python -m unittest discover -s tests -p test_data_manager.py -v
```

### Try Overview with matching tree data

`examples/mammal_overview_demo.csv` contains invented measurements for 40 of
42 species in `mammal_tree.nw`. All measurements and habitat assignments are
synthetic demonstration data, not biological observations. `Gallus_gallus`
and `Homo_sapiens` are deliberately omitted, and eight measurement cells are
empty.

```bash
treedex --tree mammal_tree.nw --data examples/mammal_overview_demo.csv
```

Open **Data Manager → Overview**. Expected statistics:

- **Rows:** 40; **Columns:** 8; **Missing values:** 8 (97.5% complete).
- **Tree key:** Species.
- **Rows matched:** 40 / 40 (100% of dataset rows).
- **Tree leaves without data:** 2 / 42 (4.8% of tree leaf names).

Alternatively, upload this CSV through **Data → Upload data** while using
`mammal_tree.nw`. Omitting species reduces tree coverage; every row in this
example still matches the tree.
