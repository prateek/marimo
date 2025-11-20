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
    mo.md(
        r"""
        # Faceted Search Interface

        This example demonstrates a faceted search interface with multiple filter types.
        Use the sidebar filters to explore the asset inventory data.
        """
    )
    return


@app.cell
def _(pd):
    # Sample asset data
    data = {
        "Asset ID": [f"AST-{i:04d}" for i in range(1, 101)],
        "Asset Name": [
            "Dell Laptop", "HP Workstation", "MacBook Pro", "iPad Pro",
            "Conference Phone", "Projector", "Desk Chair", "Standing Desk",
            "Monitor 27\"", "Keyboard", "Mouse", "Webcam",
            "Headset", "Docking Station", "USB Hub", "External SSD",
            "Office Desk", "Filing Cabinet", "Whiteboard", "Printer"
        ] * 5,
        "Category": [
            "Computer", "Computer", "Computer", "Mobile Device",
            "Communication", "Presentation", "Furniture", "Furniture",
            "Peripheral", "Peripheral", "Peripheral", "Peripheral",
            "Audio", "Peripheral", "Peripheral", "Storage",
            "Furniture", "Furniture", "Office Supply", "Office Equipment"
        ] * 5,
        "Type": [
            "Laptop", "Desktop", "Laptop", "Tablet",
            "Phone", "Display", "Ergonomic", "Ergonomic",
            "Display", "Input", "Input", "Video",
            "Audio", "Hub", "Hub", "External",
            "Standard", "Storage", "Presentation", "Multi-function"
        ] * 5,
        "Owner": [
            "Engineering", "Engineering", "Design", "Sales",
            "Conference Room A", "Conference Room B", "Hot Desk 1", "Hot Desk 2",
            "Engineering", "Engineering", "Engineering", "Engineering",
            "Sales", "Engineering", "Design", "Design",
            "Hot Desk 3", "HR", "Conference Room A", "Office"
        ] * 5,
        "Location": [
            "Building A - Floor 2", "Building A - Floor 2", "Building A - Floor 3",
            "Building B - Floor 1", "Building A - Floor 1", "Building B - Floor 2",
            "Building A - Floor 2", "Building A - Floor 2", "Building A - Floor 2",
            "Building A - Floor 2", "Building A - Floor 2", "Building A - Floor 2",
            "Building B - Floor 1", "Building A - Floor 2", "Building A - Floor 3",
            "Building A - Floor 3", "Building A - Floor 2", "Building A - Floor 1",
            "Building A - Floor 1", "Building A - Floor 1"
        ] * 5,
        "Status": [
            "Active", "Active", "Active", "Active",
            "Active", "Active", "Active", "Active",
            "Active", "Active", "Maintenance", "Active",
            "Active", "Active", "Active", "Active",
            "Active", "Active", "Active", "Retired"
        ] * 5,
        "Purchase Date": pd.date_range(start="2020-01-01", periods=100, freq="10D"),
        "Value": [
            1200, 1800, 2500, 900,
            450, 800, 350, 650,
            400, 80, 40, 120,
            150, 200, 50, 300,
            500, 400, 200, 1500
        ] * 5,
    }

    df = pd.DataFrame(data)
    return (df,)


@app.cell
def _(df):
    # Extract unique values for filter options
    categories = sorted(df["Category"].unique().tolist())
    types = sorted(df["Type"].unique().tolist())
    owners = sorted(df["Owner"].unique().tolist())
    locations = sorted(df["Location"].unique().tolist())
    statuses = sorted(df["Status"].unique().tolist())

    # Get value range for slider
    min_value = int(df["Value"].min())
    max_value = int(df["Value"].max())

    return categories, locations, max_value, min_value, owners, statuses, types


@app.cell
def _(categories, locations, max_value, min_value, mo, owners, statuses, types):
    # Create filter widgets in sidebar
    with mo.sidebar():
        mo.md("## Filters").left()

        # Text search filter
        search = mo.ui.text(
            placeholder="Search assets...",
            label="Search",
            full_width=True
        )

        mo.md("---")

        # Category filter (multiselect)
        category_filter = mo.ui.multiselect(
            options=categories,
            label="Category",
            full_width=True
        )

        # Type filter (multiselect)
        type_filter = mo.ui.multiselect(
            options=types,
            label="Type",
            full_width=True
        )

        # Owner filter (multiselect)
        owner_filter = mo.ui.multiselect(
            options=owners,
            label="Owner/Department",
            full_width=True
        )

        # Location filter (multiselect)
        location_filter = mo.ui.multiselect(
            options=locations,
            label="Location",
            full_width=True
        )

        # Status filter (multiselect)
        status_filter = mo.ui.multiselect(
            options=statuses,
            label="Status",
            full_width=True
        )

        # Value range filter
        value_range = mo.ui.range_slider(
            start=min_value,
            stop=max_value,
            step=50,
            label="Value Range ($)",
            show_value=True,
            full_width=True
        )

        # Date range filter
        date_filter = mo.ui.date_range(
            label="Purchase Date Range",
            start="2020-01-01",
            stop="2023-12-31"
        )

        mo.md("---")

        # Reset button
        reset_button = mo.ui.button(label="Reset All Filters")

        # Display all filters
        mo.vstack([
            search,
            category_filter,
            type_filter,
            owner_filter,
            location_filter,
            status_filter,
            value_range,
            date_filter,
            reset_button
        ], align="stretch")

    return (
        category_filter,
        date_filter,
        location_filter,
        owner_filter,
        reset_button,
        search,
        status_filter,
        type_filter,
        value_range,
    )


@app.cell
def _(
    category_filter,
    date_filter,
    df,
    location_filter,
    owner_filter,
    pd,
    reset_button,
    search,
    status_filter,
    type_filter,
    value_range,
):
    # Apply filters to dataframe
    def apply_filters(dataframe):
        filtered = dataframe.copy()

        # Don't apply filters if reset was just clicked
        if reset_button.value:
            return dataframe

        # Text search filter
        if search.value:
            search_term = search.value.lower()
            filtered = filtered[
                filtered["Asset Name"].str.lower().str.contains(search_term) |
                filtered["Asset ID"].str.lower().str.contains(search_term)
            ]

        # Category filter
        if category_filter.value:
            filtered = filtered[filtered["Category"].isin(category_filter.value)]

        # Type filter
        if type_filter.value:
            filtered = filtered[filtered["Type"].isin(type_filter.value)]

        # Owner filter
        if owner_filter.value:
            filtered = filtered[filtered["Owner"].isin(owner_filter.value)]

        # Location filter
        if location_filter.value:
            filtered = filtered[filtered["Location"].isin(location_filter.value)]

        # Status filter
        if status_filter.value:
            filtered = filtered[filtered["Status"].isin(status_filter.value)]

        # Value range filter
        if value_range.value:
            min_val, max_val = value_range.value
            filtered = filtered[
                (filtered["Value"] >= min_val) & (filtered["Value"] <= max_val)
            ]

        # Date range filter
        if date_filter.value:
            start_date, end_date = date_filter.value
            filtered = filtered[
                (pd.to_datetime(filtered["Purchase Date"]).dt.date >= start_date) &
                (pd.to_datetime(filtered["Purchase Date"]).dt.date <= end_date)
            ]

        return filtered

    filtered_df = apply_filters(df)
    return apply_filters, filtered_df


@app.cell
def _(filtered_df, mo):
    # Display metrics
    total_count = len(filtered_df)
    total_value = filtered_df["Value"].sum()
    avg_value = filtered_df["Value"].mean() if total_count > 0 else 0

    mo.md(f"""
    ### Results Summary

    <div style="display: flex; gap: 20px; margin: 20px 0;">
        <div style="background: #f0f9ff; padding: 20px; border-radius: 8px; flex: 1;">
            <div style="font-size: 14px; color: #0369a1;">Total Assets</div>
            <div style="font-size: 32px; font-weight: bold; color: #0c4a6e;">{total_count:,}</div>
        </div>
        <div style="background: #f0fdf4; padding: 20px; border-radius: 8px; flex: 1;">
            <div style="font-size: 14px; color: #15803d;">Total Value</div>
            <div style="font-size: 32px; font-weight: bold; color: #14532d;">${total_value:,.0f}</div>
        </div>
        <div style="background: #fef3c7; padding: 20px; border-radius: 8px; flex: 1;">
            <div style="font-size: 14px; color: #a16207;">Average Value</div>
            <div style="font-size: 32px; font-weight: bold; color: #713f12;">${avg_value:,.0f}</div>
        </div>
    </div>
    """)
    return avg_value, total_count, total_value


@app.cell
def _(filtered_df, mo):
    # Display breakdown by category
    if len(filtered_df) > 0:
        category_counts = filtered_df["Category"].value_counts().to_dict()
        status_counts = filtered_df["Status"].value_counts().to_dict()

        category_items = "".join([
            f"<li><strong>{cat}:</strong> {count}</li>"
            for cat, count in sorted(category_counts.items())
        ])

        status_items = "".join([
            f"<li><strong>{status}:</strong> {count}</li>"
            for status, count in sorted(status_counts.items())
        ])

        mo.md(f"""
        <div style="display: flex; gap: 20px; margin: 20px 0;">
            <div style="flex: 1; background: white; padding: 15px; border-radius: 8px; border: 1px solid #e5e7eb;">
                <h4 style="margin-top: 0;">By Category</h4>
                <ul style="margin: 0;">{category_items}</ul>
            </div>
            <div style="flex: 1; background: white; padding: 15px; border-radius: 8px; border: 1px solid #e5e7eb;">
                <h4 style="margin-top: 0;">By Status</h4>
                <ul style="margin: 0;">{status_items}</ul>
            </div>
        </div>
        """)
    else:
        mo.md("*No assets match the current filters.*").callout(kind="warn")
    return category_counts, category_items, status_counts, status_items


@app.cell
def _(filtered_df, mo):
    # Display the filtered data table
    if len(filtered_df) > 0:
        mo.ui.table(
            filtered_df,
            selection="multi",
            pagination=True,
            page_size=20,
            label=f"Asset Inventory ({len(filtered_df)} items)"
        )
    return


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    return mo, pd


if __name__ == "__main__":
    app.run()
