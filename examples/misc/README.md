# Misc ✨

A hodgepodge of examples!

> [!TIP]
> Submit a
> [pull request](https://github.com/marimo-team/marimo/pulls) to add an example!

## Featured Examples

- **faceted_search.py** - Interactive faceted search interface with sidebar filters, metrics, and data exploration
- **faceted_search_advanced.py** - Advanced faceted search with dynamic facet counts and real-time updates
- **filterable_table.py** - Simple table filtering with dropdowns and range sliders
- **pokemon_stats.py** - Multi-select filtering with interactive charts and drill-down views

## Running examples

The requirements of each notebook are serialized in them as a top-level
comment. Here are the steps to open an example notebook:

1. [Install `uv`](https://github.com/astral-sh/uv/?tab=readme-ov-file#installation)
2. Open an example with `uvx marimo edit --sandbox <notebook.py>`.

> [!TIP]
> The [`--sandbox` flag](https://docs.marimo.io/guides/editor_features/package_management.html) opens the notebook in an isolated virtual environment,
> automatically installing the notebook's dependencies 📦

You can also open notebooks without `uv`, with just `marimo edit <notebook.py>`;
however, you'll need to install the requirements yourself.
