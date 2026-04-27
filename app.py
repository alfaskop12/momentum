import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="Momentum Scanner", layout="wide")

st.title("📈 Momentum Scanner (SMA200 + 12M-1M)")

# --- Sidebar ---
st.sidebar.header("Inställningar")

tickers_input = st.sidebar.text_area(
    "Aktielista (kommaseparerad)",
    "ERIC-B.ST, VOLV-B.ST, ATCO-A.ST, SAND.ST, NVO, ASML"
)

period = st.sidebar.selectbox("Dataperiod", ["1y", "2y", "3y"], index=1)
top_n = st.sidebar.slider("Antal toppaktier", 5, 20, 10)

run_button = st.sidebar.button("Kör screening")

# --- Funktioner ---
def calculate_momentum(df):
    # 12 månader minus senaste månaden
    return df['Adj Close'].pct_change(252) - df['Adj Close'].pct_change(21)

def calculate_sma(df, window):
    return df['Adj Close'].rolling(window).mean()

def fetch_data(ticker):
    try:
        df = yf.download(ticker, period=period, interval="1d", progress=False)
        if len(df) < 200:
            return None
        return df
    except:
        return None

# --- Kör screening ---
if run_button:
    tickers = [t.strip() for t in tickers_input.split(",")]
    results = []

    with st.spinner("Hämtar data och analyserar..."):
        for ticker in tickers:
            df = fetch_data(ticker)
            if df is None:
                continue

            df['momentum'] = calculate_momentum(df)
            df['SMA200'] = calculate_sma(df, 200)

            latest = df.iloc[-1]

            if np.isnan(latest['momentum']) or np.isnan(latest['SMA200']):
                continue

            # Trendfilter
            if latest['Adj Close'] > latest['SMA200']:
                results.append({
                    "Ticker": ticker,
                    "Momentum": latest['momentum'],
                    "Pris": latest['Adj Close']
                })

    if len(results) == 0:
        st.warning("Inga aktier matchade kriterierna.")
    else:
        df_results = pd.DataFrame(results)
        df_results = df_results.sort_values(by="Momentum", ascending=False)

        st.subheader("🏆 Topp Momentum-aktier")
        st.dataframe(df_results.head(top_n), use_container_width=True)

        # --- Välj aktie för graf ---
        selected_ticker = st.selectbox(
            "Visa graf för aktie",
            df_results["Ticker"].head(top_n)
        )

        df_chart = fetch_data(selected_ticker)
        df_chart['SMA200'] = calculate_sma(df_chart, 200)

        # --- Plot ---
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df_chart.index,
            y=df_chart['Adj Close'],
            name="Pris"
        ))

        fig.add_trace(go.Scatter(
            x=df_chart.index,
            y=df_chart['SMA200'],
            name="SMA200"
        ))

        fig.update_layout(
            title=f"{selected_ticker} - Pris & SMA200",
            xaxis_title="Datum",
            yaxis_title="Pris",
            template="plotly_white"
        )

        st.plotly_chart(fig, use_container_width=True)

        # --- Export ---
        csv = df_results.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Ladda ner resultat (CSV)",
            data=csv,
            file_name="momentum_screening.csv",
            mime="text/csv"
        )
