import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from analysis import DataError, context_values, run_pipeline
from llm import MODEL, LLMError, answer_followup, generate_brief, suggest_allocation

load_dotenv()
SAMPLE = Path(__file__).parent / "data" / "trips.csv"

st.set_page_config(page_title="Ride-Hailing Trip Analyzer", page_icon="🚖", layout="wide")


def get_api_key():
    try:
        key = st.secrets["GROQ_API_KEY"]
        if key:
            return key
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY")


st.title("🚖 Ride-Hailing Trip Analyzer")
st.caption(f"Statistics are computed with pandas. The AI ({MODEL} on Groq) only writes from those computed tables.")

# ------------------------------------------------------------------ data input
source = st.sidebar.radio("Data source", ["Upload CSV", "Use sample CSV"])
st.sidebar.markdown("**Required columns**\n\n`trip_id, pickup_zone, drop_zone, start_time, distance_km, fare, rating, cancelled`")
st.sidebar.warning("Upload only synthetic or anonymised data. No real personal data.")

if source == "Upload CSV":
    up = st.file_uploader("Upload trips CSV", type=["csv"])
    if up is None:
        st.info("Upload a CSV, or choose 'Use sample CSV' in the sidebar.")
        st.stop()
    sig = ("upload", up.name, up.size)
    try:
        raw = pd.read_csv(up)
    except pd.errors.EmptyDataError:
        st.error("The file is empty. Please upload a CSV that contains trip rows.")
        st.stop()
    except Exception:
        st.error("Could not read this file as a CSV. Please check the format.")
        st.stop()
else:
    sig = ("sample",)
    raw = pd.read_csv(SAMPLE)

if st.session_state.get("sig") != sig:          # new dataset -> reset AI outputs
    st.session_state.update(sig=sig, brief=None, alloc=None, chat=[])

st.subheader("1. Data preview")
st.dataframe(raw.head(100), width="stretch")

try:
    res = run_pipeline(raw)
except DataError as e:
    st.error(str(e))
    st.stop()

o, ctx = res["overall"], context_values(res)

# ------------------------------------------------------------------ outliers + KPIs
st.subheader("2. Outlier exclusion (done before analysis)")
if o["excluded_total"]:
    st.warning(f"**{o['excluded_total']} trip(s) excluded:** {o['excluded_zero_distance']} with distance 0, "
               f"{o['excluded_high_fare_per_km']} with fare per km above 3x the median "
               f"(median {o['median_fare_per_km_before_exclusion']} -> limit {o['outlier_threshold_fare_per_km']} INR/km).")
    with st.expander("Show excluded trips"):
        st.dataframe(res["excluded"][["trip_id", "pickup_zone", "start_time", "distance_km", "fare", "exclusion_reason"]],
                     width="stretch")
else:
    st.success("No outlier trips found.")
if o["unreadable_rows_dropped"]:
    st.info(f"{o['unreadable_rows_dropped']} row(s) dropped because time, distance, fare or cancelled could not be read.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Trips analysed", o["trips_analysed"])
c2.metric("Cancellation rate", f"{o['cancellation_rate_pct']}%")
c3.metric("Fare per km (completed)", f"Rs. {o['overall_fare_per_km']}")
c4.metric("Low-rating share (<=2)", f"{o['low_rating_share_pct']}%")

with st.expander("Verify figures by hand (Responsible AI check)"):
    clean = res["clean"]
    st.write(f"1. Cancelled **{o['cancelled_trips']}** / analysed **{o['trips_analysed']}** = **{o['cancellation_rate_pct']}%**")
    comp = clean[~clean["cancelled"]]
    st.write(f"2. Total fare **{comp['fare'].sum():,.0f}** / total km **{comp['distance_km'].sum():,.1f}** = **{o['overall_fare_per_km']}** INR/km")
    rt = comp.dropna(subset=["rating"])
    st.write(f"3. Ratings <=2: **{int((rt['rating'] <= 2).sum())}** / rated trips **{len(rt)}** = **{o['low_rating_share_pct']}%**")

# ------------------------------------------------------------------ charts
st.subheader("3. Demand and fare charts")
heat = res["heat"]
fig = px.imshow(heat, aspect="auto", color_continuous_scale="YlOrRd",
                labels=dict(x="Hour of day (start)", y="Pickup zone", color="Trips"), title="Demand heatmap: hour x zone")
fig.update_xaxes(dtick=1)
st.plotly_chart(fig, width="stretch")
zone = res["zone"]
fig2 = px.bar(zone.sort_values("fare_per_km", ascending=False), x="pickup_zone", y="fare_per_km",
              labels={"pickup_zone": "Pickup zone", "fare_per_km": "Fare per km (INR)"}, title="Fare per km by zone (completed trips)")
st.plotly_chart(fig2, width="stretch")
t1, t2 = st.columns(2)
t1.markdown("**By zone**"); t1.dataframe(zone, width="stretch", hide_index=True)
t2.markdown("**By hour**"); t2.dataframe(res["hour"].dropna(subset=["cancel_rate_pct"]), width="stretch", hide_index=True)

# ------------------------------------------------------------------ AI
st.subheader("4. AI operations brief")
key = get_api_key()
if not key:
    st.error("GROQ_API_KEY not found. Add it in Streamlit Secrets or a local .env file to use the AI features.")

b1, b2 = st.columns(2)
if b1.button("Generate operations brief", disabled=not key):
    with st.spinner("Writing brief..."):
        try:
            st.session_state.brief = generate_brief(key, ctx)
        except LLMError as e:
            st.error(str(e))
if b2.button("Suggest driver allocation", disabled=not key):
    with st.spinner("Planning allocation..."):
        try:
            st.session_state.alloc = suggest_allocation(key, ctx, list(zone["pickup_zone"]))
        except LLMError as e:
            st.error(str(e))

if st.session_state.get("brief"):
    st.markdown(st.session_state.brief)
alloc = st.session_state.get("alloc")
if alloc:
    st.markdown("### Driver allocation suggestions")
    st.dataframe(pd.DataFrame(alloc), width="stretch", hide_index=True)

if st.session_state.get("brief") or alloc:
    md = "# Operations Brief\n\n"
    md += f"_Data: {o['date_from']} to {o['date_to']}. Trips analysed: {o['trips_analysed']}. Model: {MODEL}._\n\n"
    md += f"**Outlier exclusion:** {ctx['EXCLUSION_SUMMARY']}\n\n"
    md += (st.session_state.get("brief") or "") + "\n\n"
    if alloc:
        md += "## Driver allocation suggestions\n\n| Zone | Hours | Action | Driver change % | Reason | Evidence |\n|---|---|---|---|---|---|\n"
        for r in alloc:
            md += f"| {r['zone']} | {r['hour_window']} | {r['action']} | {r['driver_change_pct']} | {r['reason']} | {r['evidence']} |\n"
    st.download_button("Download brief (Markdown)", md, file_name="operations_brief.md", mime="text/markdown")

st.subheader("5. Ask a follow-up question")
st.caption("Answers use only the computed tables above.")
for m in st.session_state.get("chat", []):
    st.chat_message(m["role"]).write(m["content"])
q = st.chat_input("e.g. Which zone has the highest cancellation rate?", disabled=not key)
if q:
    st.chat_message("user").write(q)
    try:
        with st.spinner("Thinking..."):
            ans = answer_followup(key, ctx, st.session_state.chat, q)
        st.chat_message("assistant").write(ans)
        st.session_state.chat += [{"role": "user", "content": q}, {"role": "assistant", "content": ans}]
    except LLMError as e:
        st.error(str(e))
