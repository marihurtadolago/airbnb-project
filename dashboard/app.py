"""Local, aggregate-only interface for the Madrid warehouse."""

import altair as alt
import duckdb
import streamlit as st
from dashboard.queries import by_area, read, snapshots
from pipeline.utils import WAREHOUSE_FILE

st.set_page_config(page_title="Madrid • Rental observatory", layout="wide")
st.caption("MADRID    /    SHORT-TERM RENTAL OBSERVATORY")
st.title("Where are Madrid’s short-term rentals?")
if not WAREHOUSE_FILE.exists():
    st.info("Run python -m pipeline.run_daily to load the first snapshot.")
    st.stop()


@st.cache_data(max_entries=3)
def load(snapshot, revision):
    return read(snapshot)


try:
    versions = snapshots()
    if not versions:
        st.info("Waiting for the first successful load.")
        st.stop()
    a, b, c, d = st.columns(4)
    snapshot = a.selectbox("Publication", versions)
    homes, calendar, reviews = load(snapshot, WAREHOUSE_FILE.stat().st_mtime_ns)
except duckdb.Error:
    st.error(
        "Could not read the warehouse. Check the load logs and retry after the writer exits."
    )
    st.stop()

for box, key, label in [
    (b, "district", "District"),
    (c, "neighbourhood", "Neighbourhood"),
    (d, "room_type", "Room type"),
]:
    choice = box.selectbox(label, ["All"] + sorted(homes[key].unique()))
    if choice != "All":
        homes, calendar, reviews = [
            df[df[key] == choice] for df in (homes, calendar, reviews)
        ]

a, b, c, d = st.columns(4)
a.metric("Listings", f"{len(homes):,}")
known = homes.price.dropna()
b.metric("Median price", f"{known.median():,.2f}" if len(known) else "—")
c.metric(
    "Advertised availability",
    f"{homes.availability.mean():.1%}" if homes.availability.count() else "—",
)
d.metric("Reviews", f"{homes.reviews.sum():,}")
st.caption(
    f"{len(known):,} listings have a price. Values use source units, without currency conversion. "
    "Availability averages listing rates. Blocked dates and reviews cannot establish bookings."
)
st.divider()
area = "district" if homes.district.nunique() > 1 else "neighbourhood"
stats = by_area(homes, area)
leader = stats.iloc[0]
if len(stats) > 1:
    st.subheader(
        f"{leader[area]} accounts for {leader.listings/len(homes):.1%} of the selected listings"
    )
else:
    st.subheader(f"Selected area · {leader[area]}")
left, right = st.columns(2)
with left:
    option = st.radio(
        "Rank areas by",
        ["Listings", "Median price", "Reviews", "Availability"],
        horizontal=True,
    )
    field = {"Median price": "median"}.get(option, option.lower())
    top = stats.nlargest(10, field).dropna(subset=[field])
    bars = (
        alt.Chart(top)
        .mark_bar(color="#176961", cornerRadiusEnd=4)
        .encode(
            y=alt.Y(f"{area}:N", sort="-x", title=None),
            x=alt.X(
                f"{field}:Q",
                title=option,
                axis=alt.Axis(format=".0%" if field == "availability" else ",.0f"),
            ),
            tooltip=[
                area,
                "listings",
                "priced",
                alt.Tooltip("median", format=",.2f"),
                alt.Tooltip("availability", format=".1%"),
                "reviews",
            ],
        )
    )
    st.altair_chart(bars.properties(height=285), width="stretch")
    st.caption("Up to ten areas. Check the priced count before comparing small groups.")
with right:
    metric = st.radio("Monthly pattern", ["Available days", "Reviews"], horizontal=True)
    series = calendar if metric == "Available days" else reviews
    if series.empty:
        st.info("No observations for this selection.")
    else:
        vals = series.groupby("month").sum(numeric_only=True).reset_index()
        field, fmt = (
            ("rate", ".1%") if metric == "Available days" else ("reviews", ",.0f")
        )
        if field == "rate":
            vals["rate"] = vals.open_days / vals.days
        trend = (
            alt.Chart(vals)
            .mark_bar(color="#BB5034")
            .encode(
                x=alt.X("month:T", title=None, axis=alt.Axis(format="%b %y")),
                y=alt.Y(
                    field + ":Q",
                    title="Available share" if field == "rate" else "Reviews",
                    axis=alt.Axis(format=fmt),
                ),
                tooltip=[
                    alt.Tooltip("month:T", format="%B %Y"),
                    alt.Tooltip(field + ":Q", format=fmt),
                ],
            )
        )
        st.altair_chart(trend.properties(height=285), width="stretch")
        st.caption(
            "Months at the edges may be partial. Availability weights each recorded listing-day equally."
        )
st.subheader("Area comparisons")
st.dataframe(
    stats,
    hide_index=True,
    width="stretch",
    column_config={
        "availability": st.column_config.NumberColumn("Availability", format="percent"),
        "median": st.column_config.NumberColumn("Median price", format="%.2f"),
    },
)
st.download_button(
    "Download grouped CSV",
    stats.to_csv(index=False).encode("utf-8-sig"),
    f"madrid-{snapshot}-{area}.csv",
    "text/csv",
)
st.caption(
    "Inside Airbnb · Madrid · One publication per view. CSV availability is a fraction from 0 to 1."
)
