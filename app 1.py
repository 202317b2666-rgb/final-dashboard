import json
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import re
import collections
import streamlit.components.v1 as components

# ------------------------------------------------------------
# 1. PAGE CONFIG & SCROLL FIX
# ------------------------------------------------------------
st.set_page_config(
    page_title="Global Health Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Force scroll to top on every run
components.html(
    """
    <script>
        window.parent.document.querySelector('section.main').scrollTo(0, 0);
    </script>
    """,
    height=0
)

# ------------------------------------------------------------
# 2. INDICATOR CONFIGURATION (From Team Code, Mapped to Your Data)
# ------------------------------------------------------------
ALL_INDICATOR_DETAILS = collections.OrderedDict([
    ("HDI", {"display": "HDI (Development)", "unit": "", "precision": 3, "color": "#FF5733"}),
    ("Total_Population", {"display": "Total Population", "unit": "M", "precision": 1, "color": "#8E44AD"}),
    ("Deaths", {"display": "Annual Deaths", "unit": "K", "precision": 1, "color": "#C0392B"}),
    ("Life_Expectancy", {"display": "Life Expectancy", "unit": "Yrs", "precision": 1, "color": "#1ABC9C"}),
    ("Population_Density", {"display": "Pop Density", "unit": "ppl/km²", "precision": 0, "color": "#F39C12"}),
    ("COVID_Deaths", {"display": "COVID Deaths", "unit": "", "precision": 0, "color": "#E74C3C"}),
    ("GDP_per_capita", {"display": "GDP per Capita", "unit": "$", "currency": True, "precision": 0, "color": "#27AE60"}),
    ("PM25", {"display": "PM2.5 (Pollution)", "unit": "µg/m³", "precision": 2, "color": "#7F8C8D"}),
    ("COVID_Cases", {"display": "COVID Cases", "unit": "", "precision": 0, "color": "#D35400"}),
    ("Gini_Index", {"display": "Gini Index", "unit": "%", "precision": 1, "color": "#FF33FB"}),
    ("Health_Insurance", {"display": "Health Insurance", "unit": "%", "precision": 1, "color": "#3498DB"}),
    ("Male_Population", {"display": "Male Population", "unit": "M", "precision": 1, "color": "#2980B9"}),
    ("Median_Age_Est", {"display": "Median Age", "unit": "Yrs", "precision": 1, "color": "#F1C40F"}),
    ("Births", {"display": "Annual Births", "unit": "K", "precision": 1, "color": "#E67E22"}),
    ("Female_Population", {"display": "Female Population", "unit": "M", "precision": 1, "color": "#9B59B6"}),
])

# ------------------------------------------------------------
# 3. CSS STYLING
# ------------------------------------------------------------
st.markdown("""
    <style>
    .block-container {
        padding: 0rem !important;
        margin: 0 !important;
        max-width: 100% !important;
    }
    header, footer, #MainMenu {visibility: hidden;}
    
    /* Floating Button */
    div.stButton {
        position: fixed;
        top: 20px; 
        left: 50%;
        transform: translate(-50%, 0);
        z-index: 9999;
        width: auto;
    }

    div.stButton > button {
        background-color: #f0f2f6 !important;
        color: black !important;
        border-radius: 20px !important;
        border: 1px solid #ccc !important;
        padding: 6px 15px !important; 
        font-size: 14px !important;   
        font-weight: bold !important;
        box-shadow: 0px 4px 6px rgba(0,0,0,0.1) !important;
    }
    div.stButton > button:hover {
        background-color: #e0e2e6 !important;
        transform: translateY(-2px) !important;
    }
    
    .stApp { background-color: #b9e6ff; }
    
    /* Card Styles */
    div[data-testid="stMetricValue"] {
        font-size: 18px !important;
    }
    </style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------
# 4. DATA LOADING
# ------------------------------------------------------------
@st.cache_data
def load_data():
    try:
        with open("countries.geo.json", "r", encoding="utf-8") as f:
            world_geojson = json.load(f)
        df_hex = pd.read_csv("Hex.csv", dtype=str, keep_default_na=False)
    except Exception:
        return None, None, None

    def looks_like_hex(s):
        return isinstance(s, str) and bool(re.fullmatch(r"#?[0-9A-Fa-f]{6}", s.strip()))

    iso_col, hex_col = df_hex.columns[1], df_hex.columns[3]
    df_hex["iso3"] = df_hex[iso_col].str.extract(r"([A-Za-z]{3})")[0].str.upper()
    df_hex["hex"] = df_hex[hex_col].apply(lambda h: ("#" + h.strip()) if looks_like_hex(h) and not h.startswith("#") else h)

    rows = []
    for feature in world_geojson["features"]:
        iso3 = feature.get("id")
        name = feature.get("properties", {}).get("name")
        if iso3: rows.append({"iso3": iso3.upper(), "country": name})

    df = pd.DataFrame(rows).drop_duplicates(subset="iso3").reset_index(drop=True)
    df = df.merge(df_hex[["iso3", "hex"]], on="iso3", how="left")
    df["hex"] = df["hex"].fillna("#cccccc")

    return df, world_geojson, df_hex

@st.cache_data
def load_dashboard_data(_df_hex):
    csv_file_name = "master.csv"
    try:
        df = pd.read_csv(csv_file_name)
        if "ISO3" in df.columns and _df_hex is not None:
             df = df.merge(_df_hex[["iso3", "hex"]], left_on="ISO3", right_on="iso3", how="left")
             df["hex"] = df["hex"].fillna("#555555") 
        else:
             df["hex"] = "#00d4ff" 
        return df.sort_values(["Country", "Year"])
    except FileNotFoundError:
        return pd.DataFrame() 

df_map, geojson_map, df_hex_clean = load_data()
df_graphs = load_dashboard_data(df_hex_clean)

# ------------------------------------------------------------
# 5. CHART HELPERS
# ------------------------------------------------------------
def create_single_country_chart(df, x_col, y_col, title, y_axis_title, color_hex):
    """Simple chart for the Single Country View"""
    fig = px.line(df, x=x_col, y=y_col, title=title)
    fig.update_traces(line_color=color_hex, line_width=3)
    fig.update_layout(
        template="plotly_dark", 
        paper_bgcolor="#2b2b35", 
        plot_bgcolor="#2b2b35", 
        height=300, 
        margin=dict(l=20,r=20,t=40,b=20),
        xaxis_title="Year",
        yaxis_title=y_axis_title,
        font=dict(size=12, color="white")
    )
    return fig

def create_multi_line_chart(df, x_col, y_col, title, y_axis_title="Value", chart_type="line"):
    """Complex chart for the Global Dashboard View"""
    color_lookup = df.drop_duplicates("Country").set_index("Country")["hex"].to_dict()
    fig = go.Figure()

    if chart_type == "line":
        fig = px.line(df, x=x_col, y=y_col, color="Country", color_discrete_map=color_lookup, title=title)
        fig.update_traces(line=dict(width=2))
    elif chart_type == "area":
        fig = px.area(df, x=x_col, y=y_col, color="Country", color_discrete_map=color_lookup, title=title)
    elif chart_type == "bar":
        fig = px.bar(df, x=x_col, y=y_col, color="Country", color_discrete_map=color_lookup, title=title)

    fig.update_layout(
        template="plotly_dark", 
        paper_bgcolor="#2b2b35", 
        plot_bgcolor="#2b2b35", 
        height=350, 
        margin=dict(l=20,r=20,t=40,b=20),
        xaxis_title="Year",
        yaxis_title=y_axis_title,
        font=dict(size=12, color="white"),
        legend=dict(orientation="h", y=1.1) 
    )
    return fig

# ------------------------------------------------------------
# 6. VIEW MANAGEMENT
# ------------------------------------------------------------
if 'current_view' not in st.session_state:
    st.session_state.current_view = 'map'
if 'selected_country_iso' not in st.session_state:
    st.session_state.selected_country_iso = None

def go_to_global_dashboard():
    st.session_state.current_view = 'dashboard'

def go_to_map():
    st.session_state.current_view = 'map'
    st.session_state.selected_country_iso = None

def go_to_country_detail(iso):
    st.session_state.selected_country_iso = iso
    st.session_state.current_view = 'country_detail'

# ------------------------------------------------------------
# 7. VIEW 1: INTERACTIVE MAP
# ------------------------------------------------------------
def show_map_view():
    # Floating button goes to Global Dashboard
    st.button("Global Dashboard 📊", on_click=go_to_global_dashboard)
    
    if df_map is not None:
        color_map = {row.iso3: row.hex for row in df_map.itertuples(index=False)}
        
        # We use custom_data to pass the ISO code to the click event
        fig = px.choropleth(
            df_map, geojson=geojson_map, locations="iso3", featureidkey="id",
            color="iso3", hover_name="country", projection="natural earth",
            color_discrete_map=color_map,
            custom_data=["iso3"] # Crucial for selection
        )
        
        fig.update_traces(marker_line_width=0.8, marker_line_color="white")
        fig.update_layout(
            margin=dict(l=0, r=0, t=0, b=0),
            paper_bgcolor="#b9e6ff",
            geo=dict(bgcolor="#b9e6ff", showframe=False, showcoastlines=False, projection_scale=1.1, center=dict(lat=10, lon=0), lataxis=dict(range=[-90, 90])),
            height=950, dragmode=False, showlegend=False,
            clickmode='event+select' # Enable clicking
        )
        
        # *** THE KEY CHANGE: Handling Selections ***
        # This renders the map and listens for click events
        event = st.plotly_chart(fig, use_container_width=True, on_select="rerun", selection_mode="points")
        
        # Check if user clicked a country
        if event and event.selection["points"]:
            # Extract the ISO code from the clicked point
            clicked_point = event.selection["points"][0]
            if "customdata" in clicked_point:
                iso_code = clicked_point["customdata"][0]
                go_to_country_detail(iso_code)
                st.rerun()

# ------------------------------------------------------------
# 8. VIEW 2: COUNTRY DETAIL (Single Country Deep Dive)
# ------------------------------------------------------------
def show_country_detail_view():
    st.markdown("<style>.stApp { background-color: #3e3e4e; }</style>", unsafe_allow_html=True)
    st.button("Back to World Map", on_click=go_to_map)
    st.markdown("<div style='height: 60px;'></div>", unsafe_allow_html=True)

    iso = st.session_state.selected_country_iso
    
    # Filter data for this country
    c_df = df_graphs[df_graphs["ISO3"] == iso].sort_values("Year")
    
    if c_df.empty:
        st.error(f"No data available for country code: {iso}")
        return

    country_name = c_df.iloc[0]["Country"]
    latest_year = int(c_df["Year"].max())
    latest_row = c_df.iloc[-1]
    country_color = latest_row["hex"]

    # -- Header --
    st.markdown(f"## 📍 {country_name} <span style='font-size: 20px; color: #ccc'>(Deep Dive Analysis)</span>", unsafe_allow_html=True)
    
    # -- Snapshot Cards (Team Logic) --
    st.markdown(f"### 📊 Snapshot ({latest_year})")
    kpi_cols = st.columns(4)
    for idx, (key, info) in enumerate(ALL_INDICATOR_DETAILS.items()):
        if key in latest_row:
            val = latest_row[key]
            with kpi_cols[idx % 4]:
                prefix = "$" if info.get('currency') else ""
                try:
                    st.metric(info['display'], f"{prefix}{val:,.{info['precision']}f} {info['unit']}")
                except:
                    st.metric(info['display'], str(val))
    
    st.markdown("---")
    
    # -- Trend Charts --
    st.markdown("### 📈 Historical Trends")
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(create_single_country_chart(c_df, "Year", "GDP_per_capita", "GDP Per Capita Trend", "$", country_color), use_container_width=True)
        st.plotly_chart(create_single_country_chart(c_df, "Year", "Population_Density", "Population Density Trend", "ppl/km²", country_color), use_container_width=True)
    with c2:
        st.plotly_chart(create_single_country_chart(c_df, "Year", "Life_Expectancy", "Life Expectancy Trend", "Years", country_color), use_container_width=True)
        st.plotly_chart(create_single_country_chart(c_df, "Year", "Deaths", "Annual Deaths Trend", "Deaths", country_color), use_container_width=True)

# ------------------------------------------------------------
# 9. VIEW 3: GLOBAL DASHBOARD (The Comparison Tool)
# ------------------------------------------------------------
def show_global_dashboard_view():
    st.markdown("<style>.stApp { background-color: #3e3e4e; }</style>", unsafe_allow_html=True)
    st.button("Back to World Map", on_click=go_to_map)
    st.markdown("<div style='height: 60px;'></div>", unsafe_allow_html=True)

    if df_graphs.empty:
        st.warning("No data found.")
        return

    # Country Selector
    all_countries = sorted(df_graphs["Country"].unique().tolist())
    defaults = ["United States", "China", "India"]
    valid_defaults = [c for c in defaults if c in all_countries]
    selected_countries = st.multiselect("🏳️ Select Countries to Compare:", options=all_countries, default=valid_defaults)
    
    graphs_container = st.container()

    # Slider
    st.markdown("### 📅 Year Range")
    min_y, max_y = int(df_graphs["Year"].min()), int(df_graphs["Year"].max())
    year_range = st.slider("", min_value=min_y, max_value=max_y, value=(min_y, max_y))

    # Filter
    df_filtered = df_graphs[(df_graphs["Year"] >= year_range[0]) & (df_graphs["Year"] <= year_range[1])]
    if selected_countries:
        df_filtered = df_filtered[df_filtered["Country"].isin(selected_countries)]
    else:
        st.warning("Select a country.")
        return

    # Render Comparison Graphs
    with graphs_container:
        c1, c2 = st.columns(2)
        with c1: st.plotly_chart(create_multi_line_chart(df_filtered, "Year", "GDP_per_capita", "GDP Comparison", "GDP"), use_container_width=True)
        with c2: st.plotly_chart(create_multi_line_chart(df_filtered, "Year", "Life_Expectancy", "Life Expectancy Comparison", "Age"), use_container_width=True)
        
        c3, c4 = st.columns(2)
        with c3: st.plotly_chart(create_multi_line_chart(df_filtered, "Year", "Population_Density", "Pop Density Comparison", "ppl/km²"), use_container_width=True)
        with c4: st.plotly_chart(create_multi_line_chart(df_filtered, "Year", "Deaths", "Deaths Comparison", "Total", "area"), use_container_width=True)

        st.markdown("### Environmental & Covid")
        st.plotly_chart(create_multi_line_chart(df_filtered, "Year", "PM25", "PM2.5 Air Pollution", "µg/m³"), use_container_width=True)
        
        df_covid = df_filtered[df_filtered["COVID_Cases"] > 0] 
        if not df_covid.empty:
            st.plotly_chart(create_multi_line_chart(df_covid, "Year", "COVID_Cases", "Covid Cases", "Cases", "bar"), use_container_width=True)

# ------------------------------------------------------------
# 10. MAIN APP CONTROLLER
# ------------------------------------------------------------
if st.session_state.current_view == 'map':
    show_map_view()
elif st.session_state.current_view == 'country_detail':
    show_country_detail_view()
else:
    show_global_dashboard_view()