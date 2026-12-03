import altair as alt
import pandas as pd
import streamlit as st


DATA_FILE = "wdbc.csv"

MEASUREMENT_NAMES = [
    "radius",
    "texture",
    "perimeter",
    "area",
    "smoothness",
    "compactness",
    "concavity",
    "concave_points",
    "symmetry",
    "fractal_dimension",
]

COLUMNS = (
    ["id", "diagnosis"]
    + [f"{name}_mean" for name in MEASUREMENT_NAMES]
    + [f"{name}_se" for name in MEASUREMENT_NAMES]
    + [f"{name}_worst" for name in MEASUREMENT_NAMES]
)


@st.cache_data
def load_data():
    return pd.read_csv(DATA_FILE, header=None, names=COLUMNS)


st.set_page_config(
    page_title="Tumor Measurements Explorer",
    page_icon="🩺",
    layout="wide",
)

st.title("Tumor Measurements Explorer")
st.write(
    "Explore measurements taken from 569 tumors. A **benign** tumor is not "
    "cancerous, while a **malignant** tumor is cancerous. "
    "Start with **Contrast B and M** to compare the two groups."
)
st.info(
    "**How to read this page:** B means benign, M means malignant, and "
    "`radius_mean` is the average tumor radius."
)

data = load_data()

comparison_choice = st.selectbox(
    "What would you like to compare?",
    options=["Contrast B and M", "All tumors", "Benign (B)", "Malignant (M)"],
)

if comparison_choice == "Benign (B)":
    filtered = data[data["diagnosis"] == "B"].copy()
elif comparison_choice == "Malignant (M)":
    filtered = data[data["diagnosis"] == "M"].copy()
else:
    filtered = data.copy()

filtered = filtered.assign(
    DiagnosisLabel=filtered["diagnosis"].map(
        {"B": "Benign", "M": "Malignant"}
    )
)
is_contrast = comparison_choice == "Contrast B and M"

st.subheader("At a glance")

if is_contrast:
    benign = filtered[filtered["diagnosis"] == "B"]
    malignant = filtered[filtered["diagnosis"] == "M"]
    metric_columns = st.columns(4)
    metric_columns[0].metric("Benign rows", f"{len(benign):,}")
    metric_columns[1].metric(
        "Benign median radius",
        f"{benign['radius_mean'].median():.2f}",
    )
    metric_columns[2].metric("Malignant rows", f"{len(malignant):,}")
    metric_columns[3].metric(
        "Malignant median radius",
        f"{malignant['radius_mean'].median():.2f}",
    )
    st.caption(
        "Benign tumors: 357 records. Malignant tumors: 212 records."
    )
else:
    metric_columns = st.columns(3)
    metric_columns[0].metric("Rows shown", f"{len(filtered):,}")
    metric_columns[1].metric(
        "Median radius",
        f"{filtered['radius_mean'].median():.2f}",
    )
    metric_columns[2].metric(
        "Mean area",
        f"{filtered['area_mean'].mean():.2f}",
    )
    st.caption(
        f"{len(filtered):,} tumor records are shown for this selection."
    )

st.caption(
    "**Median radius** is the middle value: half of the selected tumors are "
    "below it and half are above it."
)

left_chart, right_chart = st.columns(2)

with left_chart:
    st.subheader("1. How large are the tumors?")
    st.write(
        "This chart counts tumors in each average-radius range. "
        "In contrast mode, green bars show benign tumors and red bars show "
        "malignant tumors."
    )
    histogram_data = filtered.rename(columns={"radius_mean": "Mean radius"}).copy()
    bin_edges = pd.cut(
        histogram_data["Mean radius"],
        bins=12,
        retbins=True,
        include_lowest=True,
    )[1]
    histogram_data["Bin"] = pd.cut(
        histogram_data["Mean radius"],
        bins=bin_edges,
        include_lowest=True,
    )
    histogram_data["Bin label"] = histogram_data["Bin"].apply(
        lambda interval: f"{interval.left:.1f}-{interval.right:.1f}"
    )
    histogram_data["Bin start"] = histogram_data["Bin"].apply(
        lambda interval: interval.left
    )

    bin_order = (
        histogram_data[["Bin label", "Bin start"]]
        .drop_duplicates()
        .sort_values("Bin start")["Bin label"]
        .tolist()
    )
    histogram_counts = (
        histogram_data.groupby(
            ["Bin label", "DiagnosisLabel"],
            observed=True,
            dropna=False,
        )
        .size()
        .reset_index(name="Number of tumors")
    )

    if is_contrast:
        histogram_chart = (
            alt.Chart(histogram_counts)
            .mark_bar(opacity=0.85)
            .encode(
                x=alt.X(
                    "Bin label:N",
                    sort=bin_order,
                    title="Mean tumor radius",
                ),
                xOffset=alt.XOffset("DiagnosisLabel:N"),
                y=alt.Y("Number of tumors:Q", title="Number of tumors"),
                color=alt.Color(
                    "DiagnosisLabel:N",
                    title="Diagnosis",
                    scale=alt.Scale(
                        domain=["Benign", "Malignant"],
                        range=["#59A14F", "#E15759"],
                    ),
                ),
                tooltip=[
                    alt.Tooltip("DiagnosisLabel:N", title="Diagnosis"),
                    alt.Tooltip("Bin label:N", title="Radius range"),
                    alt.Tooltip("Number of tumors:Q", title="Count"),
                ],
            )
            .properties(height=350)
        )
    else:
        histogram_counts = (
            histogram_data.groupby(["Bin label"], observed=True)
            .size()
            .reset_index(name="Number of tumors")
        )
        histogram_chart = (
            alt.Chart(histogram_counts)
            .mark_bar(opacity=0.85)
            .encode(
                x=alt.X(
                    "Bin label:N",
                    sort=bin_order,
                    title="Mean tumor radius",
                ),
                y=alt.Y("Number of tumors:Q", title="Number of tumors"),
                color=alt.value("#4C78A8"),
                tooltip=[
                    alt.Tooltip("Bin label:N", title="Radius range"),
                    alt.Tooltip("Number of tumors:Q", title="Count"),
                ],
            )
            .properties(height=350)
        )
    st.altair_chart(histogram_chart, use_container_width=True)
    if is_contrast:
        st.caption(
            "Look for how far the two groups extend along the radius axis."
        )

with right_chart:
    st.subheader("2. Do larger radii have larger areas?")
    st.write(
        "Each dot represents one tumor. Move from left to right to compare "
        "radius, and from bottom to top to compare area."
    )
    chart_data = filtered.rename(
        columns={
            "radius_mean": "Mean radius",
            "area_mean": "Mean area",
        }
    )[["Mean radius", "Mean area", "DiagnosisLabel"]]

    scatter_chart = (
        alt.Chart(chart_data)
        .mark_circle(size=45, opacity=0.65)
        .encode(
            x=alt.X("Mean radius:Q", title="Mean tumor radius"),
            y=alt.Y("Mean area:Q", title="Mean tumor area"),
            color=alt.Color(
                "DiagnosisLabel:N",
                title="Diagnosis",
                scale=alt.Scale(
                    domain=["Benign", "Malignant"],
                    range=["#59A14F", "#E15759"],
                ),
            )
            if is_contrast
            else alt.value("#4C78A8"),
        )
        .properties(height=350)
    )
    st.altair_chart(scatter_chart, use_container_width=True)
    if is_contrast:
        st.caption(
            "The dots naturally rise from left to right: tumors with larger "
            "radii also tend to have larger areas."
        )

st.divider()
st.subheader("What stands out")
benign_median = data.loc[data["diagnosis"] == "B", "radius_mean"].median()
malignant_median = data.loc[data["diagnosis"] == "M", "radius_mean"].median()
st.write(
    f"Malignant tumors usually have a larger median radius "
    f"(**{malignant_median:.2f}**) than benign tumors "
    f"(**{benign_median:.2f}**). Larger radius and area values often occur "
    "together. This is a useful pattern in the data, not proof that one "
    "measurement causes the diagnosis."
)

with st.expander("What do the column names mean?"):
    st.write(
        "`radius_mean` is the average radius, `radius_se` is its standard "
        "error, and `radius_worst` is the largest observed radius. "
        "The same three forms are used for area, texture, and the other "
        "measurements."
    )
