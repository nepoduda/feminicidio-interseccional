import os
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine

st.set_page_config(page_title="Feminicídio Interseccional", layout="wide")

ACENTO = "#5E4B8B"
CINZA = "#A8A3B5"

st.markdown("""
<style>
.block-container {padding-top: 1.5rem;}
.topo {border-bottom: 3px solid #5E4B8B; padding-bottom: .6rem; margin-bottom: 1.2rem;}
.topo h1 {color: #5E4B8B; font-size: 1.9rem; margin: 0;}
.topo p {color: #6B6677; margin: .25rem 0 0 0; font-size: .9rem;}
[data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #D9D5E0;
    border-top: 4px solid #5E4B8B; padding: 12px 16px; border-radius: 6px;}
[data-testid="stMetricLabel"] p {color: #6B6677;}
[data-testid="stMetricValue"] {color: #5E4B8B;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=600)
def carregar_dados():
    uri = os.environ["AIVEN_PG_URI"] if "AIVEN_PG_URI" in os.environ else st.secrets["AIVEN_PG_URI"]
    uri = uri.replace("postgres://", "postgresql+psycopg2://", 1)
    return pd.read_sql("SELECT * FROM fato_violencia", create_engine(uri))


df = carregar_dados()

TIPO_SIM = "Óbito feminino por agressão (proxy)"
CRIMES = {
    "Feminicídio": "Feminicídio",
    "Tentativa de feminicídio": "Tentativa de feminicídio",
    "Estupro (Bahia, 2025)": "Estupro (SSP-BA)",
    "Óbitos femininos por agressão (SIM, com raça/cor)": TIPO_SIM,
}
REGIAO = {
    'AC': 'Norte', 'AP': 'Norte', 'AM': 'Norte', 'PA': 'Norte', 'RO': 'Norte', 'RR': 'Norte', 'TO': 'Norte',
    'AL': 'Nordeste', 'BA': 'Nordeste', 'CE': 'Nordeste', 'MA': 'Nordeste', 'PB': 'Nordeste',
    'PE': 'Nordeste', 'PI': 'Nordeste', 'RN': 'Nordeste', 'SE': 'Nordeste',
    'DF': 'Centro-Oeste', 'GO': 'Centro-Oeste', 'MT': 'Centro-Oeste', 'MS': 'Centro-Oeste',
    'ES': 'Sudeste', 'MG': 'Sudeste', 'RJ': 'Sudeste', 'SP': 'Sudeste',
    'PR': 'Sul', 'RS': 'Sul', 'SC': 'Sul',
}
COORD = {
    'AC': (-9.0, -70.8), 'AL': (-9.6, -36.8), 'AP': (1.4, -51.8), 'AM': (-3.9, -65.0),
    'BA': (-12.9, -41.7), 'CE': (-5.2, -39.3), 'DF': (-15.8, -47.9), 'ES': (-19.6, -40.6),
    'GO': (-15.9, -49.6), 'MA': (-5.0, -45.3), 'MT': (-12.9, -55.9), 'MS': (-20.5, -54.5),
    'MG': (-18.5, -44.6), 'PA': (-3.9, -52.5), 'PB': (-7.1, -36.8), 'PR': (-24.6, -51.5),
    'PE': (-8.3, -37.9), 'PI': (-7.7, -42.7), 'RJ': (-22.2, -42.6), 'RN': (-5.8, -36.6),
    'RS': (-29.7, -53.5), 'RO': (-10.9, -62.8), 'RR': (2.1, -61.4), 'SC': (-27.3, -50.5),
    'SP': (-22.2, -48.8), 'SE': (-10.6, -37.4), 'TO': (-10.2, -48.3),
}
ORDEM_RACA = ["Branca", "Preta", "Parda", "Amarela", "Indígena", "Não informada"]


def fmt(n):
    return f"{int(n):,}".replace(",", ".")



st.markdown("""
<div class="topo">
  <h1>Feminicídio Interseccional</h1>
  <p>Monitoramento de Segurança Pública · ODS 5 (Igualdade de Gênero) × ODS 18 (Igualdade Étnico-Racial)</p>
  <p>Fontes: SINESP-VDE (registros policiais), SIM/DataSUS (óbitos por raça/cor) e SSP-BA (estupro, Bahia, 2025)</p>
</div>
""", unsafe_allow_html=True)


st.sidebar.markdown("### Filtros")
st.sidebar.caption(f"Dados lidos do PostgreSQL (Aiven): {len(df)} linhas")

disponiveis = {k: v for k, v in CRIMES.items() if v in set(df["tipo_ocorrencia"])}
crime_lbl = st.sidebar.selectbox("Crime", list(disponiveis))
tipo_sel = disponiveis[crime_lbl]
is_sim = tipo_sel == TIPO_SIM

anos = sorted(df["ano"].unique())
ano_sel = st.sidebar.multiselect("Ano", anos, default=anos)

regioes = sorted({REGIAO[u] for u in df["uf"].unique() if u in REGIAO})
reg_sel = st.sidebar.multiselect("Região", regioes, default=regioes)

ufs_disp = sorted(u for u in df["uf"].unique() if REGIAO.get(u) in reg_sel)
uf_sel = st.sidebar.multiselect("UF", ufs_disp, default=ufs_disp)

racas = [r for r in ORDEM_RACA if r in set(df.loc[df["fonte"] == "SIM", "raca_cor"])]
raca_sel = st.sidebar.multiselect("Raça/cor da vítima", racas, default=racas)
st.sidebar.caption("Raça/cor existe só no SIM. Nos demais crimes, o filtro atua apenas no gráfico de raça/cor.")

so_ate_agosto = st.sidebar.checkbox("Período comum às fontes (jan–ago)", value=True)


base = df[df["ano"].isin(ano_sel) & df["uf"].isin(uf_sel)]
if so_ate_agosto:
    base = base[base["mes"] <= 8]

sim_f = base[(base["fonte"] == "SIM") & base["raca_cor"].isin(raca_sel)]
f = sim_f if is_sim else base[base["tipo_ocorrencia"] == tipo_sel]

st.subheader(crime_lbl)
if "SSP-BA" in tipo_sel:
    st.info("Indicador anual (2025) e somente da Bahia: a base da SSP-BA não traz mês nem outras UFs.")
if not is_sim and set(raca_sel) != set(racas):
    st.info("Os registros policiais não trazem raça/cor. O filtro de raça/cor foi aplicado apenas ao gráfico de raça/cor (SIM).")

if f.empty:
    st.warning("Nenhum dado para esses filtros. Alguns crimes existem só para certos anos ou UFs "
               "(por exemplo, Estupro: Bahia, 2025).")
    st.stop()


g_uf = f.groupby("uf", as_index=False)["qtd"].sum().sort_values("qtd")
total = f["qtd"].sum()
top = g_uf.iloc[-1]

UMA_UF = len(g_uf) == 1

c1, c2, c3 = st.columns(3)
c1.metric("Total no recorte", fmt(total))
c2.metric("UF com mais casos" if not UMA_UF else "Cobertura", f"{top['uf']} · {fmt(top['qtd'])}" if not UMA_UF else f"Somente {top['uf']}")
if is_sim:
    inf = f[f["raca_cor"] != "Não informada"]
    if inf["qtd"].sum() > 0:
        neg = inf[inf["raca_cor"].isin(["Preta", "Parda"])]["qtd"].sum()
        c3.metric("Mulheres negras (pretas + pardas)", f"{100 * neg / inf['qtd'].sum():.1f}%")
    else:
        c3.metric("Mulheres negras (pretas + pardas)", "—")
elif UMA_UF:
    c3.metric("Período", "Ano de 2025")
else:
    c3.metric("Participação da UF líder", f"{100 * top['qtd'] / total:.1f}%" if total > 0 else "—")

st.write("")


col1, col2 = st.columns(2)

if UMA_UF:
    uf_unica = g_uf.iloc[0]["uf"]
    st.markdown(f"**Perfil da violência contra a mulher: {uf_unica}, 2025**")
    perfil = df[(df["uf"] == uf_unica) & (df["ano"] == 2025) & df["tipo_ocorrencia"].isin(
        ["Estupro (SSP-BA)", "Tentativa de feminicídio", "Feminicídio"])]
    g_perf = perfil.groupby("tipo_ocorrencia", as_index=False)["qtd"].sum().sort_values("qtd")
    g_perf["tipo_ocorrencia"] = g_perf["tipo_ocorrencia"].str.replace(" (SSP-BA)", "", regex=False)
    fig_perf = px.bar(g_perf, x="qtd", y="tipo_ocorrencia", orientation="h", text="qtd",
                      color_discrete_sequence=[ACENTO], template="plotly_white")
    fig_perf.update_layout(height=300, xaxis_title="Vítimas", yaxis_title="",
                           margin=dict(l=0, r=10, t=10, b=0))
    st.plotly_chart(fig_perf, width="stretch")
    st.caption("Estupro: SSP-BA. Feminicídio e tentativa: SINESP-VDE, cujos totais para a Bahia coincidem com os da SSP-BA. "
               "Não há comparação entre UFs nem mapa, porque a base de estupro cobre só a Bahia.")
else:
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Vítimas por UF**")
        fig_uf = px.bar(g_uf, x="qtd", y="uf", orientation="h", text="qtd",
                        color_discrete_sequence=[ACENTO], template="plotly_white")
        fig_uf.update_layout(height=600, xaxis_title="Vítimas", yaxis_title="",
                             margin=dict(l=0, r=10, t=10, b=0))
        st.plotly_chart(fig_uf, width="stretch")

    with col2:
        st.markdown("**Mapa: onde se concentram**")
        g_map = g_uf.copy()
        g_map["lat"] = g_map["uf"].map(lambda u: COORD.get(u, (None, None))[0])
        g_map["lon"] = g_map["uf"].map(lambda u: COORD.get(u, (None, None))[1])
        g_map = g_map.dropna(subset=["lat", "lon"])
        fig_map = px.scatter_geo(g_map, lat="lat", lon="lon", size="qtd", hover_name="uf",
                                 hover_data={"qtd": True, "lat": False, "lon": False},
                                 color_discrete_sequence=[ACENTO], size_max=40)
        fig_map.update_traces(marker=dict(opacity=0.65, line=dict(width=0.5, color="white")))
        fig_map.update_geos(scope="south america", lataxis_range=[-35, 6], lonaxis_range=[-75, -33],
                            showcountries=True, countrycolor="#C9C5D3", showland=True,
                            landcolor="#F4F2F7", showocean=True, oceancolor="#FFFFFF",
                            showframe=False)
        fig_map.update_layout(height=600, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig_map, width="stretch")