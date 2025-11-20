# /// script
# requires-python = ">=3.9"
# dependencies = [
#     "marimo",
#     "pandas==2.2.3",
# ]
# ///

import marimo

__generated_with = "0.17.4"
app = marimo.App(width="full")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Faceted Search Interface
    
    Explore and filter assets using the faceted filters on the left. 
    Select multiple values in each category to narrow down your search.
    """)
    return


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    import numpy as np
    return mo, np, pd


@app.cell
def _(np, pd):
    # Generate sample asset data
    np.random.seed(42)
    n_assets = 200
    
    asset_types = ["Server", "Laptop", "Desktop", "Tablet", "Mobile Device", "Network Equipment", "Printer", "Monitor"]
    owners = ["IT Department", "Sales Team", "Marketing", "Engineering", "HR", "Finance", "Operations"]
    statuses = ["Active", "Inactive", "Maintenance", "Retired"]
    locations = ["New York", "San Francisco", "London", "Tokyo", "Berlin", "Sydney"]
    
    data = {
        "Asset ID": [f"AST-{i:04d}" for i in range(1, n_assets + 1)],
        "Asset Type": np.random.choice(asset_types, n_assets),
        "Owner": np.random.choice(owners, n_assets),
        "Status": np.random.choice(statuses, n_assets),
        "Location": np.random.choice(locations, n_assets),
        "Purchase Date": pd.date_range("2020-01-01", periods=n_assets, freq="7D")[:n_assets],
        "Purchase Price": np.random.uniform(500, 5000, n_assets).round(2),
        "Warranty Expiry": pd.date_range("2023-01-01", periods=n_assets, freq="30D")[:n_assets],
    }
    
    df = pd.DataFrame(data)
    return df,


@app.cell
def _(df):
    # Get unique values for each facet category
    asset_type_options = sorted(df["Asset Type"].unique().tolist())
    owner_options = sorted(df["Owner"].unique().tolist())
    status_options = sorted(df["Status"].unique().tolist())
    location_options = sorted(df["Location"].unique().tolist())
    return asset_type_options, location_options, owner_options, status_options


@app.cell
def _(asset_type_options, location_options, mo, owner_options, status_options):
    # Create filter widgets
    asset_type_filter = mo.ui.multiselect(
        options=asset_type_options,
        label="Asset Type",
        full_width=True,
    )
    
    owner_filter = mo.ui.multiselect(
        options=owner_options,
        label="Owner",
        full_width=True,
    )
    
    status_filter = mo.ui.multiselect(
        options=status_options,
        label="Status",
        full_width=True,
    )
    
    location_filter = mo.ui.multiselect(
        options=location_options,
        label="Location",
        full_width=True,
    )
    return asset_type_filter, location_filter, owner_filter, status_filter


@app.cell
def _(asset_type_filter, df, location_filter, owner_filter, status_filter):
    # Apply filters to the dataframe
    def apply_filters(df):
        filtered = df.copy()
        
        if asset_type_filter.value:
            filtered = filtered[filtered["Asset Type"].isin(asset_type_filter.value)]
        
        if owner_filter.value:
            filtered = filtered[filtered["Owner"].isin(owner_filter.value)]
        
        if status_filter.value:
            filtered = filtered[filtered["Status"].isin(status_filter.value)]
        
        if location_filter.value:
            filtered = filtered[filtered["Location"].isin(location_filter.value)]
        
        return filtered
    
    filtered_df = apply_filters(df)
    return apply_filters, filtered_df


@app.cell
def _(asset_type_filter, df, location_filter, mo, owner_filter, status_filter):
    # Calculate counts for each facet based on OTHER filters (excluding the current facet)
    # This is the standard faceted search behavior: counts show matches given other filters
    def get_facet_counts(df, column, exclude_filter_widget, exclude_column):
        # Apply all filters except the one for the current column
        filtered = df.copy()
        
        if exclude_column != "Asset Type" and asset_type_filter.value:
            filtered = filtered[filtered["Asset Type"].isin(asset_type_filter.value)]
        
        if exclude_column != "Owner" and owner_filter.value:
            filtered = filtered[filtered["Owner"].isin(owner_filter.value)]
        
        if exclude_column != "Status" and status_filter.value:
            filtered = filtered[filtered["Status"].isin(status_filter.value)]
        
        if exclude_column != "Location" and location_filter.value:
            filtered = filtered[filtered["Location"].isin(location_filter.value)]
        
        # Calculate counts for all options
        counts = {}
        for value in exclude_filter_widget.options:
            count = len(filtered[filtered[column] == value])
            counts[value] = count
        return counts
    
    asset_type_counts = get_facet_counts(df, "Asset Type", asset_type_filter, "Asset Type")
    owner_counts = get_facet_counts(df, "Owner", owner_filter, "Owner")
    status_counts = get_facet_counts(df, "Status", status_filter, "Status")
    location_counts = get_facet_counts(df, "Location", location_filter, "Location")
    return (
        asset_type_counts,
        get_facet_counts,
        location_counts,
        owner_counts,
        status_counts,
    )


@app.cell
def _(
    asset_type_counts,
    asset_type_filter,
    asset_type_options,
    location_counts,
    location_filter,
    location_options,
    mo,
    owner_counts,
    owner_filter,
    owner_options,
    status_counts,
    status_filter,
    status_options,
):
    # Create sidebar with filters and counts
    def create_facet_panel(label, filter_widget, counts, options):
        # Format options with counts
        count_items = []
        for option in options:
            count = counts.get(option, 0)
            count_items.append(
                mo.md(f"**{option}**: {count}")
            )
        
        return mo.vstack([
            filter_widget,
            mo.md(f"### {label} Counts"),
            mo.vstack(count_items, gap=1),
        ], gap=2)
    
    sidebar_content = mo.vstack([
        mo.md("## Filters"),
        create_facet_panel("Asset Type", asset_type_filter, asset_type_counts, asset_type_options),
        mo.hr(),
        create_facet_panel("Owner", owner_filter, owner_counts, owner_options),
        mo.hr(),
        create_facet_panel("Status", status_filter, status_counts, status_options),
        mo.hr(),
        create_facet_panel("Location", location_filter, location_counts, location_options),
    ], gap=3)
    
    mo.sidebar(sidebar_content)
    return create_facet_panel, sidebar_content


@app.cell
def _(filtered_df, mo):
    # Display filtered results count
    mo.md(f"### Results: {len(filtered_df)} asset(s) found")
    return


@app.cell
def _(filtered_df, mo):
    # Display the filtered dataframe
    if len(filtered_df) > 0:
        # Format the dataframe for better display
        display_df = filtered_df.copy()
        display_df["Purchase Date"] = display_df["Purchase Date"].dt.strftime("%Y-%m-%d")
        display_df["Warranty Expiry"] = display_df["Warranty Expiry"].dt.strftime("%Y-%m-%d")
        display_df["Purchase Price"] = display_df["Purchase Price"].apply(lambda x: f"${x:,.2f}")
        
        table = mo.ui.table(
            display_df,
            pagination=True,
            page_size=20,
        )
        table
    else:
        mo.md("**No assets match the selected filters.**")
    return


if __name__ == "__main__":
    app.run()