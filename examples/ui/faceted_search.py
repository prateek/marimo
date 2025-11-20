# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "marimo",
#     "pandas==2.2.3",
#     "altair==5.4.1",
# ]
# ///

import marimo

__generated_with = "0.17.4"
app = marimo.App(width="full")


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
        !!! tip "This notebook is best viewed as an app."
            Hit `Cmd/Ctrl+.` or click the "app view" button in the bottom right.
        """
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(
        r"""
        # Faceted Search Interface
        
        Explore and filter asset data using multiple facets. Select filters on the left 
        to dynamically update the results and visualizations.
        """
    )
    return


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    import altair as alt
    return alt, mo, pd


@app.cell
def _(pd):
    # Create sample asset data
    data = {
        "Asset ID": [f"AST-{i:04d}" for i in range(1, 101)],
        "Asset Type": (
            ["Server"] * 25
            + ["Workstation"] * 20
            + ["Laptop"] * 30
            + ["Network Device"] * 15
            + ["Storage"] * 10
        ),
        "Owner": (
            ["Engineering"] * 35
            + ["Sales"] * 25
            + ["Marketing"] * 20
            + ["IT"] * 15
            + ["Finance"] * 5
        ),
        "Location": (
            ["New York"] * 30
            + ["San Francisco"] * 25
            + ["London"] * 20
            + ["Tokyo"] * 15
            + ["Sydney"] * 10
        ),
        "Status": (
            ["Active"] * 70 + ["Maintenance"] * 15 + ["Retired"] * 10 + ["Pending"] * 5
        ),
        "Value ($)": [
            1000 + (i * 150) + (i % 7 * 500) for i in range(100)
        ],  # Varying values
        "Age (years)": [
            (i % 5) + 1 for i in range(100)
        ],  # Age between 1-5 years
        "Utilization (%)": [
            50 + (i % 50) for i in range(100)
        ],  # Utilization 50-99%
    }
    
    df = pd.DataFrame(data)
    return (df,)


@app.cell
def _(df, mo):
    # Create filter UI elements
    
    # Multiselect filters for categorical data
    asset_type_filter = mo.ui.multiselect(
        options=sorted(df["Asset Type"].unique().tolist()),
        label="Asset Type",
        full_width=True,
    )
    
    owner_filter = mo.ui.multiselect(
        options=sorted(df["Owner"].unique().tolist()),
        label="Owner Department",
        full_width=True,
    )
    
    location_filter = mo.ui.multiselect(
        options=sorted(df["Location"].unique().tolist()),
        label="Location",
        full_width=True,
    )
    
    status_filter = mo.ui.multiselect(
        options=sorted(df["Status"].unique().tolist()),
        label="Status",
        full_width=True,
    )
    
    # Range sliders for numeric data
    value_filter = mo.ui.range_slider.from_series(
        df["Value ($)"],
        label="Asset Value ($)",
        show_value=True,
        full_width=True,
    )
    
    age_filter = mo.ui.range_slider.from_series(
        df["Age (years)"],
        label="Age (years)",
        show_value=True,
        full_width=True,
        step=1,
    )
    
    utilization_filter = mo.ui.range_slider.from_series(
        df["Utilization (%)"],
        label="Utilization (%)",
        show_value=True,
        full_width=True,
    )
    return (
        age_filter,
        asset_type_filter,
        location_filter,
        owner_filter,
        status_filter,
        utilization_filter,
        value_filter,
    )


@app.cell
def _(
    age_filter,
    asset_type_filter,
    df,
    location_filter,
    owner_filter,
    status_filter,
    utilization_filter,
    value_filter,
):
    # Apply filters to the dataframe
    def apply_filters(data):
        filtered = data.copy()
        
        # Apply categorical filters
        if asset_type_filter.value:
            filtered = filtered[filtered["Asset Type"].isin(asset_type_filter.value)]
        
        if owner_filter.value:
            filtered = filtered[filtered["Owner"].isin(owner_filter.value)]
        
        if location_filter.value:
            filtered = filtered[filtered["Location"].isin(location_filter.value)]
        
        if status_filter.value:
            filtered = filtered[filtered["Status"].isin(status_filter.value)]
        
        # Apply range filters
        if value_filter.value:
            min_val, max_val = value_filter.value
            filtered = filtered[
                (filtered["Value ($)"] >= min_val) & (filtered["Value ($)"] <= max_val)
            ]
        
        if age_filter.value:
            min_age, max_age = age_filter.value
            filtered = filtered[
                (filtered["Age (years)"] >= min_age)
                & (filtered["Age (years)"] <= max_age)
            ]
        
        if utilization_filter.value:
            min_util, max_util = utilization_filter.value
            filtered = filtered[
                (filtered["Utilization (%)"] >= min_util)
                & (filtered["Utilization (%)"] <= max_util)
            ]
        
        return filtered
    
    filtered_df = apply_filters(df)
    return apply_filters, filtered_df


@app.cell
def _(filtered_df, mo):
    # Summary statistics
    total_count = len(filtered_df)
    total_value = filtered_df["Value ($)"].sum()
    avg_utilization = filtered_df["Utilization (%)"].mean()
    avg_age = filtered_df["Age (years)"].mean()
    
    mo.md(
        f"""
        ## Summary Statistics
        
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin: 1rem 0;">
            <div style="padding: 1rem; background: #f0f9ff; border-radius: 0.5rem; border-left: 4px solid #0284c7;">
                <div style="font-size: 0.875rem; color: #64748b;">Total Assets</div>
                <div style="font-size: 1.875rem; font-weight: 700; color: #0f172a;">{total_count}</div>
            </div>
            <div style="padding: 1rem; background: #f0fdf4; border-radius: 0.5rem; border-left: 4px solid #16a34a;">
                <div style="font-size: 0.875rem; color: #64748b;">Total Value</div>
                <div style="font-size: 1.875rem; font-weight: 700; color: #0f172a;">${total_value:,.0f}</div>
            </div>
            <div style="padding: 1rem; background: #fefce8; border-radius: 0.5rem; border-left: 4px solid #ca8a04;">
                <div style="font-size: 0.875rem; color: #64748b;">Avg Utilization</div>
                <div style="font-size: 1.875rem; font-weight: 700; color: #0f172a;">{avg_utilization:.1f}%</div>
            </div>
            <div style="padding: 1rem; background: #fef2f2; border-radius: 0.5rem; border-left: 4px solid #dc2626;">
                <div style="font-size: 0.875rem; color: #64748b;">Avg Age</div>
                <div style="font-size: 1.875rem; font-weight: 700; color: #0f172a;">{avg_age:.1f} yrs</div>
            </div>
        </div>
        """
    )
    return avg_age, avg_utilization, total_count, total_value


@app.cell
def _(alt, filtered_df):
    # Visualizations
    
    # Asset Type Distribution
    type_chart = (
        alt.Chart(filtered_df)
        .mark_bar()
        .encode(
            x=alt.X("count():Q", title="Count"),
            y=alt.Y("Asset Type:N", sort="-x", title="Asset Type"),
            color=alt.Color("Asset Type:N", legend=None),
            tooltip=["Asset Type:N", "count():Q"],
        )
        .properties(height=200, title="Assets by Type")
    )
    
    # Value by Owner
    value_chart = (
        alt.Chart(filtered_df)
        .mark_bar()
        .encode(
            x=alt.X("sum(Value ($)):Q", title="Total Value ($)"),
            y=alt.Y("Owner:N", sort="-x", title="Owner Department"),
            color=alt.Color("Owner:N", legend=None),
            tooltip=["Owner:N", "sum(Value ($)):Q"],
        )
        .properties(height=200, title="Total Value by Owner")
    )
    
    # Status Distribution (Pie Chart)
    status_chart = (
        alt.Chart(filtered_df)
        .mark_arc(innerRadius=50)
        .encode(
            theta=alt.Theta("count():Q"),
            color=alt.Color("Status:N", scale=alt.Scale(scheme="tableau10")),
            tooltip=["Status:N", "count():Q"],
        )
        .properties(height=250, title="Status Distribution")
    )
    
    # Utilization vs Value Scatter
    scatter_chart = (
        alt.Chart(filtered_df)
        .mark_circle(size=60)
        .encode(
            x=alt.X("Value ($):Q", title="Value ($)"),
            y=alt.Y("Utilization (%):Q", title="Utilization (%)"),
            color=alt.Color("Asset Type:N"),
            tooltip=[
                "Asset ID:N",
                "Asset Type:N",
                "Value ($):Q",
                "Utilization (%):Q",
                "Owner:N",
            ],
        )
        .properties(height=300, title="Utilization vs Value")
        .interactive()
    )
    return scatter_chart, status_chart, type_chart, value_chart


@app.cell
def _(mo, scatter_chart, status_chart, type_chart, value_chart):
    # Layout visualizations
    mo.hstack(
        [
            mo.vstack([type_chart, value_chart]),
            mo.vstack([status_chart, scatter_chart]),
        ],
        gap=2,
        widths=[1, 1],
    )
    return


@app.cell
def _(filtered_df, mo):
    # Display filtered data table
    mo.md("## Filtered Assets")
    return


@app.cell
def _(filtered_df):
    # Show the filtered dataframe
    filtered_df
    return


@app.cell
def _(df, filtered_df):
    # Calculate facet counts for each filter option
    # This helps users understand how many results each filter option would yield
    
    def get_facet_counts(full_data, filtered_data, column):
        """Calculate counts for each value in a column"""
        counts = {}
        for value in full_data[column].unique():
            count = len(filtered_data[filtered_data[column] == value])
            counts[value] = count
        return counts
    
    asset_type_counts = get_facet_counts(df, filtered_df, "Asset Type")
    owner_counts = get_facet_counts(df, filtered_df, "Owner")
    location_counts = get_facet_counts(df, filtered_df, "Location")
    status_counts = get_facet_counts(df, filtered_df, "Status")
    return (
        asset_type_counts,
        get_facet_counts,
        location_counts,
        owner_counts,
        status_counts,
    )


@app.cell
def _(
    age_filter,
    asset_type_counts,
    asset_type_filter,
    location_counts,
    location_filter,
    mo,
    owner_counts,
    owner_filter,
    status_counts,
    status_filter,
    utilization_filter,
    value_filter,
):
    # Create sidebar with filters and counts
    
    def format_filter_with_counts(filter_widget, counts, label):
        """Format a filter with counts displayed"""
        if not counts:
            return mo.vstack([mo.md(f"**{label}**"), filter_widget])
        
        # Create a formatted string showing counts
        count_text = ", ".join(
            [f"{k}: {v}" for k, v in sorted(counts.items(), key=lambda x: -x[1])]
        )
        return mo.vstack(
            [
                mo.md(f"**{label}**"),
                filter_widget,
                mo.md(f"<small style='color: #64748b;'>Counts: {count_text}</small>"),
            ]
        )
    
    sidebar_content = mo.vstack(
        [
            mo.md("# 🔍 Filters"),
            mo.md("---"),
            format_filter_with_counts(
                asset_type_filter, asset_type_counts, "Asset Type"
            ),
            mo.md("---"),
            format_filter_with_counts(owner_filter, owner_counts, "Owner Department"),
            mo.md("---"),
            format_filter_with_counts(location_filter, location_counts, "Location"),
            mo.md("---"),
            format_filter_with_counts(status_filter, status_counts, "Status"),
            mo.md("---"),
            mo.md("**Asset Value ($)**"),
            value_filter,
            mo.md("---"),
            mo.md("**Age (years)**"),
            age_filter,
            mo.md("---"),
            mo.md("**Utilization (%)**"),
            utilization_filter,
        ],
        gap=1,
    ).style(padding="1rem")
    
    mo.sidebar(
        [sidebar_content],
        footer=[
            mo.md(
                """
                <small style='color: #64748b;'>
                Faceted Search Interface<br/>
                Built with marimo
                </small>
                """
            )
        ],
    )
    return format_filter_with_counts, sidebar_content


if __name__ == "__main__":
    app.run()
