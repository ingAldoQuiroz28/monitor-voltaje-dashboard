import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="Monitor de Voltaje", page_icon="⚡", layout="wide")

if "PASSWORD" in st.secrets and st.secrets["PASSWORD"]:
    pwd = st.text_input("🔒 Contraseña", type="password")
    if pwd != st.secrets["PASSWORD"]:
        st.stop()

SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}

st.title("⚡ Monitor de Voltaje")
st_autorefresh(interval=15000, key="auto")

col1, col2 = st.columns([1, 2])
with col1:
    dias = st.slider("Mostrar últimos días", 1, 30, 7)

fecha_inicio = (datetime.utcnow() - timedelta(days=dias)).isoformat() + "Z"
url = f"{SUPABASE_URL}/rest/v1/lecturas?select=*&timestamp=gte.{fecha_inicio}&order=timestamp.asc"
r = requests.get(url, headers=headers)

if r.status_code != 200:
    st.error(f"Error consultando datos: {r.status_code} - {r.text}")
    st.stop()

df = pd.DataFrame(r.json())
if df.empty:
    st.warning("No hay datos todavía en el rango seleccionado.")
    st.stop()

df["timestamp"] = pd.to_datetime(df["timestamp"])

sitios = sorted(df["sitio"].unique().tolist())
with col2:
    sitios_sel = st.multiselect("Sitios", sitios, default=sitios)

df = df[df["sitio"].isin(sitios_sel)]
if df.empty:
    st.warning("Selecciona al menos un sitio.")
    st.stop()

st.subheader("📊 Resumen")
ultima = df.sort_values("timestamp").iloc[-1]
m1, m2, m3, m4 = st.columns(4)
m1.metric("Voltaje actual", f"{ultima['voltaje']:.1f} V")
m2.metric("Mínimo histórico", f"{df['voltaje'].min():.1f} V")
m3.metric("Máximo histórico", f"{df['voltaje'].max():.1f} V")
m4.metric("Apagones detectados", int((df["voltaje"] < 50).sum()))

st.subheader("📈 Historial de voltaje")
fig = px.line(df, x="timestamp", y="voltaje", color="sitio", title="Voltaje por sitio")
fig.add_hline(y=50, line_dash="dash", line_color="red", annotation_text="Umbral 50V")
st.plotly_chart(fig, use_container_width=True)

apagones = df[df["voltaje"] < 50].copy()
if not apagones.empty:
    st.subheader(f"⚠️ Apagones detectados ({len(apagones)})")
    st.dataframe(
        apagones[["sitio", "timestamp", "voltaje"]].sort_values("timestamp", ascending=False).head(200),
        use_container_width=True,
    )

st.caption(f"Última actualización: {datetime.utcnow().strftime('%H:%M:%S')} UTC · {len(df)} lecturas")