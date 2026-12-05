import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from funbeat_engine import (
    SECTOR_FUNDAMENTALS,
    DISCLAIMER_TEXT,
    resolve_stock_metadata,
    fetch_yfinance_3yr,
    evaluate_3yr_fundamental_health,
    analyze_deep_forensics,
    analyze_quarterly_and_sensitivity,
    build_single_stock_html,
)

st.set_page_config(
    page_title="Stock FunBeat — Fundamental Forensics Calculator",
    page_icon="📊",
    layout="wide",
)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_fetch(ticker: str):
    return fetch_yfinance_3yr(ticker)


st.title("📊 Stock FunBeat — Financial Forensics & Ratio Calculator")
st.markdown("**Created by Amit Vats** • Educational Quantitative Screener")
st.caption(DISCLAIMER_TEXT)

mode = st.sidebar.radio(
    "Select Analysis Mode",
    ["Single Stock Deep Forensics", "Watchlist Batch Comparison", "13 Sector Benchmark Guide"],
)

if mode == "Single Stock Deep Forensics":
    col1, col2 = st.columns([2, 2])
    with col1:
        ticker_input = st.text_input(
            "Enter Stock Symbol or Name (NSE/BSE/Global)",
            value="DIXON",
            placeholder="e.g., DIXON, KPITTECH, TRENT, HDFCBANK, AAPL",
        )
    with col2:
        clean_t, resolved_name, auto_sector = resolve_stock_metadata(ticker_input)
        sectors_list = list(SECTOR_FUNDAMENTALS.keys())
        default_idx = sectors_list.index(auto_sector) if auto_sector in sectors_list else 0
        selected_sector = st.selectbox("Sector Benchmark Framework", sectors_list, index=default_idx)

    with st.expander("Optional: Custom Sensitivity Calculator Assumptions (User-Defined Inputs)"):
        s_col1, s_col2, s_col3 = st.columns(3)
        use_custom = s_col1.checkbox("Override Historical Growth / P/E", value=False)
        user_growth = s_col2.slider("Annualized EPS Growth Rate (%)", -15.0, 40.0, 15.0, 1.0, disabled=not use_custom)
        user_pe = s_col3.number_input("Normalized P/E Multiple (x)", min_value=5.0, max_value=120.0, value=25.0, step=1.0, disabled=not use_custom)

    if ticker_input.strip():
        with st.spinner(f"Fetching public financial statements for {clean_t}..."):
            live_data = cached_fetch(clean_t)

        if live_data:
            display_name = live_data.get("longName") or resolved_name
            if not auto_sector and live_data.get("mapped_sector") in sectors_list:
                selected_sector = live_data["mapped_sector"]

            eval_res = evaluate_3yr_fundamental_health(selected_sector, live_data)
            forensics_res = analyze_deep_forensics(selected_sector, live_data)
            qtr_res = analyze_quarterly_and_sensitivity(
                selected_sector,
                live_data,
                custom_growth_pct=user_growth if use_custom else None,
                custom_pe=user_pe if use_custom else None,
            )

            report_html = build_single_stock_html(
                display_name, selected_sector, live_data, eval_res, forensics_res, qtr_res
            )

            st.download_button(
                label="⬇️ Download Standalone HTML Report",
                data=report_html,
                file_name=f"stock_funbeat_{clean_t.lower()}.html",
                mime="text/html",
            )
            components.html(report_html, height=2300, scrolling=True)
        else:
            st.warning(f"Could not retrieve live statements for '{ticker_input}'. Showing sector benchmark guide below.")
            report_html = build_single_stock_html(resolved_name, selected_sector)
            components.html(report_html, height=1100, scrolling=True)

elif mode == "Watchlist Batch Comparison":
    st.subheader("Side-by-Side Quantitative Watchlist Screener")
    raw_watchlist = st.text_input(
        "Enter comma-separated tickers",
        value="DIXON, KPITTECH, ASTRAL, TRENT, HDFCBANK",
    )
    if st.button("Run Batch Comparison", type="primary"):
        tickers = [t.strip() for t in raw_watchlist.replace(";", ",").split(",") if t.strip()]
        rows = []
        progress = st.progress(0)
        for idx, raw_t in enumerate(tickers):
            clean_t, resolved_name, auto_sec = resolve_stock_metadata(raw_t)
            data = cached_fetch(clean_t)
            if data:
                sec = auto_sec or data.get("mapped_sector") or "Capital Goods, Engineering & Infrastructure"
                ev = evaluate_3yr_fundamental_health(sec, data)
                fr = analyze_deep_forensics(sec, data)
                qr = analyze_quarterly_and_sensitivity(sec, data)
                curr = data.get("currency", "INR")
                cmp = data.get("price")
                pe = data.get("pe")
                rows.append({
                    "Ticker": clean_t,
                    "Company": data.get("longName") or resolved_name,
                    "Sector": sec,
                    "Price": f"{curr} {cmp:,.2f}" if isinstance(cmp, (int, float)) else "N/A",
                    "Trailing P/E": round(pe, 1) if isinstance(pe, (int, float)) else None,
                    "Benchmark Score": ev["score"] if ev else 0,
                    "Alignment": ev["profile_code"] if ev else "N/A",
                    "Latest ROCE %": round(fr["latest_roce"], 1) if (fr and fr.get("latest_roce") is not None) else None,
                    "3Y FCF/PAT %": round(fr["cum_fcf_pat_pct"], 0) if (fr and fr.get("cum_fcf_pat_pct") is not None) else None,
                    "Qtr PAT YoY %": round(qr["yoy_pat_q"], 1) if (qr and qr.get("yoy_pat_q") is not None) else None,
                })
            progress.progress((idx + 1) / max(1, len(tickers)))

        if rows:
            df = pd.DataFrame(rows).sort_values(by="Benchmark Score", ascending=False)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.error("No valid stock data retrieved for the provided tickers.")

else:
    st.subheader("Sector-Specific Fundamental Benchmark Reference (13 Sectors)")
    sec_choice = st.selectbox("Choose Sector", list(SECTOR_FUNDAMENTALS.keys()))
    info = SECTOR_FUNDAMENTALS[sec_choice]
    st.info(f"**Overview:** {info['description']}")
    st.success(f"**Primary Valuation Anchor:** {info['valuation_anchor']}")
    for idx, (m_title, m_desc) in enumerate(info["metrics"], 1):
        st.markdown(f"**{idx}. {m_title}** — {m_desc}")
