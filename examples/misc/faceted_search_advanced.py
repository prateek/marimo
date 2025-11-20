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
        # Advanced Faceted Search with Dynamic Counts

        This example demonstrates an advanced faceted search interface with:
        - Dynamic facet counts that update as you apply filters
        - Real-time result metrics
        - Multiple filter types (multiselect, range, text search, date range)
        - Interactive data table with multi-selection

        **Try it:** Select filters in the sidebar and watch the counts update!
        """
    )
    return


@app.cell
def _(pd):
    # Sample asset data with more variety
    import random
    random.seed(42)

    n_assets = 200

    categories = ["Computer", "Mobile Device", "Peripheral", "Furniture",
                  "Office Equipment", "Communication", "Storage", "Audio"]

    types_by_category = {
        "Computer": ["Laptop", "Desktop", "Workstation"],
        "Mobile Device": ["Tablet", "Smartphone", "E-Reader"],
        "Peripheral": ["Monitor", "Keyboard", "Mouse", "Webcam", "Docking Station"],
        "Furniture": ["Desk", "Chair", "Filing Cabinet", "Bookshelf"],
        "Office Equipment": ["Printer", "Scanner", "Shredder", "Laminator"],
        "Communication": ["Phone", "Headset", "Conference System"],
        "Storage": ["External HDD", "External SSD", "NAS", "USB Drive"],
        "Audio": ["Speakers", "Headphones", "Microphone", "Sound System"]
    }

    owners = ["Engineering", "Design", "Sales", "Marketing", "HR", "Finance",
              "Operations", "Executive", "IT", "Customer Support"]

    locations = [f"Building {bld} - Floor {floor}"
                 for bld in ["A", "B", "C"]
                 for floor in range(1, 5)]

    statuses = ["Active", "Active", "Active", "Active", "Maintenance", "Retired"]

    data = []
    for i in range(1, n_assets + 1):
        category = random.choice(categories)
        asset_type = random.choice(types_by_category[category])

        data.append({
            "Asset ID": f"AST-{i:04d}",
            "Asset Name": f"{asset_type} - Unit {i}",
            "Category": category,
            "Type": asset_type,
            "Owner": random.choice(owners),
            "Location": random.choice(locations),
            "Status": random.choice(statuses),
            "Purchase Date": pd.Timestamp("2020-01-01") + pd.Timedelta(days=random.randint(0, 1400)),
            "Value": random.randint(5, 100) * 50,
        })

    df = pd.DataFrame(data)
    return (df,)


@app.cell
def _(df):
    # Extract unique values for filter options
    all_categories = sorted(df["Category"].unique().tolist())
    all_types = sorted(df["Type"].unique().tolist())
    all_owners = sorted(df["Owner"].unique().tolist())
    all_locations = sorted(df["Location"].unique().tolist())
    all_statuses = sorted(df["Status"].unique().tolist())

    # Get value range for slider
    min_value = int(df["Value"].min())
    max_value = int(df["Value"].max())

    # Get date range
    min_date = df["Purchase Date"].min().date()
    max_date = df["Purchase Date"].max().date()

    return (
        all_categories,
        all_locations,
        all_owners,
        all_statuses,
        all_types,
        max_date,
        max_value,
        min_date,
        min_value,
    )


@app.cell
def _(
    all_categories,
    all_locations,
    all_owners,
    all_statuses,
    all_types,
    max_value,
    min_value,
    mo,
):
    # Create filter widgets
    search = mo.ui.text(
        placeholder="Search assets...",
        label="Search",
        full_width=True
    )

    category_filter = mo.ui.multiselect(
        options=all_categories,
        label="Category",
        full_width=True
    )

    type_filter = mo.ui.multiselect(
        options=all_types,
        label="Type",
        full_width=True
    )

    owner_filter = mo.ui.multiselect(
        options=all_owners,
        label="Owner/Department",
        full_width=True
    )

    location_filter = mo.ui.multiselect(
        options=all_locations,
        label="Location",
        full_width=True
    )

    status_filter = mo.ui.multiselect(
        options=all_statuses,
        label="Status",
        full_width=True
    )

    value_range = mo.ui.range_slider(
        start=min_value,
        stop=max_value,
        step=100,
        label="Value Range ($)",
        show_value=True,
        full_width=True
    )

    date_filter = mo.ui.date_range(
        label="Purchase Date Range"
    )

    reset_button = mo.ui.button(label="Reset All Filters")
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
                filtered["Asset Name"].str.lower().str.contains(search_term, na=False) |
                filtered["Asset ID"].str.lower().str.contains(search_term, na=False)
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
def _(filtered_df):
    # Calculate facet counts for the filtered data
    def get_facet_counts(df_to_analyze):
        """Calculate counts for each facet value"""
        return {
            "category": df_to_analyze["Category"].value_counts().to_dict(),
            "type": df_to_analyze["Type"].value_counts().to_dict(),
            "owner": df_to_analyze["Owner"].value_counts().to_dict(),
            "location": df_to_analyze["Location"].value_counts().to_dict(),
            "status": df_to_analyze["Status"].value_counts().to_dict(),
        }

    facet_counts = get_facet_counts(filtered_df)
    return facet_counts, get_facet_counts


@app.cell
def _(all_categories, facet_counts, mo):
    # Create category facet display with counts
    def create_facet_display(title, facet_key, all_options):
        """Create a formatted facet display with counts"""
        counts = facet_counts.get(facet_key, {})

        items = []
        for option in all_options:
            count = counts.get(option, 0)
            if count > 0:
                items.append(
                    f'<div style="display: flex; justify-content: space-between; padding: 4px 0;">'
                    f'<span>{option}</span>'
                    f'<span style="color: #6b7280; font-weight: 500;">({count})</span>'
                    f'</div>'
                )

        items_html = "".join(items) if items else "<em>No matches</em>"

        return mo.md(f"""
        <div style="background: white; padding: 12px; border-radius: 6px; border: 1px solid #e5e7eb; margin-bottom: 12px;">
            <div style="font-weight: 600; margin-bottom: 8px; color: #374151;">{title}</div>
            <div style="font-size: 14px;">{items_html}</div>
        </div>
        """)

    category_facet_display = create_facet_display("Categories", "category", all_categories)
    return category_facet_display, create_facet_display


@app.cell
def _(
    all_locations,
    all_owners,
    all_statuses,
    all_types,
    create_facet_display,
):
    # Create other facet displays
    type_facet_display = create_facet_display("Types", "type", all_types)
    owner_facet_display = create_facet_display("Owners", "owner", all_owners)
    location_facet_display = create_facet_display("Locations", "location", all_locations)
    status_facet_display = create_facet_display("Status", "status", all_statuses)
    return (
        location_facet_display,
        owner_facet_display,
        status_facet_display,
        type_facet_display,
    )


@app.cell
def _(
    category_facet_display,
    category_filter,
    date_filter,
    location_facet_display,
    location_filter,
    mo,
    owner_facet_display,
    owner_filter,
    reset_button,
    search,
    status_facet_display,
    status_filter,
    type_facet_display,
    type_filter,
    value_range,
):
    # Build sidebar with filters and facet counts
    with mo.sidebar():
        mo.md("## Filters").left()

        search

        mo.md("---")

        # Active filters section
        category_filter
        type_filter
        owner_filter
        location_filter
        status_filter
        value_range
        date_filter

        mo.md("---")

        reset_button

        mo.md("---")
        mo.md("## Facet Counts").left()
        mo.md("*Showing counts for current filters*").callout(kind="info")

        # Display facet counts
        mo.vstack([
            category_facet_display,
            type_facet_display,
            owner_facet_display,
            location_facet_display,
            status_facet_display
        ], align="stretch")
    return


@app.cell
def _(filtered_df, mo):
    # Display metrics
    total_count = len(filtered_df)
    total_value = filtered_df["Value"].sum()
    avg_value = filtered_df["Value"].mean() if total_count > 0 else 0
    unique_owners = filtered_df["Owner"].nunique()
    unique_locations = filtered_df["Location"].nunique()

    mo.md(f"""
    ### Results Summary

    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin: 20px 0;">
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 12px; color: white;">
            <div style="font-size: 14px; opacity: 0.9;">Total Assets</div>
            <div style="font-size: 36px; font-weight: bold; margin: 8px 0;">{total_count:,}</div>
        </div>
        <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding: 20px; border-radius: 12px; color: white;">
            <div style="font-size: 14px; opacity: 0.9;">Total Value</div>
            <div style="font-size: 36px; font-weight: bold; margin: 8px 0;">${total_value:,.0f}</div>
        </div>
        <div style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); padding: 20px; border-radius: 12px; color: white;">
            <div style="font-size: 14px; opacity: 0.9;">Average Value</div>
            <div style="font-size: 36px; font-weight: bold; margin: 8px 0;">${avg_value:,.0f}</div>
        </div>
        <div style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%); padding: 20px; border-radius: 12px; color: white;">
            <div style="font-size: 14px; opacity: 0.9;">Departments</div>
            <div style="font-size: 36px; font-weight: bold; margin: 8px 0;">{unique_owners}</div>
        </div>
        <div style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); padding: 20px; border-radius: 12px; color: white;">
            <div style="font-size: 14px; opacity: 0.9;">Locations</div>
            <div style="font-size: 36px; font-weight: bold; margin: 8px 0;">{unique_locations}</div>
        </div>
    </div>
    """)
    return avg_value, total_count, total_value, unique_locations, unique_owners


@app.cell
def _(filtered_df, mo):
    # Display breakdown charts
    if len(filtered_df) > 0:
        category_counts = filtered_df["Category"].value_counts().head(10).to_dict()
        location_counts = filtered_df["Location"].value_counts().head(10).to_dict()

        def create_bar_chart(data_dict, title, color):
            items = []
            max_count = max(data_dict.values()) if data_dict else 1

            for label, count in sorted(data_dict.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / max_count) * 100
                items.append(f"""
                    <div style="margin: 8px 0;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                            <span style="font-size: 13px;">{label}</span>
                            <span style="font-weight: 600; color: {color};">{count}</span>
                        </div>
                        <div style="background: #e5e7eb; height: 20px; border-radius: 4px; overflow: hidden;">
                            <div style="background: {color}; height: 100%; width: {percentage}%; transition: width 0.3s;"></div>
                        </div>
                    </div>
                """)

            items_html = "".join(items)

            return f"""
            <div style="background: white; padding: 20px; border-radius: 12px; border: 1px solid #e5e7eb;">
                <h4 style="margin-top: 0; color: #1f2937;">{title}</h4>
                {items_html}
            </div>
            """

        charts_html = f"""
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0;">
            {create_bar_chart(category_counts, "Top Categories", "#667eea")}
            {create_bar_chart(location_counts, "Top Locations", "#f5576c")}
        </div>
        """

        mo.Html(charts_html)
    else:
        mo.md("*No assets match the current filters.*").callout(kind="warn")
    return category_counts, create_bar_chart, location_counts


@app.cell
def _(filtered_df, mo):
    # Display the filtered data table
    mo.md("### Asset Details")

    if len(filtered_df) > 0:
        # Format the dataframe for better display
        display_df = filtered_df.copy()
        display_df["Value"] = display_df["Value"].apply(lambda x: f"${x:,.0f}")
        display_df["Purchase Date"] = display_df["Purchase Date"].dt.strftime("%Y-%m-%d")

        table = mo.ui.table(
            display_df,
            selection="multi",
            pagination=True,
            page_size=25,
            label=f"Showing {len(display_df)} assets"
        )
        table
    else:
        mo.md("*No data to display*").callout(kind="neutral")
    return display_df, table


@app.cell
def _(mo, table):
    # Show selected items count
    if hasattr(table, 'value') and len(table.value) > 0:
        selected_count = len(table.value)
        selected_value = table.value["Value"].str.replace("$", "").str.replace(",", "").astype(float).sum()

        mo.md(f"""
        **Selected:** {selected_count} items (Total value: ${selected_value:,.0f})
        """).callout(kind="success")
    return


@app.cell
def _():
    import marimo as mo
    import pandas as pd
    return mo, pd


if __name__ == "__main__":
    app.run()
