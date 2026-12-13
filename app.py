import streamlit as st
import pandas as pd
import numpy as np
import numpy_financial as npf
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="PE LBO Simulator Pro", layout="wide")
st.title("📊 Private Equity LBO Investment Simulator")

# --- SIDEBAR: INPUT PARAMETRI ---
st.sidebar.header("1. Deal & Valutazione")
ebitda_0 = st.sidebar.number_input("EBITDA Iniziale (€M)", value=20.0, step=1.0)
entry_mult = st.sidebar.slider("Entry Multiple (EV/EBITDA)", 5.0, 15.0, 8.5, 0.5)
exit_mult = st.sidebar.slider("Exit Multiple (EV/EBITDA)", 5.0, 15.0, 9.5, 0.5)
holding_period = st.sidebar.slider("Orizzonte Temporale (Anni)", 3, 7, 5)

st.sidebar.header("2. Struttura del Debito")
debt_mult = st.sidebar.slider("Leva Iniziale (Debito / EBITDA)", 0.0, 6.0, 4.0, 0.5)
interest_rate = st.sidebar.slider("Tasso di Interesse Debito (%)", 2.0, 12.0, 6.5, 0.25) / 100
tax_rate = st.sidebar.slider("Aliquota Fiscale (%)", 15.0, 35.0, 25.0, 1.0) / 100

st.sidebar.header("3. Crescita & Cash Flow")
ebitda_growth = st.sidebar.slider("Crescita Annuale EBITDA (%)", 0.0, 20.0, 7.0, 0.5) / 100
fcf_conversion = st.sidebar.slider("FCF Conversion (% di EBITDA prima degli interessi)", 30.0, 90.0, 65.0, 5.0) / 100

# --- FUNZIONE MOTORE LBO RIUTILIZZABILE ---
def run_lbo(ebitda_start, ent_m, ext_m, years_n, d_mult, int_r, tax_r, growth_r, fcf_conv):
    entry_ev = ebitda_start * ent_m
    initial_debt = ebitda_start * d_mult
    initial_equity = entry_ev - initial_debt

    data = []
    curr_ebitda = ebitda_start
    curr_debt = initial_debt

    for y in range(1, years_n + 1):
        curr_ebitda = curr_ebitda * (1 + growth_r)
        unlevered_fcf = curr_ebitda * fcf_conv
        interest = curr_debt * int_r
        tax_shield = interest * tax_r
        levered_fcf = unlevered_fcf - interest + tax_shield

        debt_repayment = min(curr_debt, max(0, levered_fcf))
        ending_debt = curr_debt - debt_repayment

        data.append({
            "Anno": f"Anno {y}",
            "EBITDA": curr_ebitda,
            "Interessi": interest,
            "Levered FCF": levered_fcf,
            "Debito Residuo": ending_debt
        })
        curr_debt = ending_debt

    df_proj = pd.DataFrame(data)
    exit_ebitda = df_proj["EBITDA"].iloc[-1]
    exit_ev = exit_ebitda * ext_m
    final_debt = df_proj["Debito Residuo"].iloc[-1]
    exit_equity = exit_ev - final_debt

    moic = exit_equity / initial_equity if initial_equity > 0 else 0
    cash_flows = [-initial_equity] + [0] * (years_n - 1) + [exit_equity]
    irr = npf.irr(cash_flows) if exit_equity > 0 else -1.0

    return {
        "df": df_proj,
        "entry_ev": entry_ev,
        "initial_debt": initial_debt,
        "initial_equity": initial_equity,
        "exit_ebitda": exit_ebitda,
        "exit_ev": exit_ev,
        "final_debt": final_debt,
        "exit_equity": exit_equity,
        "moic": moic,
        "irr": irr
    }

# Esecuzione caso base
res = run_lbo(ebitda_0, entry_mult, exit_mult, holding_period, debt_mult, interest_rate, tax_rate, ebitda_growth, fcf_conversion)

# --- DASHBOARD KPI ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Entry EV / Equity", f"€{res['entry_ev']:.1f}M / €{res['initial_equity']:.1f}M")
col2.metric("Exit EV / Equity", f"€{res['exit_ev']:.1f}M / €{res['exit_equity']:.1f}M")
col3.metric("MOIC", f"{res['moic']:.2f}x")
col4.metric("IRR", f"{res['irr']*100:.1f}%" if not np.isnan(res['irr']) and res['irr'] > -1 else "N/A")

st.divider()

# --- TABS PER ORGANIZZARE IL PORTFOLIO ---
tab1, tab2, tab3 = st.tabs([
    "📈 Proiezioni & Value Bridge", 
    "🎯 Sensitivity Analysis", 
    "🎲 Simulazione Monte Carlo"
])

# ==============================================================================
# TAB 1: PROIEZIONI & VALUE CREATION BRIDGE (GRAFICO A CASCATA)
# ==============================================================================
with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Proiezioni Finanziarie (€M)")
        st.dataframe(res["df"].style.format({
            "EBITDA": "€{:.2f}M",
            "Interessi": "€{:.2f}M",
            "Levered FCF": "€{:.2f}M",
            "Debito Residuo": "€{:.2f}M"
        }), use_container_width=True)

    with c2:
        st.subheader("Evoluzione Debito vs EBITDA")
        fig_bar = px.bar(res["df"], x="Anno", y=["EBITDA", "Debito Residuo"], barmode="group")
        st.plotly_chart(fig_bar, use_container_width=True)

    st.subheader("🌉 Equity Value Creation Bridge (€M)")
    st.caption("Scomposizione del guadagno dell'investitore tra crescita operativa, espansione del multiplo e riduzione del debito.")

    # Calcolo delle 3 leve di creazione del valore
    ebitda_growth_impact = (res["exit_ebitda"] - ebitda_0) * entry_mult
    multiple_expansion_impact = (exit_mult - entry_mult) * res["exit_ebitda"]
    deleveraging_impact = res["initial_debt"] - res["final_debt"]

    fig_waterfall = go.Figure(go.Waterfall(
        name="Value Creation",
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=[
            "Initial Equity", 
            "Crescita EBITDA", 
            "Multiple Expansion", 
            "Deleveraging (Debito)", 
            "Exit Equity"
        ],
        textposition="outside",
        text=[
            f"€{res['initial_equity']:.1f}M",
            f"+€{ebitda_growth_impact:.1f}M",
            f"{'+' if multiple_expansion_impact >=0 else ''}€{multiple_expansion_impact:.1f}M",
            f"+€{deleveraging_impact:.1f}M",
            f"€{res['exit_equity']:.1f}M"
        ],
        y=[
            res["initial_equity"],
            ebitda_growth_impact,
            multiple_expansion_impact,
            deleveraging_impact,
            res["exit_equity"]
        ],
        connector={"line": {"color": "rgb(63, 63, 63)"}},
    ))
    fig_waterfall.update_layout(showlegend=False, height=450)
    st.plotly_chart(fig_waterfall, use_container_width=True)

# ==============================================================================
# TAB 2: TABELLA DI SENSITIVITÀ (EXIT MULTIPLE VS EBITDA GROWTH)
# ==============================================================================
with tab2:
    st.subheader("🎯 Matrice di Sensitività sull'IRR (%)")
    st.caption("Impatto sull'IRR al variare dell'Exit Multiple (colonne) e della Crescita Annuale dell'EBITDA (righe).")

    # Creazione range attorno ai valori selezionati nella sidebar
    mult_range = [round(exit_mult + step, 1) for step in [-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5] if exit_mult + step > 1]
    growth_range = [round(ebitda_growth + step, 3) for step in [-0.04, -0.02, 0.0, 0.02, 0.04] if ebitda_growth + step >= -0.05]

    sens_matrix = pd.DataFrame(
        index=[f"{g*100:.1f}% Growth" for g in growth_range],
        columns=[f"{m:.1f}x Exit" for m in mult_range]
    )

    for g in growth_range:
        for m in mult_range:
            sim = run_lbo(ebitda_0, entry_mult, m, holding_period, debt_mult, interest_rate, tax_rate, g, fcf_conversion)
            irr_val = sim["irr"] * 100 if (not np.isnan(sim["irr"]) and sim["irr"] > -1) else np.nan
            sens_matrix.loc[f"{g*100:.1f}% Growth", f"{m:.1f}x Exit"] = irr_val

    sens_matrix = sens_matrix.astype(float)

    st.dataframe(
        sens_matrix.style
        .format("{:.1f}%", na_rep="Loss")
        .background_gradient(cmap="RdYlGn", vmin=10, vmax=35),
        use_container_width=True
    )

# ==============================================================================
# TAB 3: SIMULAZIONE MONTE CARLO
# ==============================================================================
with tab3:
    st.subheader("🎲 Simulazione Monte Carlo (1.000 Scenari)")
    st.caption("Simulazione stocastica assumendo incertezza su Crescita EBITDA ed Exit Multiple (distribuzione normale).")

    mc_col1, mc_col2, mc_col3 = st.columns(3)
    n_sims = mc_col1.selectbox("Numero di Simulazioni", [500, 1000, 5000], index=1)
    vol_growth = mc_col2.slider("Volatilità Crescita EBITDA (±%)", 0.5, 5.0, 2.0, 0.5) / 100
    vol_mult = mc_col3.slider("Volatilità Exit Multiple (±x)", 0.2, 2.5, 1.0, 0.1)

    # Generazione casuale vettorizzata dei parametri
    np.random.seed(42)
    sim_growths = np.random.normal(ebitda_growth, vol_growth, n_sims)
    sim_mults = np.random.normal(exit_mult, vol_mult, n_sims)

    # Calcolo vettorizzato per velocità istantanea
    sim_exit_ebitda = ebitda_0 * ((1 + sim_growths) ** holding_period)
    sim_exit_ev = sim_exit_ebitda * np.maximum(1.0, sim_mults)
    # Approssimiamo il debito finale usando il caso base o calcolandolo per ciascuno
    sim_irrs = []
    for g, m in zip(sim_growths, sim_mults):
        out = run_lbo(ebitda_0, entry_mult, max(1.0, m), holding_period, debt_mult, interest_rate, tax_rate, g, fcf_conversion)
        if not np.isnan(out["irr"]) and out["irr"] > -1:
            sim_irrs.append(out["irr"] * 100)

    sim_irrs = np.array(sim_irrs)

    # Metriche probabilistiche
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("IRR Medio Atteso", f"{np.mean(sim_irrs):.1f}%")
    m2.metric("IRR Mediano (P50)", f"{np.median(sim_irrs):.1f}%")
    m3.metric("Scenario Prudente (P10)", f"{np.percentile(sim_irrs, 10):.1f}%")
    prob_target = np.mean(sim_irrs >= 20.0) * 100
    m4.metric("Probabilità IRR ≥ 20%", f"{prob_target:.1f}%")

    # Istogramma distribuzione IRR
    fig_mc = px.histogram(
        x=sim_irrs, 
        nbins=40, 
        labels={"x": "IRR (%)", "y": "Frequenza Scenari"},
        title="Distribuzione di Probabilità dell'IRR"
    )
    fig_mc.add_vline(x=20.0, line_dash="dash", line_color="red", annotation_text="Target Hurdle Rate (20%)")
    fig_mc.add_vline(x=np.median(sim_irrs), line_dash="solid", line_color="green", annotation_text="Mediana")
    st.plotly_chart(fig_mc, use_container_width=True)
