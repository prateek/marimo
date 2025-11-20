import marimo

__generated_with = "0.17.4"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    import pandas as pd

    return mo, pd


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
        # Asset Faceted Search

        Combine Marimo layouts and UI primitives to explore a single asset catalog.
        Use the sidebar to add or remove filters and watch the matching records update live.
        """
    )
    return


@app.cell
def _(pd):
    assets = [
        {
            "asset_id": "AST-001",
            "name": "Checkout API",
            "asset_type": "Service",
            "owner": "Payments",
            "status": "Active",
            "region": "us-east-1",
            "criticality": "High",
        },
        {
            "asset_id": "AST-002",
            "name": "Inventory DB",
            "asset_type": "Database",
            "owner": "Supply Chain",
            "status": "Active",
            "region": "us-west-2",
            "criticality": "High",
        },
        {
            "asset_id": "AST-003",
            "name": "Storefront UI",
            "asset_type": "Frontend",
            "owner": "Commerce",
            "status": "Active",
            "region": "eu-central-1",
            "criticality": "Medium",
        },
        {
            "asset_id": "AST-004",
            "name": "Fraud Detector",
            "asset_type": "ML Model",
            "owner": "Risk",
            "status": "In Review",
            "region": "us-east-1",
            "criticality": "High",
        },
        {
            "asset_id": "AST-005",
            "name": "Marketing ETL",
            "asset_type": "Data Pipeline",
            "owner": "Growth",
            "status": "Active",
            "region": "us-west-2",
            "criticality": "Medium",
        },
        {
            "asset_id": "AST-006",
            "name": "Analytics Dashboard",
            "asset_type": "Dashboard",
            "owner": "Growth",
            "status": "Active",
            "region": "eu-central-1",
            "criticality": "Low",
        },
        {
            "asset_id": "AST-007",
            "name": "Delivery Scheduler",
            "asset_type": "Service",
            "owner": "Operations",
            "status": "Active",
            "region": "ap-southeast-1",
            "criticality": "Medium",
        },
        {
            "asset_id": "AST-008",
            "name": "Support Inbox",
            "asset_type": "Service",
            "owner": "Customer Success",
            "status": "Planned",
            "region": "us-east-1",
            "criticality": "Low",
        },
        {
            "asset_id": "AST-009",
            "name": "Rewards Engine",
            "asset_type": "Service",
            "owner": "Growth",
            "status": "Active",
            "region": "us-east-1",
            "criticality": "Medium",
        },
        {
            "asset_id": "AST-010",
            "name": "Catalog Search",
            "asset_type": "Service",
            "owner": "Commerce",
            "status": "Active",
            "region": "us-west-2",
            "criticality": "High",
        },
        {
            "asset_id": "AST-011",
            "name": "Price Optimizer",
            "asset_type": "ML Model",
            "owner": "Pricing",
            "status": "In Review",
            "region": "eu-central-1",
            "criticality": "High",
        },
        {
            "asset_id": "AST-012",
            "name": "Uptime Watch",
            "asset_type": "Dashboard",
            "owner": "SRE",
            "status": "Active",
            "region": "us-east-1",
            "criticality": "High",
        },
        {
            "asset_id": "AST-013",
            "name": "Compliance Archive",
            "asset_type": "Database",
            "owner": "Risk",
            "status": "Active",
            "region": "eu-central-1",
            "criticality": "High",
        },
        {
            "asset_id": "AST-014",
            "name": "Vendor Portal",
            "asset_type": "Frontend",
            "owner": "Supply Chain",
            "status": "Planned",
            "region": "ap-southeast-1",
            "criticality": "Low",
        },
        {
            "asset_id": "AST-015",
            "name": "Talent Portal",
            "asset_type": "Frontend",
            "owner": "People",
            "status": "Active",
            "region": "us-west-2",
            "criticality": "Medium",
        },
        {
            "asset_id": "AST-016",
            "name": "Sales Pipeline",
            "asset_type": "Dashboard",
            "owner": "Sales",
            "status": "Active",
            "region": "us-east-1",
            "criticality": "Medium",
        },
        {
            "asset_id": "AST-017",
            "name": "Experiment Service",
            "asset_type": "Service",
            "owner": "Growth",
            "status": "Deprecated",
            "region": "us-west-2",
            "criticality": "Low",
        },
        {
            "asset_id": "AST-018",
            "name": "Sensor Ingest",
            "asset_type": "Data Pipeline",
            "owner": "Operations",
            "status": "Active",
            "region": "eu-central-1",
            "criticality": "High",
        },
        {
            "asset_id": "AST-019",
            "name": "Churn Predictor",
            "asset_type": "ML Model",
            "owner": "Growth",
            "status": "In Review",
            "region": "us-east-1",
            "criticality": "High",
        },
        {
            "asset_id": "AST-020",
            "name": "Observability Hub",
            "asset_type": "Service",
            "owner": "SRE",
            "status": "Active",
            "region": "us-west-2",
            "criticality": "High",
        },
    ]

    df = pd.DataFrame(assets)
    return (df,)


@app.cell
def _():
    facets = [
        {"column": "asset_type", "label": "Asset type"},
        {"column": "owner", "label": "Owner"},
        {"column": "status", "label": "Status"},
        {"column": "region", "label": "Region"},
        {"column": "criticality", "label": "Criticality"},
    ]
    facet_labels = {facet["column"]: facet["label"] for facet in facets}
    return facet_labels, facets


@app.cell
def _(df, facets, mo):
    facet_controls = {}
    for facet in facets:
        options = sorted(df[facet["column"]].unique())
        facet_controls[facet["column"]] = mo.ui.multiselect(
            options=options,
            label=facet["label"],
            placeholder="All values",
            full_width=True,
        )
    return (facet_controls,)


@app.cell
def _(facet_controls):
    active_filters = {
        column: control.value
        for column, control in facet_controls.items()
        if control.value
    }
    return (active_filters,)


@app.cell
def _(active_filters, df):
    filtered_df = df.copy()
    for column, values in active_filters.items():
        filtered_df = filtered_df[filtered_df[column].isin(values)]
    filtered_df = filtered_df.reset_index(drop=True)
    return (filtered_df,)


@app.cell
def _(active_filters, df, facet_controls, pd):
    def counts_for(column: str):
        subset = df.copy()
        for other_column, values in active_filters.items():
            if other_column == column:
                continue
            subset = subset[subset[other_column].isin(values)]

        if subset.empty:
            return pd.DataFrame(columns=[column, "matches"])

        counts = (
            subset[column]
            .value_counts()
            .rename_axis(column)
            .reset_index(name="matches")
            .sort_values(["matches", column], ascending=[False, True])
            .reset_index(drop=True)
        )
        return counts

    facet_counts = {column: counts_for(column) for column in facet_controls}
    return (facet_counts,)


@app.cell
def _(active_filters, facet_counts, facet_controls, facet_labels, filtered_df, mo):
    if active_filters:
        bullet_lines = "\n".join(
            f"- **{facet_labels[column]}**: {', '.join(values)}"
            for column, values in active_filters.items()
        )
        active_summary = mo.md(f"**Active filters**\n\n{bullet_lines}")
    else:
        active_summary = mo.md("_No filters applied yet_")

    sidebar_blocks = [
        mo.md(f"### Filters ({len(filtered_df)} matches)"),
        active_summary,
    ]

    for column, control in facet_controls.items():
        counts_df = facet_counts[column]
        counts_view = (
            mo.ui.table(
                counts_df,
                pagination=False,
                max_height=160,
            )
            if not counts_df.empty
            else mo.md("_No matching values_")
        )
        sidebar_blocks.append(
            mo.vstack(
                [
                    mo.md(f"**{facet_labels[column]}**"),
                    control,
                    mo.md("Counts"),
                    counts_view,
                ],
                gap=0.5,
                align="stretch",
            )
        )

    sidebar = mo.vstack(sidebar_blocks, gap=1, align="stretch").style(
        max_width="320px"
    )

    columns_to_show = [
        "asset_id",
        "name",
        "asset_type",
        "owner",
        "status",
        "region",
        "criticality",
    ]

    results_table = mo.ui.table(
        filtered_df[columns_to_show],
        pagination=True,
        page_size=8,
        max_height=520,
    )

    main_panel = mo.vstack(
        [
            mo.md(f"### {len(filtered_df)} matching assets"),
            mo.md(
                "Add or remove filters to focus on a slice of the catalog. "
                "The table updates automatically."
            ),
            results_table,
        ],
        gap=0.75,
        align="stretch",
    )

    mo.hstack([sidebar, main_panel], gap=2, align="start")
    return


if __name__ == "__main__":
    app.run()

