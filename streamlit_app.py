"""Interactive explorer for the Superstore forecasting and SAW pipeline."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import spearmanr

from src.config import CRITERIA_CONFIG, ENTITY_COL, LOSS_SUBCATEGORIES, RAW_DATA_PATH
from src.correlation_weighting import compute_correlation_weights, compute_inter_criteria_correlation
from src.forecasting import fit_best_exponential_smoothing, run_forecasting
from src.preprocessing import build_entity_summary, build_monthly_sales_matrix, load_and_clean_data
from src.saw_ranking import compute_saw_ranking, run_saw

st.set_page_config(page_title="Retail Lab · Simulasi SAW", page_icon="📊", layout="wide")
COLORS = ["#0d9488", "#6366f1", "#f59e0b", "#e879a0"]
px.defaults.color_discrete_sequence = COLORS


@st.cache_data(show_spinner=False)
def load_analysis(dataset_version: int) -> tuple:
    """Cache reproducible baseline calculations until the source file changes."""
    raw = load_and_clean_data()
    monthly = build_monthly_sales_matrix(raw)
    summary = build_entity_summary(raw, monthly)
    forecast = run_forecasting(monthly, save_outputs=False)
    decision = summary.merge(forecast[[ENTITY_COL, "Forecast_Sales"]], on=ENTITY_COL)
    weights = compute_correlation_weights(decision, save_outputs=False)
    ranking = compute_saw_ranking(decision, weights, save_outputs=False)
    return raw, monthly, forecast, decision, weights, ranking


@st.cache_data(show_spinner=False)
def forecast_detail(series: pd.Series, alpha: float | None) -> dict:
    """Cache selected series forecasts and held-out predictions."""
    return fit_best_exponential_smoothing(series, fixed_alpha=alpha, return_test_preds=True)


@st.cache_data(show_spinner=False)
def ses_scenario(monthly: pd.DataFrame, alpha: float) -> pd.DataFrame:
    """Forecast each category using the scenario's fixed SES alpha."""
    return run_forecasting(monthly, fixed_alpha=alpha, save_outputs=False)


def chart(fig: go.Figure) -> None:
    """Apply shared chart styling while preserving hover and zoom controls."""
    fig.update_layout(
        font=dict(family="Arial", color="#334155"),
        margin=dict(l=12, r=12, t=35, b=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend_title_text="", hovermode="closest",
    )
    st.plotly_chart(fig, use_container_width=True)


def download(frame: pd.DataFrame, name: str, key: str) -> None:
    """Download the displayed analysis as an Excel-compatible UTF-8 CSV."""
    st.download_button("Unduh CSV", frame.to_csv(index=False).encode("utf-8-sig"),
                       file_name=name, mime="text/csv", key=key)


st.markdown("""<style>
.block-container {padding-top:2rem; padding-bottom:3rem; max-width:1500px;}
[data-testid="stMetric"] {background:#f0fdfa; border:1px solid #ccfbf1;
 border-radius:14px; padding:18px;}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {color:#134e4a;}
h1 {letter-spacing:-1.5px;} .eyebrow {color:#0d9488; font-size:12px;
font-weight:700; letter-spacing:2px; margin-bottom:4px;}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    st.title("Retail Lab")
    st.caption("PEMODELAN & SIMULASI · UAS")
    page = st.radio("Ruang analisis", ["Ringkasan", "Peramalan", "Korelasi & SAW", "Simulasi what-if"], key="page")
    st.divider()
    st.markdown("**Dataset Superstore**")
    st.caption("Januari 2014 – Desember 2017\n\n17 sub-kategori · 48 bulan")
    st.caption("Proyeksi historis: Januari 2018. Semua nilai penjualan dalam USD.")
    if st.button("Hitung ulang analisis", use_container_width=True):
        st.cache_data.clear()
    st.divider()
    st.caption("Exponential Smoothing → Korelasi Pearson → Simple Additive Weighting")

try:
    with st.spinner("Menyiapkan model dan peringkat baseline…"):
        raw, monthly, forecast, decision, weights, baseline = load_analysis(RAW_DATA_PATH.stat().st_mtime_ns)
except (OSError, ValueError, RuntimeError) as exc:
    st.error(f"Analisis tidak dapat dimuat: {exc}")
    st.stop()

st.markdown('<p class="eyebrow">RETAIL DECISION LAB</p>', unsafe_allow_html=True)
st.title(page)

if page == "Ringkasan":
    st.write("Dari riwayat penjualan ke prioritas produk. Jelajahi hasil model, lalu uji keputusan bisnis Anda.")
    cols = st.columns(4)
    cols[0].metric("Total penjualan", f"${raw['Sales'].sum():,.0f}")
    cols[1].metric("Total profit", f"${raw['Profit'].sum():,.0f}")
    cols[2].metric("Transaksi", f"{len(raw):,}")
    cols[3].metric("Prioritas utama", baseline.iloc[0][ENTITY_COL])
    left, right = st.columns([1.5, 1])
    with left:
        st.subheader("Perjalanan penjualan")
        selected = st.multiselect("Sub-kategori", list(monthly.index),
                                 default=baseline.head(3)[ENTITY_COL].tolist(), key="trend_categories")
        if selected:
            trend = monthly.loc[selected].T.rename_axis("Bulan").reset_index().melt(
                id_vars="Bulan", var_name="Sub-kategori", value_name="Penjualan (USD)")
            chart(px.line(trend, x="Bulan", y="Penjualan (USD)", color="Sub-kategori"))
        else:
            st.info("Pilih setidaknya satu sub-kategori untuk melihat tren.")
    with right:
        st.subheader("Lima prioritas teratas")
        chart(px.bar(baseline.head(5), x="SAW_Score", y=ENTITY_COL, orientation="h",
                     labels={"SAW_Score": "Skor SAW", ENTITY_COL: "Sub-kategori"})
              .update_yaxes(autorange="reversed"))
    st.subheader("Peringkat baseline")
    st.dataframe(baseline[["Rank", ENTITY_COL, "SAW_Score", "Forecast_Sales", "Profit_Margin"]],
                 hide_index=True, use_container_width=True)
    download(baseline, "peringkat_baseline.csv", "baseline_csv")

elif page == "Peramalan":
    st.write("Bandingkan penjualan aktual dengan prediksi pada 12 bulan uji, lalu lihat proyeksi Januari 2018.")
    c1, c2, c3 = st.columns([1, 1.4, 1])
    category = c1.selectbox("Sub-kategori", list(monthly.index), key="forecast_category")
    mode = c2.selectbox("Metode", ["Model terbaik otomatis", "SES dengan alpha manual"], key="forecast_mode")
    alpha = c3.slider("Alpha SES", 0.1, 0.9, 0.5, 0.1, disabled=mode == "Model terbaik otomatis", key="forecast_alpha")
    result = forecast_detail(monthly.loc[category], None if mode == "Model terbaik otomatis" else alpha)
    st.caption(f"Model: {result['Best_Model']} · Latih: 2014–2016 · Uji: 2017")
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Proyeksi Jan 2018", "RMSE uji", "MAE uji", "sMAPE uji"],
                                 [f"${result['Forecast_Sales']:,.2f}", f"${result['RMSE']:,.2f}",
                                  f"${result['MAE']:,.2f}", f"{result['sMAPE']:.2f}%"]):
        col.metric(label, value)
    dates = pd.to_datetime(monthly.columns)
    fig = go.Figure()
    fig.add_scatter(x=dates, y=monthly.loc[category], name="Aktual", line=dict(color=COLORS[0]))
    fig.add_scatter(x=dates[-12:], y=result["_test_preds"], name="Prediksi uji", line=dict(color=COLORS[1], dash="dash"))
    fig.add_scatter(x=[pd.Timestamp("2018-01-01")], y=[result["Forecast_Sales"]], name="Proyeksi Jan 2018",
                    mode="markers", marker=dict(size=14, color=COLORS[2], symbol="diamond"))
    fig.update_layout(xaxis_title="Bulan", yaxis_title="Penjualan (USD)")
    chart(fig)
    st.caption("Pemilihan model otomatis menggunakan RMSE terendah pada data uji. Metrik ini juga dipakai untuk memilih model, sehingga bukan evaluasi pada holdout independen.")
    st.subheader("Evaluasi model otomatis · seluruh sub-kategori")
    st.dataframe(forecast, hide_index=True, use_container_width=True)
    download(forecast, "evaluasi_peramalan_otomatis.csv", "forecast_csv")

elif page == "Korelasi & SAW":
    st.write("Telusuri bagaimana hubungan antar-variabel membentuk bobot dan skor akhir.")
    left, right = st.columns(2)
    with left:
        st.subheader("Bobot objektif")
        chart(px.bar(weights, x="Weight", y="Label", orientation="h", text_auto=".1%",
                     labels={"Weight": "Bobot", "Label": "Kriteria"}))
    with right:
        st.subheader("Korelasi antar-kriteria")
        chart(px.imshow(compute_inter_criteria_correlation(decision), text_auto=".2f",
                        zmin=-1, zmax=1, color_continuous_scale="RdBu_r", aspect="auto"))
    st.dataframe(weights, hide_index=True, use_container_width=True)
    category = st.selectbox("Telusuri perhitungan produk", baseline[ENTITY_COL].tolist(), key="saw_category")
    row = baseline.set_index(ENTITY_COL).loc[category]
    details = weights[["Criterion", "Label", "Type", "Weight"]].copy()
    details["Nilai asli"] = details["Criterion"].map(row)
    details["Normalisasi"] = details["Criterion"].map(lambda c: row[f"R_{c}"])
    details["Kontribusi skor"] = details["Weight"] * details["Normalisasi"]
    st.dataframe(details, hide_index=True, use_container_width=True)
    st.success(f"{category} · skor {row['SAW_Score']:.4f} · peringkat #{int(row['Rank'])}")
    with st.expander("Rumus dan penanganan nilai khusus"):
        st.latex(r"w_j = \frac{|r_j|}{\sum_k |r_k|}, \qquad V_i = \sum_j w_j R_{ij}")
        st.write("Benefit dibagi nilai maksimum; nilai negatif digeser sebesar −minimum + ε. Cost memakai minimum/nilai; jika ada nol, digunakan min-max terbalik. Skor lebih besar berarti prioritas lebih tinggi.")
        st.caption("Korelasi mengukur hubungan, bukan sebab-akibat. Target pembobotan adalah total penjualan historis.")
    download(baseline, "matriks_saw.csv", "saw_csv")

else:
    st.write("Ubah asumsi dan bandingkan hasilnya dengan baseline. Semua perubahan dihitung langsung di sesi ini.")
    controls, output = st.columns([1, 2])
    with controls:
        st.subheader("Parameter skenario")
        use_ses = st.toggle("Gunakan SES manual", key="sim_ses")
        alpha = st.slider("Alpha skenario", 0.1, 0.9, 0.5, 0.1, disabled=not use_ses, key="sim_alpha")
        policy = st.selectbox("Kebijakan bobot", ["Bobot baseline", "Bobot rata", "Bobot manual"], key="policy")
        base_weights = dict(zip(weights["Criterion"], weights["Weight"]))
        selected_weights = base_weights.copy()
        if policy == "Bobot rata":
            selected_weights = {c: 0.25 for c in CRITERIA_CONFIG}
        elif policy == "Bobot manual":
            selected_weights = {c: st.slider(meta["label"], 1, 100, max(1, round(base_weights[c] * 100)),
                                             key=f"weight_{c}") for c, meta in CRITERIA_CONFIG.items()}
            total = sum(selected_weights.values())
            selected_weights = {c: value / total for c, value in selected_weights.items()}
            st.caption("Bobot manual dinormalisasi agar totalnya 100%.")
        targets = st.multiselect("Target pengurangan diskon", list(monthly.index), default=LOSS_SUBCATEGORIES, key="targets")
        reduction = st.slider("Pengurangan diskon (%)", 0, 100, 0, 5, key="reduction")
        margin_effect = st.checkbox("Sertakan dampak akuntansi pada margin", key="margin_effect")
        st.caption("Contoh: diskon 20% dikurangi 25% menjadi 15%. Dampak margin mengasumsikan volume dan biaya tetap; bukan prediksi respons konsumen.")
    scenario = decision.copy()
    if use_ses:
        changed_forecast = ses_scenario(monthly, alpha).set_index(ENTITY_COL)["Forecast_Sales"]
        scenario["Forecast_Sales"] = scenario[ENTITY_COL].map(changed_forecast)
    mask = scenario[ENTITY_COL].isin(targets)
    old_discount = scenario.loc[mask, "Avg_Discount"].copy()
    new_discount = old_discount * (1 - reduction / 100)
    scenario.loc[mask, "Avg_Discount"] = new_discount
    if margin_effect:
        old_sales = scenario.loc[mask, "Total_Sales"]
        new_sales = old_sales * (1 - new_discount) / (1 - old_discount)
        scenario.loc[mask, "Profit_Margin"] = (scenario.loc[mask, "Total_Profit"] + new_sales - old_sales) / new_sales
    ranked = run_saw(scenario, selected_weights, {c: m["type"] for c, m in CRITERIA_CONFIG.items()})
    comparison = baseline[[ENTITY_COL, "Rank", "SAW_Score"]].merge(
        ranked[[ENTITY_COL, "Rank", "SAW_Score"]], on=ENTITY_COL, suffixes=("_Baseline", "_Skenario"))
    comparison["Naik peringkat"] = comparison["Rank_Baseline"] - comparison["Rank_Skenario"]
    rho = float(spearmanr(comparison["Rank_Baseline"], comparison["Rank_Skenario"]).statistic)
    with output:
        st.subheader("Dampak pada prioritas")
        cols = st.columns(3)
        cols[0].metric("Prioritas skenario", ranked.iloc[0][ENTITY_COL])
        cols[1].metric("Spearman ρ", f"{rho:.4f}")
        cols[2].metric("Produk berpindah", int((comparison["Naik peringkat"] != 0).sum()))
        plot = comparison.melt(id_vars=ENTITY_COL, value_vars=["SAW_Score_Baseline", "SAW_Score_Skenario"],
                               var_name="Skenario", value_name="Skor SAW")
        plot["Skenario"] = plot["Skenario"].str.replace("SAW_Score_", "", regex=False)
        chart(px.bar(plot, x=ENTITY_COL, y="Skor SAW", color="Skenario", barmode="group",
                     labels={ENTITY_COL: "Sub-kategori"}))
        st.caption("ρ mendekati 1 berarti urutan semakin mirip. Nilai ‘Naik peringkat’ positif menunjukkan peningkatan prioritas.")
        st.dataframe(comparison, hide_index=True, use_container_width=True)
        st.caption("Bobot efektif: " + " · ".join(f"{CRITERIA_CONFIG[c]['label']}: {w:.1%}" for c, w in selected_weights.items()))
        st.caption("Bobot baseline tetap dipertahankan saat alpha/diskon berubah, kecuali Anda memilih kebijakan bobot lain.")
        export = comparison.copy()
        export["SES_Alpha"] = alpha if use_ses else "Otomatis"
        export["Pengurangan_Diskon_Pct"] = reduction
        export["Target_Diskon"] = export[ENTITY_COL].isin(targets)
        export["Dampak_Margin"] = margin_effect
        for criterion, weight in selected_weights.items():
            export[f"Bobot_{criterion}"] = weight
        download(export, "hasil_skenario.csv", "scenario_csv")
