# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "vega-datasets==0.9.0",
# ]
# ///

import marimo

__generated_with = "0.15.5"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    return (mo,)


@app.cell
def _():
    from vega_datasets import data
    return (data,)


@app.cell
def _(data, mo):
    # The dataframe_explorer widget provides an enhanced exploration experience
    # similar to Kibana or Datadog event views, with:
    # - Advanced filtering and search
    # - Column exploration and statistics
    # - Interactive charts and visualizations
    # - Better pagination (default 25 rows per page)
    # - Column visibility controls
    # - Row viewer for detailed inspection
    
    explorer = mo.ui.dataframe_explorer(data.iris())
    explorer
    return (explorer,)


@app.cell
def _(explorer):
    # Access the filtered/transformed dataframe
    explorer.value
    return


if __name__ == "__main__":
    app.run()
