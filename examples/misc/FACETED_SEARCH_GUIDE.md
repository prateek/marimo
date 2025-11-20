# Building Faceted Search Interfaces in Marimo

This guide explains how to build interactive faceted search interfaces in Marimo, using the provided examples as a reference.

## Table of Contents

1. [What is Faceted Search?](#what-is-faceted-search)
2. [Core Components](#core-components)
3. [Basic Implementation](#basic-implementation)
4. [Advanced Features](#advanced-features)
5. [Best Practices](#best-practices)
6. [Examples](#examples)

## What is Faceted Search?

Faceted search is a user interface pattern that allows users to filter data by selecting values from multiple dimensions (facets). It's commonly used in e-commerce, data exploration, and business intelligence applications.

**Key characteristics:**
- Multiple independent filters that work together
- Real-time updates as filters are applied
- Visual feedback showing available options and counts
- Easy to add or remove filters

## Core Components

### 1. Data Loading

```python
import pandas as pd

# Load your data
df = pd.read_csv("your_data.csv")
# or create sample data
df = pd.DataFrame({...})
```

### 2. Filter UI Elements

Marimo provides several UI components for building filters:

```python
import marimo as mo

# Text search
search = mo.ui.text(placeholder="Search...", label="Search")

# Single selection dropdown
category = mo.ui.dropdown(
    options=["Option 1", "Option 2"],
    label="Category"
)

# Multiple selection
tags = mo.ui.multiselect(
    options=["Tag 1", "Tag 2", "Tag 3"],
    label="Tags"
)

# Range slider for numeric values
price = mo.ui.range_slider(
    start=0,
    stop=1000,
    step=10,
    label="Price Range",
    show_value=True
)

# Date range picker
dates = mo.ui.date_range(label="Date Range")
```

### 3. Sidebar Layout

Use the sidebar to organize filters on the left side:

```python
with mo.sidebar():
    mo.md("## Filters").left()
    search
    category
    tags
    price
    dates
```

### 4. Filter Application Logic

Create a function that applies all filters:

```python
def apply_filters(dataframe):
    filtered = dataframe.copy()

    # Text search
    if search.value:
        filtered = filtered[
            filtered["name"].str.contains(search.value, case=False)
        ]

    # Category filter
    if category.value:
        filtered = filtered[filtered["category"] == category.value]

    # Multi-select filter
    if tags.value:
        filtered = filtered[filtered["tag"].isin(tags.value)]

    # Range filter
    if price.value:
        min_price, max_price = price.value
        filtered = filtered[
            (filtered["price"] >= min_price) &
            (filtered["price"] <= max_price)
        ]

    # Date range filter
    if dates.value:
        start_date, end_date = dates.value
        filtered = filtered[
            (filtered["date"] >= start_date) &
            (filtered["date"] <= end_date)
        ]

    return filtered

filtered_df = apply_filters(df)
```

### 5. Results Display

Display the filtered results using tables or visualizations:

```python
# Display count
mo.md(f"**Showing {len(filtered_df)} results**")

# Interactive table
table = mo.ui.table(
    filtered_df,
    selection="multi",
    pagination=True,
    page_size=20
)
table
```

## Basic Implementation

See `faceted_search.py` for a complete basic implementation featuring:

- **Multiple filter types**: text search, multiselect, range sliders, date ranges
- **Sidebar layout**: filters organized on the left
- **Metrics dashboard**: total count, value, and averages
- **Breakdown views**: category and status distributions
- **Interactive table**: paginated results with multi-selection
- **Reset functionality**: clear all filters with one click

**Key features:**
```python
# Metrics display
total_count = len(filtered_df)
total_value = filtered_df["Value"].sum()
avg_value = filtered_df["Value"].mean()

# Breakdown by category
category_counts = filtered_df["Category"].value_counts()
```

## Advanced Features

See `faceted_search_advanced.py` for advanced features including:

### 1. Dynamic Facet Counts

Show how many items match each facet value:

```python
def get_facet_counts(df_to_analyze):
    """Calculate counts for each facet value"""
    return {
        "category": df_to_analyze["Category"].value_counts().to_dict(),
        "type": df_to_analyze["Type"].value_counts().to_dict(),
        "status": df_to_analyze["Status"].value_counts().to_dict(),
    }

facet_counts = get_facet_counts(filtered_df)
```

### 2. Visual Facet Display

Display facets with counts in an organized way:

```python
def create_facet_display(title, facet_key, all_options):
    counts = facet_counts.get(facet_key, {})

    items = []
    for option in all_options:
        count = counts.get(option, 0)
        if count > 0:
            items.append(
                f'<div style="display: flex; justify-content: space-between;">'
                f'<span>{option}</span>'
                f'<span style="color: #6b7280;">({count})</span>'
                f'</div>'
            )

    return mo.md(f"""
    <div style="padding: 12px; background: white; border-radius: 6px;">
        <div style="font-weight: 600;">{title}</div>
        {"".join(items)}
    </div>
    """)
```

### 3. Rich Metrics Dashboard

Use styled HTML for better visual presentation:

```python
mo.md(f"""
<div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 20px; border-radius: 12px; color: white;">
        <div style="font-size: 14px;">Total Assets</div>
        <div style="font-size: 36px; font-weight: bold;">{total_count:,}</div>
    </div>
    <!-- More metric cards -->
</div>
""")
```

### 4. Interactive Bar Charts

Create custom visualizations for breakdowns:

```python
def create_bar_chart(data_dict, title, color):
    max_count = max(data_dict.values())

    items = []
    for label, count in sorted(data_dict.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / max_count) * 100
        items.append(f"""
            <div style="margin: 8px 0;">
                <div style="display: flex; justify-content: space-between;">
                    <span>{label}</span>
                    <span style="font-weight: 600;">{count}</span>
                </div>
                <div style="background: #e5e7eb; height: 20px; border-radius: 4px;">
                    <div style="background: {color}; width: {percentage}%; height: 100%;"></div>
                </div>
            </div>
        """)

    return mo.Html("".join(items))
```

## Best Practices

### 1. Performance Optimization

- Use `.copy()` when filtering to avoid modifying the original dataframe
- Cache filter options that don't change (use `@app.cell` appropriately)
- Consider pagination for large datasets
- Use efficient pandas operations (vectorized operations instead of loops)

```python
# Good - vectorized operation
filtered = df[df["status"].isin(selected_statuses)]

# Avoid - loop-based filtering
filtered = df[df.apply(lambda row: row["status"] in selected_statuses, axis=1)]
```

### 2. User Experience

- Provide a "Reset All Filters" button
- Show count of matching results prominently
- Use appropriate filter types for each data type:
  - Text fields → `mo.ui.text()` with search
  - Categories with few values → `mo.ui.dropdown()` or `mo.ui.radio()`
  - Categories with many values → `mo.ui.multiselect()`
  - Numeric ranges → `mo.ui.range_slider()`
  - Dates → `mo.ui.date_range()`
- Display "No results" messages when filters exclude all data
- Use callouts for important messages:
  ```python
  mo.md("No matches found").callout(kind="warn")
  ```

### 3. Layout Organization

- Keep filters in the sidebar for easy access
- Group related filters together
- Use visual separators (`mo.md("---")`) between filter groups
- Place the most commonly used filters at the top
- Display results count and metrics before the data table

### 4. Reactive Updates

Marimo's reactive paradigm automatically updates dependent cells:

```python
# Cell 1: Define filters
category_filter = mo.ui.multiselect(options=categories)

# Cell 2: Apply filters (automatically runs when category_filter changes)
filtered_df = apply_filters(df)

# Cell 3: Display results (automatically runs when filtered_df changes)
mo.ui.table(filtered_df)
```

This means you don't need to write any event handlers - Marimo handles reactivity automatically!

### 5. Handle Edge Cases

```python
def apply_filters(dataframe):
    filtered = dataframe.copy()

    # Handle reset button
    if reset_button.value:
        return dataframe

    # Check for None or empty values
    if search.value:  # Only apply if value exists
        filtered = filtered[
            filtered["name"].str.contains(search.value, case=False, na=False)
        ]

    # Handle empty results
    if len(filtered) == 0:
        return pd.DataFrame(columns=dataframe.columns)  # Return empty with same structure

    return filtered
```

## Examples

### Example 1: Basic Faceted Search
**File:** `faceted_search.py`

Features:
- Asset inventory with 100 items
- 7 different filter types
- Sidebar layout
- Metrics dashboard
- Category and status breakdowns
- Interactive table with pagination

**Use this when:** You need a straightforward faceted search with standard filters and metrics.

### Example 2: Advanced Faceted Search
**File:** `faceted_search_advanced.py`

Features:
- Larger dataset (200 items)
- Dynamic facet counts
- Visual facet displays
- Gradient-styled metric cards
- Custom bar chart visualizations
- Real-time count updates

**Use this when:** You need sophisticated features like dynamic facet counts and rich visualizations.

### Example 3: Simple Filterable Table
**File:** `filterable_table.py`

Features:
- Minimal implementation
- 2 dropdowns + 1 range slider
- Horizontal filter layout
- Simple table display

**Use this when:** You need a quick, minimal filtering solution without a sidebar.

## Customization Guide

### Adding a New Filter Type

1. **Create the UI element:**
   ```python
   new_filter = mo.ui.multiselect(
       options=df["new_column"].unique().tolist(),
       label="New Filter"
   )
   ```

2. **Add to sidebar:**
   ```python
   with mo.sidebar():
       # ... existing filters
       new_filter
   ```

3. **Update filter logic:**
   ```python
   def apply_filters(dataframe):
       # ... existing filters

       if new_filter.value:
           filtered = filtered[filtered["new_column"].isin(new_filter.value)]

       return filtered
   ```

4. **Add to facet counts (for advanced version):**
   ```python
   facet_counts["new_column"] = filtered_df["new_column"].value_counts().to_dict()
   ```

### Adapting to Your Data

1. **Load your data:**
   ```python
   df = pd.read_csv("your_data.csv")
   # or
   df = pd.read_sql(query, connection)
   ```

2. **Update column names:**
   - Replace `"Asset Name"`, `"Category"`, etc. with your column names
   - Update filter labels to match your domain

3. **Adjust filter types:**
   - Use `mo.ui.dropdown()` for single-selection fields
   - Use `mo.ui.multiselect()` for multi-selection fields
   - Use `mo.ui.range_slider()` for numeric fields
   - Use `mo.ui.date_range()` for date fields
   - Use `mo.ui.text()` for text search

4. **Customize metrics:**
   ```python
   # Calculate relevant metrics for your data
   total_items = len(filtered_df)
   average_price = filtered_df["price"].mean()
   sum_quantity = filtered_df["quantity"].sum()
   ```

5. **Update visualizations:**
   - Modify breakdown categories to show relevant dimensions
   - Adjust colors and styling to match your brand
   - Add domain-specific charts (e.g., time series, geographic maps)

## Troubleshooting

### Filters not updating

**Problem:** Changes to filters don't update the results.

**Solution:** Ensure your filter application is in a separate cell that references the filter widgets:

```python
# Cell 1: Create filters
category_filter = mo.ui.multiselect(...)

# Cell 2: Apply filters (separate cell!)
filtered_df = apply_filters(df)
```

### "NoneType" errors

**Problem:** Getting errors about `None` values.

**Solution:** Always check if filter values exist before using them:

```python
if filter.value:  # Check for None or empty
    filtered = filtered[filtered["col"] == filter.value]
```

### Performance issues

**Problem:** Interface is slow with large datasets.

**Solutions:**
- Enable pagination: `mo.ui.table(df, pagination=True, page_size=50)`
- Filter data before computing facet counts
- Use efficient pandas operations
- Consider data sampling for very large datasets

### Filters showing empty options

**Problem:** Filter options include values that have zero results.

**Solution:** For advanced implementations, dynamically update options based on filtered data:

```python
# Recalculate options based on current filters
available_categories = filtered_df["Category"].unique().tolist()
```

## Next Steps

- Explore the example notebooks: `faceted_search.py` and `faceted_search_advanced.py`
- Run them with: `uvx marimo edit --sandbox examples/misc/faceted_search.py`
- Customize them with your own data
- Add visualizations using `mo.ui.altair_chart()` or `mo.ui.plotly()`
- Integrate with databases using pandas `read_sql()`
- Deploy your faceted search interface with `marimo run app.py`

## Additional Resources

- [Marimo Documentation](https://docs.marimo.io/)
- [Working with Data Guide](https://docs.marimo.io/guides/working_with_data/)
- [Interactivity Guide](https://docs.marimo.io/guides/interactivity/)
- [UI Components API](https://docs.marimo.io/api/inputs/)
- [Layout Components](https://docs.marimo.io/api/layouts/)
