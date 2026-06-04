import streamlit as st
import fastf1
import fastf1.plotting
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import datetime

# ==========================================
# 1. SYSTEM SETUP & FASTF1 CONFIG
# ==========================================
st.set_page_config(page_title="TRACING INSIGHTS CLONE", page_icon="🏎️", layout="wide")

if not os.path.exists("f1_cache"):
    os.makedirs("f1_cache")
fastf1.Cache.enable_cache("f1_cache")

# Suppress Matplotlib warnings
fastf1.plotting.setup_mpl(mpl_timedelta_support=False, misc_mpl_mods=False)

st.markdown(
    """
    <style>
        .stApp { background-color: #0b0c10; color: #c5c6c7; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;}
        section[data-testid="stSidebar"] { background-color: #1f2833; border-right: 1px solid #45a29e; }
        h1, h2, h3 { color: #ffffff !important; font-family: 'Arial Black', sans-serif; }
        
        /* Beginner Guide Styling */
        .guide-box {
            background-color: rgba(69, 162, 158, 0.1); 
            border-left: 4px solid #66fcf1; 
            padding: 15px; 
            border-radius: 6px; 
            margin-bottom: 20px;
            font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
        }
        .guide-title { color: #66fcf1; font-weight: bold; margin-bottom: 5px; font-size: 16px; }
    </style>
""",
    unsafe_allow_html=True,
)

PLOTLY_DARK = dict(
    paper_bgcolor="#0b0c10",
    plot_bgcolor="#1f2833",
    font=dict(color="#c5c6c7"),
    xaxis=dict(gridcolor="#2d3748", zeroline=False),
    yaxis=dict(gridcolor="#2d3748", zeroline=False),
    legend=dict(bgcolor="rgba(11,12,16,0.8)", bordercolor="#45a29e", borderwidth=1),
)


# ==========================================
# 2. BULLETPROOF DATA ENGINE
# ==========================================
def get_driver_color(driver_abbr):
    """Hardcoded 2026 Grid colors to bypass API failures."""
    driver_team_colors = {
        "VER": "#3671C6",
        "PER": "#3671C6",  # Red Bull
        "RUS": "#27F4D2",
        "ANT": "#27F4D2",  # Mercedes
        "LEC": "#E80020",
        "HAM": "#E80020",  # Ferrari
        "NOR": "#FF8000",
        "PIA": "#FF8000",  # McLaren
        "ALO": "#229971",
        "STR": "#229971",  # Aston Martin
        "GAS": "#0093CC",
        "DOO": "#0093CC",
        "OCO": "#0093CC",  # Alpine
        "ALB": "#37BEDD",
        "SAI": "#37BEDD",
        "COL": "#37BEDD",  # Williams
        "TSU": "#6692FF",
        "LAW": "#6692FF",
        "HAD": "#6692FF",  # VCARB
        "BEA": "#B6BABD",
        "MAG": "#B6BABD",  # Haas
        "HUL": "#52E252",
        "BOR": "#52E252",  # Kick Sauber
    }
    return driver_team_colors.get(driver_abbr, "#ffffff")


@st.cache_data(ttl=86400)
def get_completed_events(year):
    try:
        schedule = fastf1.get_event_schedule(year)
        schedule = schedule[schedule["EventFormat"] != "testing"]
        now = pd.Timestamp.now()
        completed_schedule = schedule[schedule["EventDate"] < now]
        return completed_schedule["EventName"].tolist()
    except:
        return []


@st.cache_data(ttl=86400)
def load_session(year, event, session_type):
    try:
        session = fastf1.get_session(year, event, session_type)
        session.load(telemetry=True, laps=True, weather=False)
        return session
    except Exception as e:
        st.error(f"Failed to load FIA timing data: {e}")
        return None


# ==========================================
# 3. SIDEBAR NAVIGATION
# ==========================================
st.sidebar.title("🏎️ INSIGHTS ENGINE")
st.sidebar.markdown("Powered by `fastf1`")
st.sidebar.markdown("---")

current_year = datetime.datetime.now().year
year = st.sidebar.selectbox("Season", list(range(current_year, 2017, -1)), index=0)

with st.spinner("Fetching FIA Calendar..."):
    events = get_completed_events(year)

if not events:
    st.sidebar.error("No completed events found for this year yet, or API is offline.")
    st.stop()

event = st.sidebar.selectbox("Select Grand Prix", events)
session_type = st.sidebar.selectbox(
    "Session",
    ["R", "Q", "SQ", "FP3", "FP2", "FP1"],
    format_func=lambda x: {
        "R": "Race",
        "Q": "Qualifying",
        "SQ": "Sprint Quali",
        "FP3": "Practice 3",
        "FP2": "Practice 2",
        "FP1": "Practice 1",
    }[x],
)

st.sidebar.markdown("---")

# BEGINNER MODE TOGGLE
show_guides = st.sidebar.checkbox("🧠 Show Beginner Explanations", value=True)

st.sidebar.markdown("---")
module = st.sidebar.radio(
    "ANALYTICS MODULES",
    [
        "Session Results & Classification",
        "Race Pace Analysis",
        "Head-to-Head Telemetry",
        "Track Dominance (Minisectors)",
    ],
)

with st.spinner(f"Mounting FIA Data for {year} {event}..."):
    session = load_session(year, event, session_type)

if not session:
    st.stop()

# ==========================================
# MODULE A: SESSION RESULTS
# ==========================================
if module == "Session Results & Classification":
    st.header(f"🏁 {year} {event} — {session.name} Results")

    if show_guides:
        st.markdown(
            """
        <div class="guide-box">
            <div class="guide-title">🧠 Beginner Guide: Race Classification</div>
            This is the official finishing order retrieved directly from the FIA timing servers. <br>
            • <strong>Started (Grid Position):</strong> Where the driver started the race. Compare this to their finishing position to see who made the most overtakes.<br>
            • <strong>Status:</strong> If they didn't finish, this explains why (e.g., Collision, Engine Failure, Gearbox).
        </div>
        """,
            unsafe_allow_html=True,
        )

    try:
        results_df = session.results
        if results_df is None or results_df.empty:
            st.warning(
                "Official FIA classification is not available for this session yet."
            )
        else:
            cols_to_grab = []
            rename_dict = {}

            if "Position" in results_df.columns:
                cols_to_grab.append("Position")
            if "DriverNumber" in results_df.columns:
                cols_to_grab.append("DriverNumber")
                rename_dict["DriverNumber"] = "Car"
            if "FullName" in results_df.columns:
                cols_to_grab.append("FullName")
                rename_dict["FullName"] = "Driver"
            if "TeamName" in results_df.columns:
                cols_to_grab.append("TeamName")
                rename_dict["TeamName"] = "Constructor"
            if "GridPosition" in results_df.columns:
                cols_to_grab.append("GridPosition")
                rename_dict["GridPosition"] = "Started"
            if "Points" in results_df.columns:
                cols_to_grab.append("Points")
            if "Status" in results_df.columns:
                cols_to_grab.append("Status")

            display_df = results_df[cols_to_grab].copy()
            display_df.rename(columns=rename_dict, inplace=True)

            if "Position" in display_df.columns:
                display_df["Position"] = pd.to_numeric(
                    display_df["Position"], errors="coerce"
                )
                display_df = display_df.sort_values(by="Position").reset_index(
                    drop=True
                )

            st.dataframe(display_df, hide_index=True, width="stretch", height=750)
    except Exception as e:
        st.error(f"Could not load results: {e}")

# ==========================================
# MODULE B: RACE PACE ANALYSIS
# ==========================================
elif module == "Race Pace Analysis":
    st.header(f"📉 {year} {event} - Pace Distribution")

    if show_guides:
        st.markdown(
            """
        <div class="guide-box">
            <div class="guide-title">🧠 Beginner Guide: Reading Pace Box Plots</div>
            In F1, consistency is just as important as raw speed. This chart shows every single lap a driver completed.<br>
            • <strong>The Middle Line:</strong> This is the driver's median (average) lap time. The lower the box, the faster the driver.<br>
            • <strong>The Size of the Box:</strong> A very "short" box means the driver was incredibly consistent, hitting the exact same lap time over and over. A "tall" box means their pace was erratic or they struggled with tire degradation.<br>
            • <strong>Dots (Outliers):</strong> These are usually laps where they made a mistake, encountered traffic, or briefly went off track.
        </div>
        """,
            unsafe_allow_html=True,
        )

    valid_laps = session.laps.pick_quicklaps()
    if valid_laps.empty:
        st.warning("No valid fast lap data found for this session.")
        st.stop()

    pace_laps = valid_laps.dropna(subset=["LapTime"]).copy()
    pace_laps["LapTime_Sec"] = pace_laps["LapTime"].dt.total_seconds()

    q1 = pace_laps["LapTime_Sec"].quantile(0.10)
    q3 = pace_laps["LapTime_Sec"].quantile(0.90)
    iqr = q3 - q1
    upper_bound = q3 + (1.5 * iqr)
    clean_pace = pace_laps[pace_laps["LapTime_Sec"] < upper_bound]

    driver_order = (
        clean_pace.groupby("Driver")["LapTime_Sec"].median().sort_values().index
    )

    fig = go.Figure()
    for driver in driver_order:
        driver_data = clean_pace[clean_pace["Driver"] == driver]
        fig.add_trace(
            go.Box(
                y=driver_data["LapTime_Sec"],
                name=driver,
                marker_color=get_driver_color(driver),
                boxpoints="all",
                jitter=0.3,
                pointpos=-1.8,
            )
        )

    fig.update_layout(
        PLOTLY_DARK, height=600, yaxis_title="Lap Time (Seconds)", showlegend=False
    )
    st.plotly_chart(fig, width="stretch")

# ==========================================
# MODULE C: HEAD-TO-HEAD TELEMETRY
# ==========================================
elif module == "Head-to-Head Telemetry":
    st.header("⚡ Fastest Lap Telemetry Comparison")

    if show_guides:
        st.markdown(
            """
        <div class="guide-box">
            <div class="guide-title">🧠 Beginner Guide: Head-to-Head Telemetry</div>
            This aligns two drivers perfectly by track distance (meters), corner for corner. 
            <ul>
                <li><strong>Time Delta (Top Chart):</strong> Shows the time gap dynamically changing. If the line goes UP, Driver 1 is gaining time. If it goes DOWN, Driver 2 is gaining.</li>
                <li><strong>Speed (km/h):</strong> Every time the line dips, the driver is braking for a corner. If Driver A's line dips <em>later</em> than Driver B's, Driver A braked later and carried speed deeper into the corner.</li>
                <li><strong>Throttle (%):</strong> 100% means foot flat to the floor. Notice who gets back on the gas earlier coming out of a corner.</li>
                <li><strong>Brake (Pressure):</strong> Look for overlaps to see who hits the brakes first approaching a turn.</li>
            </ul>
            <em>Note: If you compare teammates (same car), the second driver will be plotted with a dashed line.</em>
        </div>
        """,
            unsafe_allow_html=True,
        )

    valid_laps = session.laps.pick_quicklaps()
    if valid_laps.empty:
        st.warning("No valid fast lap data found for this session.")
        st.stop()

    available_drivers = valid_laps["Driver"].unique().tolist()
    col1, col2 = st.columns(2)
    driver_1 = col1.selectbox("Driver 1", available_drivers, index=0)
    driver_2 = col2.selectbox(
        "Driver 2", available_drivers, index=1 if len(available_drivers) > 1 else 0
    )

    try:
        l1 = session.laps.pick_driver(driver_1).pick_fastest()
        l2 = session.laps.pick_driver(driver_2).pick_fastest()

        tel_1 = l1.get_car_data().add_distance()
        tel_2 = l2.get_car_data().add_distance()

        c1 = get_driver_color(driver_1)
        c2 = get_driver_color(driver_2)

        dash_1, dash_2 = "solid", "solid"
        if c1 == c2:
            dash_2 = "dash"

        delta_time, ref_tel, compare_tel = fastf1.utils.delta_time(l1, l2)

        fig = make_subplots(
            rows=5,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            subplot_titles=(
                f"Time Delta ({driver_1} vs {driver_2})",
                "Speed (km/h)",
                "Throttle (%)",
                "Brake",
                "Gear",
            ),
        )

        fig.add_trace(
            go.Scatter(
                x=ref_tel["Distance"],
                y=delta_time,
                line=dict(color="white", width=2),
                name="Time Delta",
            ),
            row=1,
            col=1,
        )

        fig.add_trace(
            go.Scatter(
                x=tel_1["Distance"],
                y=tel_1["Speed"],
                line=dict(color=c1, width=2, dash=dash_1),
                name=driver_1,
            ),
            row=2,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=tel_1["Distance"],
                y=tel_1["Throttle"],
                line=dict(color=c1, width=2, dash=dash_1),
                showlegend=False,
            ),
            row=3,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=tel_1["Distance"],
                y=tel_1["Brake"],
                line=dict(color=c1, width=2, dash=dash_1),
                showlegend=False,
            ),
            row=4,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=tel_1["Distance"],
                y=tel_1["nGear"],
                line=dict(color=c1, width=2, dash=dash_1),
                showlegend=False,
            ),
            row=5,
            col=1,
        )

        fig.add_trace(
            go.Scatter(
                x=tel_2["Distance"],
                y=tel_2["Speed"],
                line=dict(color=c2, width=2, dash=dash_2),
                name=driver_2,
            ),
            row=2,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=tel_2["Distance"],
                y=tel_2["Throttle"],
                line=dict(color=c2, width=2, dash=dash_2),
                showlegend=False,
            ),
            row=3,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=tel_2["Distance"],
                y=tel_2["Brake"],
                line=dict(color=c2, width=2, dash=dash_2),
                showlegend=False,
            ),
            row=4,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=tel_2["Distance"],
                y=tel_2["nGear"],
                line=dict(color=c2, width=2, dash=dash_2),
                showlegend=False,
            ),
            row=5,
            col=1,
        )

        fig.update_layout(
            PLOTLY_DARK,
            height=900,
            hovermode="x unified",
            xaxis5_title="Track Distance (meters)",
        )
        fig.add_hline(y=0, line_dash="dash", line_color="gray", row=1, col=1)

        st.plotly_chart(fig, width="stretch")

    except Exception as e:
        st.error(f"Could not compute telemetry for selected drivers. ({e})")

# ==========================================
# MODULE D: TRACK DOMINANCE (MINISECTORS)
# ==========================================
elif module == "Track Dominance (Minisectors)":
    st.header("🗺️ Track Dominance Map")

    if show_guides:
        st.markdown(
            """
        <div class="guide-box">
            <div class="guide-title">🧠 Beginner Guide: Track Dominance (Minisectors)</div>
            To see exactly where a driver was faster, we divide the physical track layout into 25 equal "minisectors".<br>
            The app calculates the average speed of both drivers through each individual minisector. The dot on the track map is then painted the color of whichever driver carried the most speed through that specific segment.<br><br>
            <em>Example: If the straights are painted Red (Ferrari) but the corners are painted Orange (McLaren), it means Ferrari had a better top speed but McLaren had a car with more downforce for the turns.</em>
        </div>
        """,
            unsafe_allow_html=True,
        )

    valid_laps = session.laps.pick_quicklaps()
    if valid_laps.empty:
        st.warning("No valid fast lap data found for this session.")
        st.stop()

    available_drivers = valid_laps["Driver"].unique().tolist()
    d1 = st.selectbox("Driver A", available_drivers, index=0)
    d2 = st.selectbox(
        "Driver B", available_drivers, index=1 if len(available_drivers) > 1 else 0
    )

    if d1 and d2:
        try:
            lap1 = session.laps.pick_driver(d1).pick_fastest()
            lap2 = session.laps.pick_driver(d2).pick_fastest()

            tel1 = lap1.get_telemetry().add_distance()
            tel2 = lap2.get_telemetry().add_distance()

            c1 = get_driver_color(d1)
            c2 = get_driver_color(d2)

            if c1 == c2:
                c2 = "#FFFFFF"

            num_minisectors = 25
            total_distance = max(tel1["Distance"].max(), tel2["Distance"].max())
            minisector_length = total_distance / num_minisectors

            minisectors = []
            for i in range(num_minisectors):
                start = i * minisector_length
                end = start + minisector_length

                s1 = tel1[(tel1["Distance"] >= start) & (tel1["Distance"] < end)][
                    "Speed"
                ].mean()
                s2 = tel2[(tel2["Distance"] >= start) & (tel2["Distance"] < end)][
                    "Speed"
                ].mean()

                fastest_driver = d1 if s1 > s2 else d2
                color = c1 if s1 > s2 else c2

                segment = tel1[(tel1["Distance"] >= start) & (tel1["Distance"] < end)]
                if not segment.empty:
                    minisectors.append(
                        pd.DataFrame({
                            "X": segment["X"],
                            "Y": segment["Y"],
                            "Dominator": fastest_driver,
                            "Color": color,
                        })
                    )

            if minisectors:
                track_map = pd.concat(minisectors)
                fig = go.Figure()

                d1_map = track_map[track_map["Dominator"] == d1]
                fig.add_trace(
                    go.Scatter(
                        x=d1_map["X"],
                        y=d1_map["Y"],
                        mode="markers",
                        name=d1,
                        marker=dict(color=c1, size=8),
                    )
                )

                d2_map = track_map[track_map["Dominator"] == d2]
                fig.add_trace(
                    go.Scatter(
                        x=d2_map["X"],
                        y=d2_map["Y"],
                        mode="markers",
                        name=d2,
                        marker=dict(color=c2, size=8),
                    )
                )

                fig.update_layout(
                    PLOTLY_DARK,
                    height=700,
                    yaxis=dict(scaleanchor="x", scaleratio=1, visible=False),
                    xaxis=dict(visible=False),
                )
                st.plotly_chart(fig, width="stretch")

        except Exception as e:
            st.error(f"Error computing track dominance: {e}")
