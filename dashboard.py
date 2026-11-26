import re
import hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta

import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from bs4 import BeautifulSoup


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Forensic Timeline",
    page_icon="🔎",
    layout="wide"
)

st.title("Forensic Timeline")
st.caption("CASE 100 | Digital Forensics | Evidence Analysis")


# ==========================================
# VISUAL THEME
# ==========================================
# Colors follow the entity (category), never its rank, so a category keeps
# the same color across every chart and every filter state. Light and dark
# steps are separate, validated palettes - not an automatic flip.

def theme_mode():

    try:
        mode = st.context.theme.type
    except AttributeError:
        mode = None

    return mode if mode in ("light", "dark") else "light"


MODE = theme_mode()

PALETTE = {
    "light": {
        "blue": "#2a78d6", "orange": "#eb6834", "aqua": "#1baf7a",
        "yellow": "#eda100", "magenta": "#e87ba4", "green": "#008300",
        "violet": "#6250d6", "red": "#e34948", "gray": "#898781",
        "surface": "#fcfcfb", "ink": "#0b0b0b", "ink_2": "#52514e",
        "muted": "#898781", "grid": "#e1e0d9", "axis": "#c3c2b7",
        "ramp": ["#f0efec", "#cde2fb", "#9ec5f4", "#6da7ec",
                 "#3987e5", "#256abf", "#184f95", "#0d366b"],
    },
    "dark": {
        "blue": "#3987e5", "orange": "#d95926", "aqua": "#199e70",
        "yellow": "#c98500", "magenta": "#d55181", "green": "#0ca30c",
        "violet": "#9085e9", "red": "#e66767", "gray": "#898781",
        "surface": "#1a1a19", "ink": "#f0efec", "ink_2": "#c3c2b7",
        "muted": "#898781", "grid": "#2c2c2a", "axis": "#383835",
        "ramp": ["#232322", "#104281", "#184f95", "#256abf",
                 "#3987e5", "#6da7ec", "#9ec5f4", "#cde2fb"],
    },
}[MODE]

# Fixed category -> (color, marker symbol). The three app-lifecycle
# categories share a hue family and are separated by marker shape, so the
# palette never needs a ninth generated color.

CATEGORY_STYLE = {
    "Search": ("blue", "circle"),
    "Website or Page Visit": ("orange", "circle"),
    "Application Usage": ("aqua", "circle"),
    "Video Activity": ("yellow", "circle"),
    "Notification": ("magenta", "circle"),
    "Installation": ("green", "diamond"),
    "Acquisition": ("green", "square"),
    "Update": ("green", "triangle-up"),
    "Email": ("violet", "circle"),
    "Device Interaction": ("red", "circle"),
    "Other Activity": ("gray", "circle"),
}

CATEGORY_ORDER = list(CATEGORY_STYLE)


def category_color(category):
    return PALETTE[CATEGORY_STYLE.get(category, ("gray", ""))[0]]


def category_symbol(category):
    return CATEGORY_STYLE.get(category, ("", "circle"))[1]


FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'


def base_layout(height, **extra):

    layout = dict(
        height=height,
        font=dict(family=FONT, size=13, color=PALETTE["ink_2"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=20, t=30, b=10),
        hoverlabel=dict(
            bgcolor=PALETTE["surface"],
            bordercolor=PALETTE["axis"],
            font=dict(family=FONT, color=PALETTE["ink"], size=12),
            align="left"
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="left", x=0,
            font=dict(color=PALETTE["ink_2"]),
            title_text=""
        ),
        xaxis=dict(
            gridcolor=PALETTE["grid"],
            linecolor=PALETTE["axis"],
            zeroline=False,
            tickfont=dict(color=PALETTE["muted"])
        ),
        yaxis=dict(
            gridcolor=PALETTE["grid"],
            linecolor=PALETTE["axis"],
            zeroline=False,
            tickfont=dict(color=PALETTE["muted"])
        ),
    )

    layout.update(extra)

    return layout


def show_chart(fig):

    st.plotly_chart(
        fig,
        theme=None,
        width="stretch",
        config={"displaylogo": False}
    )


# ==========================================
# TIMESTAMP CONVERSION
# ==========================================

TIMEZONES = {
    "EDT": -4,
    "EST": -5,
    "UTC": 0,
    "GMT": 0,
    "PDT": -7,
    "PST": -8
}


def convert_timestamp(value):

    try:
        date, zone = value.rsplit(" ", 1)

        dt = datetime.strptime(
            date,
            "%b %d, %Y, %I:%M:%S %p"
        )

        return dt.replace(
            tzinfo=timezone(
                timedelta(hours=TIMEZONES[zone])
            )
        ).astimezone(timezone.utc)

    except (ValueError, KeyError):
        return None


# ==========================================
# HTML PARSER
# ==========================================

TIMESTAMP_PATTERN = re.compile(
    r"[A-Z][a-z]{2} \d{1,2}, \d{4}, "
    r"\d{1,2}:\d{2}:\d{2}\s[AP]M [A-Z]{2,5}"
)

PRODUCT_PATTERN = re.compile(
    r"Products:\s*(.*?)(?=\s+(?:Details|Locations|Why is this activity):|$)"
)


def parse_html(file_bytes, file_name):

    soup = BeautifulSoup(file_bytes, "html.parser")

    records = []

    for index, block in enumerate(soup.select(".outer-cell")):

        # Takeout uses a narrow no-break space before AM/PM.
        text = (
            block.get_text(" ", strip=True)
            .replace(" ", " ")
            .replace("\xa0", " ")
        )

        match = TIMESTAMP_PATTERN.search(text)

        if not match:
            continue

        original = match.group()

        converted = convert_timestamp(original)

        product = PRODUCT_PATTERN.search(text)

        source = product.group(1).strip() if product else file_name

        links = [
            link.get("href", "")
            for link in block.find_all("a", href=True)
        ]

        records.append({
            "timestamp_utc": converted.isoformat() if converted else "",
            "original_timestamp": original,
            "source_file": file_name,
            "source_reference": f"HTML activity block {index}",
            "event_type": "GOOGLE_ACTIVITY",
            "description": text,
            "source": source,
            "urls": " | ".join(links)
        })

    return pd.DataFrame(records)


# ==========================================
# EVENT DESCRIPTION & CLASSIFICATION
# ==========================================

PREFIXES = {
    "APP_INSTALLATION": "Installation recorded: ",
    "APP_ACQUISITION": "Acquired: ",
    "APP_LAST_UPDATE": "Last update recorded: "
}

TYPE_CATEGORIES = {
    "app_installation": "Installation",
    "app_last_update": "Update",
    "app_acquisition": "Acquisition",
    "email": "Email"
}

VERB_CATEGORIES = [
    ("visited", "Website or Page Visit"),
    ("searched", "Search"),
    ("used", "Application Usage"),
    ("watched", "Video Activity"),
    ("interacted", "Device Interaction")
]


def extract_event(row):

    description = str(row["description"])

    original = str(row["original_timestamp"])

    if original and original in description:
        description = description.split(original, 1)[0]

    source = str(row["source"])

    if description.startswith(source + " "):
        description = description[len(source):]

    return PREFIXES.get(row["event_type"], "") + description.strip()


def classify_event(row):

    event = row["event"].lower()

    event_type = str(row["event_type"]).lower()

    if event_type in TYPE_CATEGORIES:
        return TYPE_CATEGORIES[event_type]

    for verb, category in VERB_CATEGORIES:
        if event.startswith(verb):
            return category

    if "notification" in event:
        return "Notification"

    return "Other Activity"


REQUIRED_COLUMNS = {
    "timestamp_utc",
    "original_timestamp",
    "source_file",
    "description",
    "event_type"
}


@st.cache_data(show_spinner="Processing evidence...")
def load_evidence(file_bytes, file_name):
    """Parse and enrich an evidence file. Cached on the file contents,
    so filter changes never re-parse the upload."""

    if file_name.lower().endswith(".html"):
        df = parse_html(file_bytes, file_name)

    elif file_name.lower().endswith(".csv"):
        from io import BytesIO
        df = pd.read_csv(BytesIO(file_bytes), dtype=str)

    else:
        raise ValueError("Unsupported file format.")

    if df.empty:
        return df

    missing = REQUIRED_COLUMNS - set(df.columns)

    if missing:
        raise ValueError(
            "Invalid evidence file structure. Missing columns: "
            + ", ".join(sorted(missing))
        )

    df = df.fillna("")

    if "source" not in df.columns:
        df["source"] = df["source_file"].apply(
            lambda value: (
                Path(str(value)).parent.name
                or Path(str(value)).name
            )
        )

    for column in ("source_reference", "urls"):
        if column not in df.columns:
            df[column] = ""

    df["timestamp"] = pd.to_datetime(
        df["timestamp_utc"],
        utc=True,
        errors="coerce",
        format="mixed"
    )

    df["event"] = df.apply(extract_event, axis=1)

    df["category"] = df.apply(classify_event, axis=1)

    df = df.sort_values(
        "timestamp",
        na_position="last",
        kind="stable"
    ).reset_index(drop=True)

    df["record_id"] = df.index + 1

    return df


# ==========================================
# MANUAL FILE UPLOAD
# ==========================================

st.sidebar.header("Evidence Management")

uploaded = st.sidebar.file_uploader(
    "Upload evidence file",
    type=["html", "csv"],
    accept_multiple_files=False
)


if uploaded is None:

    st.info("No evidence loaded.")

    st.markdown("""
    ### Start a forensic investigation

    Upload an evidence file using the sidebar.

    **Supported formats:**

    - Google Takeout MyActivity HTML
    - Forensic Timeline CSV

    Once uploaded, the evidence will be processed
    and displayed chronologically.

    No files are loaded automatically.
    """)

    st.stop()


# ==========================================
# FILE IDENTIFICATION
# ==========================================

file_bytes = uploaded.getvalue()

file_hash = hashlib.sha256(file_bytes).hexdigest()

st.sidebar.success("Evidence file loaded")

st.sidebar.write("**Filename**")
st.sidebar.write(uploaded.name)

st.sidebar.write("**File size**")
st.sidebar.write(f"{len(file_bytes):,} bytes")

with st.sidebar.expander("SHA-256 Hash"):
    st.code(file_hash)


# ==========================================
# LOAD EVIDENCE
# ==========================================

try:
    df = load_evidence(file_bytes, uploaded.name)

except Exception as error:
    st.error(f"Unable to process evidence: {error}")
    st.stop()


if df.empty:
    st.warning("No supported activity records found.")
    st.stop()


# ==========================================
# INVESTIGATION FILTERS
# ==========================================

st.sidebar.divider()

st.sidebar.header("Investigation Filters")

valid_dates = df["timestamp"].dropna()

date_range = None

if not valid_dates.empty:

    first = valid_dates.min().date()
    last = valid_dates.max().date()

    date_range = st.sidebar.date_input(
        "Date range (UTC)",
        value=(first, last),
        min_value=first,
        max_value=last
    )

    include_unresolved = st.sidebar.checkbox(
        "Include unresolved timestamps",
        value=True
    )

sources = sorted(df["source"].unique())

selected_sources = st.sidebar.multiselect(
    "Evidence source",
    sources,
    default=sources
)

categories = [c for c in CATEGORY_ORDER if c in set(df["category"])]

selected_categories = st.sidebar.multiselect(
    "Event category",
    categories,
    default=categories
)

keyword = st.sidebar.text_input(
    "Search evidence",
    placeholder="KingoRoot, Kik, Samsung..."
)

filtered = df[
    df["source"].isin(selected_sources)
    & df["category"].isin(selected_categories)
]

if keyword:

    filtered = filtered[
        filtered["description"].str.contains(keyword, case=False, regex=False)
        | filtered["urls"].str.contains(keyword, case=False, regex=False)
    ]

if date_range is not None and len(date_range) == 2:

    in_range = filtered["timestamp"].dt.date.between(
        date_range[0], date_range[1]
    )

    if include_unresolved:
        in_range = in_range | filtered["timestamp"].isna()

    filtered = filtered[in_range.fillna(False)]

filtered = filtered.copy()


# ==========================================
# SUMMARY METRICS
# ==========================================

st.subheader("Evidence Overview")

if filtered.empty:
    st.warning("No matching evidence records.")
    st.stop()

total = len(filtered)

valid = filtered.dropna(subset=["timestamp"])

resolved = len(valid)

coverage = resolved / total * 100 if total else 0


def format_gap(delta):

    hours = delta.total_seconds() / 3600

    if hours < 1:
        return f"{delta.total_seconds() / 60:.0f} min"

    if hours < 48:
        return f"{hours:.1f} h"

    return f"{hours / 24:.1f} days"


a, b, c, d, e = st.columns(5)

a.metric(
    "Evidence Records", f"{total:,}",
    delta=f"of {len(df):,} total" if total != len(df) else None,
    delta_color="off"
)

b.metric("Evidence Sources", filtered["source"].nunique())

c.metric(
    "UTC Coverage", f"{coverage:.1f}%",
    delta=f"{total - resolved:,} unresolved" if total != resolved else None,
    delta_color="off"
)

if not valid.empty:

    busiest = valid["timestamp"].dt.date.value_counts()

    d.metric(
        "Busiest Day (UTC)",
        f"{busiest.index[0]:%d %b %Y}",
        delta=f"{busiest.iloc[0]:,} events",
        delta_color="off"
    )

    gaps = valid["timestamp"].diff()

    if len(valid) > 1 and gaps.max() > pd.Timedelta(0):

        gap_end = gaps.idxmax()
        gap_start_time = valid.loc[gap_end, "timestamp"] - gaps.max()

        e.metric(
            "Longest Inactivity Gap",
            format_gap(gaps.max()),
            delta=f"from {gap_start_time:%d %b %Y}",
            delta_color="off",
            help=(
                "Longest interval between consecutive events in the "
                "current selection. Gaps may indicate device downtime, "
                "data deletion or missing evidence sources."
            )
        )

    st.caption(
        f"Investigation period: "
        f"{valid['timestamp'].min():%d %B %Y %H:%M} — "
        f"{valid['timestamp'].max():%d %B %Y %H:%M} UTC"
    )


# ==========================================
# INTERACTIVE FORENSIC TIMELINE
# ==========================================

st.divider()

st.subheader("Interactive Event Timeline")

lane_mode = st.segmented_control(
    "Group lanes by",
    ["Category", "Evidence source"],
    default="Category"
)

lane_column = "source" if lane_mode == "Evidence source" else "category"

st.caption(
    "Each lane is one "
    + ("evidence source" if lane_column == "source" else "event category")
    + ". Drag to zoom, double-click to reset, use the slider below to scrub."
)


def short(text, limit=110):
    text = str(text)
    return text if len(text) <= limit else text[:limit - 1] + "…"


if valid.empty:

    st.info("No events with a resolved timestamp to plot.")

else:

    lanes = (
        valid[lane_column]
        .value_counts()
        .index
        .tolist()
    )

    # Most active lane at the top.
    lanes = lanes[::-1]

    # SVG keeps the range-slider preview; WebGL only when the volume needs it.
    Scatter = go.Scattergl if len(valid) > 5000 else go.Scatter

    fig = go.Figure()

    for category in [c for c in CATEGORY_ORDER if c in set(valid["category"])]:

        part = valid[valid["category"] == category]

        fig.add_trace(Scatter(
            x=part["timestamp"],
            y=part[lane_column],
            mode="markers",
            name=f"{category} ({len(part):,})",
            marker=dict(
                size=10,
                symbol=category_symbol(category),
                color=category_color(category),
                opacity=0.9,
                line=dict(width=1.5, color=PALETTE["surface"])
            ),
            customdata=list(zip(
                part["event"].map(short),
                part["original_timestamp"],
                part["source"],
                part["record_id"]
            )),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "%{x|%Y-%m-%d %H:%M:%S} UTC<br>"
                "Original: %{customdata[1]}<br>"
                f"Category: {category}<br>"
                "Source: %{customdata[2]}<br>"
                "Record #%{customdata[3]}"
                "<extra></extra>"
            )
        ))

    fig.update_layout(**base_layout(
        height=max(320, 70 + 46 * len(lanes)) + 90,
        hovermode="closest",
        hoverdistance=30,
        legend=dict(
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="left", x=0,
            font=dict(color=PALETTE["ink_2"])
        ),
    ))

    fig.update_yaxes(
        categoryorder="array",
        categoryarray=lanes,
        showgrid=True,
        tickfont=dict(color=PALETTE["ink_2"]),
        title_text=""
    )

    fig.update_xaxes(
        showgrid=False,
        title_text="",
        rangeslider=dict(
            visible=True,
            thickness=0.08,
            bgcolor="rgba(0,0,0,0)",
            bordercolor=PALETTE["axis"],
            borderwidth=1
        ),
        rangeselector=dict(
            buttons=[
                dict(count=1, label="1d", step="day", stepmode="backward"),
                dict(count=7, label="1w", step="day", stepmode="backward"),
                dict(count=1, label="1m", step="month", stepmode="backward"),
                dict(step="all", label="All")
            ],
            bgcolor=PALETTE["surface"],
            activecolor=PALETTE["grid"],
            bordercolor=PALETTE["axis"],
            borderwidth=1,
            font=dict(color=PALETTE["ink_2"]),
            x=1, xanchor="right", y=1.02, yanchor="bottom"
        )
    )

    show_chart(fig)


# ==========================================
# ACTIVITY OVER TIME
# ==========================================

def pick_bin(span):

    if span <= pd.Timedelta(days=3):
        return "h", "hour", "%d %b %H:00"

    if span <= pd.Timedelta(days=90):
        return "D", "day", "%d %b %Y"

    if span <= pd.Timedelta(days=730):
        return "W", "week", "week of %d %b %Y"

    return "M", "month", "%b %Y"


if not valid.empty:

    st.divider()

    st.subheader("Activity Volume")

    span = valid["timestamp"].max() - valid["timestamp"].min()

    freq, unit, label_format = pick_bin(span)

    naive = valid["timestamp"].dt.tz_convert(None)

    volume = (
        valid.assign(bucket=naive.dt.to_period(freq).dt.start_time)
        .groupby(["bucket", "category"])
        .size()
        .rename("events")
        .reset_index()
    )

    st.caption(
        f"Events per {unit} (UTC), stacked by category. "
        "Spikes and silences both deserve a closer look."
    )

    fig = go.Figure()

    for category in [c for c in CATEGORY_ORDER if c in set(volume["category"])]:

        part = volume[volume["category"] == category]

        fig.add_trace(go.Bar(
            x=part["bucket"],
            y=part["events"],
            name=category,
            marker=dict(
                color=category_color(category),
                line=dict(width=1, color=PALETTE["surface"])
            ),
            customdata=part["bucket"].dt.strftime(label_format),
            hovertemplate=(
                f"<b>{category}</b><br>"
                "%{customdata}<br>"
                "%{y:,} events<extra></extra>"
            )
        ))

    fig.update_layout(**base_layout(
        height=340,
        barmode="stack",
        bargap=0.15,
        hovermode="closest"
    ))

    fig.update_xaxes(showgrid=False, title_text="")
    fig.update_yaxes(title_text="Events", rangemode="tozero")

    show_chart(fig)


# ==========================================
# PATTERN OF LIFE & DISTRIBUTION
# ==========================================

st.divider()

st.subheader("Behavioural Patterns")

left, right = st.columns([3, 2], gap="large")

with left:

    st.markdown("**Pattern of life — weekday × hour (UTC)**")

    if valid.empty:

        st.info("No resolved timestamps.")

    else:

        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

        grid = (
            pd.crosstab(
                valid["timestamp"].dt.dayofweek,
                valid["timestamp"].dt.hour
            )
            .reindex(index=range(7), columns=range(24), fill_value=0)
        )

        ramp = PALETTE["ramp"]

        fig = go.Figure(go.Heatmap(
            z=grid.values,
            x=[f"{h:02d}" for h in range(24)],
            y=days,
            colorscale=[
                [i / (len(ramp) - 1), color]
                for i, color in enumerate(ramp)
            ],
            xgap=2,
            ygap=2,
            colorbar=dict(
                title=dict(text="Events", font=dict(color=PALETTE["muted"])),
                tickfont=dict(color=PALETTE["muted"]),
                outlinewidth=0,
                thickness=10
            ),
            hovertemplate=(
                "%{y} %{x}:00–%{x}:59 UTC<br>"
                "<b>%{z:,} events</b><extra></extra>"
            )
        ))

        fig.update_layout(**base_layout(height=320))

        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(showgrid=False, title_text="Hour of day (UTC)")

        show_chart(fig)

        st.caption(
            "Hours are UTC. Shift by the subject's local offset "
            "before drawing conclusions about sleep or work patterns."
        )

with right:

    st.markdown("**Events by category**")

    counts = (
        filtered["category"]
        .value_counts()
        .rename_axis("Category")
        .reset_index(name="Records")
        .sort_values("Records")
    )

    counts["Percentage"] = counts["Records"] / total * 100

    fig = go.Figure(go.Bar(
        x=counts["Records"],
        y=counts["Category"],
        orientation="h",
        marker=dict(
            color=[category_color(c) for c in counts["Category"]],
            line=dict(width=0)
        ),
        text=[
            f"{r:,}  ·  {p:.1f}%"
            for r, p in zip(counts["Records"], counts["Percentage"])
        ],
        textposition="outside",
        textfont=dict(color=PALETTE["ink_2"]),
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:,} records<extra></extra>"
    ))

    fig.update_layout(**base_layout(
        height=max(240, 40 + 34 * len(counts)),
        bargap=0.35,
        showlegend=False,
        margin=dict(l=10, r=90, t=10, b=10)
    ))

    fig.update_xaxes(
        showgrid=False,
        showticklabels=False,
        range=[0, counts["Records"].max() * 1.05]
    )
    fig.update_yaxes(showgrid=False, tickfont=dict(color=PALETTE["ink_2"]))

    show_chart(fig)


# ==========================================
# EVIDENCE SOURCES
# ==========================================

if filtered["source"].nunique() > 1:

    with st.expander(
        f"Evidence sources ({filtered['source'].nunique()})",
        expanded=False
    ):

        source_summary = (
            filtered.groupby("source")
            .agg(
                Records=("record_id", "size"),
                First=("timestamp", "min"),
                Last=("timestamp", "max")
            )
            .sort_values("Records", ascending=False)
            .reset_index()
            .rename(columns={"source": "Evidence Source"})
        )

        source_summary["Share"] = source_summary["Records"] / total

        st.dataframe(
            source_summary,
            width="stretch",
            hide_index=True,
            column_config={
                "Records": st.column_config.NumberColumn(format="%d"),
                "Share": st.column_config.ProgressColumn(
                    format="percent", min_value=0, max_value=1
                ),
                "First": st.column_config.DatetimeColumn(
                    "First event (UTC)", format="YYYY-MM-DD HH:mm"
                ),
                "Last": st.column_config.DatetimeColumn(
                    "Last event (UTC)", format="YYYY-MM-DD HH:mm"
                ),
            }
        )


# ==========================================
# CHRONOLOGICAL EVENT TABLE
# ==========================================

st.divider()

st.subheader("Chronological Event Reconstruction")

st.caption("Select a row to inspect the full evidence record below.")

filtered["Date and Time (UTC)"] = (
    filtered["timestamp"]
    .dt.strftime("%Y-%m-%d %H:%M:%S")
    .fillna("Unresolved")
)

table = filtered[[
    "record_id",
    "Date and Time (UTC)",
    "event",
    "category",
    "source",
    "original_timestamp"
]].rename(columns={
    "record_id": "#",
    "event": "Event",
    "category": "Category",
    "source": "Evidence Source",
    "original_timestamp": "Original Timestamp"
})

selection = st.dataframe(
    table,
    width="stretch",
    hide_index=True,
    height=460,
    on_select="rerun",
    selection_mode="single-row",
    column_config={
        "#": st.column_config.NumberColumn(width="small"),
        "Event": st.column_config.TextColumn(width="large"),
    }
)


# ==========================================
# INDIVIDUAL EVENT INSPECTION
# ==========================================

st.divider()

st.subheader("Individual Evidence Inspection")

records = filtered.reset_index(drop=True)

selected_rows = selection.selection.rows if selection else []

if selected_rows:

    selected = selected_rows[0]

else:

    selected = st.selectbox(
        "Select an event to investigate",
        options=range(len(records)),
        format_func=lambda index: (
            f"#{records.iloc[index]['record_id']} | "
            f"{records.iloc[index]['Date and Time (UTC)']} | "
            f"{short(records.iloc[index]['event'], 90)}"
        )
    )

record = records.iloc[selected]

st.markdown(f"### Record #{record['record_id']}")

st.info(record["event"])

left, right = st.columns(2)

with left:

    st.write("**UTC Timestamp**")
    st.code(str(record["timestamp_utc"]) or "Unresolved")

    st.write("**Original Timestamp**")
    st.code(str(record["original_timestamp"]))

    st.write("**Event Category**")
    st.write(record["category"])

with right:

    st.write("**Evidence Source**")
    st.write(record["source"])

    st.write("**Source File**")
    st.code(str(record["source_file"]))

    st.write("**Record Reference**")
    st.write(record.get("source_reference", "") or "—")


# SURROUNDING CONTEXT

if pd.notna(record["timestamp"]):

    window = pd.Timedelta(minutes=30)

    nearby = valid[
        (valid["timestamp"] - record["timestamp"]).abs() <= window
    ]

    with st.expander(
        f"Events within ±30 minutes ({len(nearby) - 1} others)",
        expanded=False
    ):
        st.dataframe(
            nearby[["record_id", "timestamp", "event", "category", "source"]]
            .rename(columns={
                "record_id": "#",
                "timestamp": "Date and Time (UTC)",
                "event": "Event",
                "category": "Category",
                "source": "Evidence Source"
            }),
            width="stretch",
            hide_index=True
        )


# ORIGINAL EVIDENCE

st.write("**Original Extracted Evidence**")

st.code(str(record["description"]), language="text", wrap_lines=True)

if record.get("urls", ""):

    st.write("**Extracted URLs**")

    st.code(
        str(record["urls"]).replace(" | ", "\n"),
        language="text"
    )


# ==========================================
# EXPORT FILTERED TIMELINE
# ==========================================

st.divider()

st.download_button(
    label="Download Filtered Timeline",
    data=filtered.drop(columns=["timestamp"]).to_csv(index=False).encode("utf-8"),
    file_name="filtered_forensic_timeline.csv",
    mime="text/csv"
)


# ==========================================
# FOOTER
# ==========================================

st.caption("CASE 100 | USB Drive with Google Takeout")

st.caption(
    "Evidence is processed without modifying "
    "the uploaded file. Timestamp conversions "
    "use recorded timezone labels and require "
    "forensic validation."
)
