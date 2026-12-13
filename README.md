# 📊 Private Equity LBO Investment Simulator

Un simulatore interattivo di **Leveraged Buyout (LBO)** sviluppato in Python e Streamlit per analizzare la fattibilità finanziaria di un'operazione di Private Equity, la struttura del debito e i rendimenti attesi per gli investitori.

## 🚀 Funzionalità Principali

* **Motore di Calcolo LBO:** Modellazione dinamica di *Sources & Uses*, proiezioni operative multi-anno, piano di ammortamento del debito con meccanismo di **Cash Sweep** e calcolo automatico di **IRR** e **MOIC**.
* **Equity Value Creation Bridge:** Grafico a cascata (*Waterfall Chart*) che scompone la creazione di valore per gli azionisti in tre driver: *Crescita dell'EBITDA*, *Espansione del Multiplo* e *Deleveraging*.
* **Sensitivity Analysis:** Matrice a doppia entrata con gradiente visivo per valutare l'impatto sull'IRR al variare congiunto di *Exit Multiple* e *Crescita dell'EBITDA*.
* **Simulazione Monte Carlo:** Analisi stocastica su migliaia di scenari (distribuzione normale) con calcolo del rendimento atteso, scenario prudente (**P10**) e probabilità di superare l'**Hurdle Rate del 20%**.

## 🛠️ Stack Tecnologico

* **Python 3.10+**
* **Streamlit** (Interfaccia web interattiva)
* **Pandas & NumPy / NumPy-Financial** (Modellazione finanziaria e calcoli vettorializzati)
* **Plotly & Matplotlib** (Data visualization)
