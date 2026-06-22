import streamlit as st
import pandas as pd
import plotly.express as px
import pyodbc
import requests
import json
import re
import os
from dotenv import load_dotenv

# ── Carregar variáveis de ambiente ───────────────────────────────
load_dotenv()
API_KEY  = os.getenv("ANTHROPIC_API_KEY")
SERVIDOR = os.getenv("DB_SERVIDOR", "GALAN")
BANCO    = os.getenv("DB_BANCO", "VarejoDB")

# ── Config Streamlit ─────────────────────────────────────────────
st.set_page_config(
    page_title="Agente Comercial IA",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── CSS ──────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0f1117; color: #ffffff; }
    .main-header {
        background: linear-gradient(135deg, #00C4CC 0%, #006BFF 100%);
        padding: 20px 30px; border-radius: 12px; margin-bottom: 20px;
    }
    .main-header h1 { color: white; margin: 0; font-size: 28px; }
    .main-header p  { color: rgba(255,255,255,0.85); margin: 5px 0 0; font-size: 14px; }
    .metric-card {
        background: #1e2130; border-radius: 10px;
        padding: 15px 20px; border-left: 4px solid #00C4CC;
        margin-bottom: 10px;
    }
    .metric-card h3 { color: #8A8A9A; font-size: 12px; margin: 0; text-transform: uppercase; }
    .metric-card p  { color: #ffffff; font-size: 22px; font-weight: bold; margin: 5px 0 0; }
    .chat-user {
        background: #1e2130; border-radius: 10px;
        padding: 12px 16px; margin: 8px 0;
        border-left: 4px solid #006BFF;
    }
    .chat-agent {
        background: #162032; border-radius: 10px;
        padding: 12px 16px; margin: 8px 0;
        border-left: 4px solid #00C4CC;
    }
    .stTextInput > div > div > input {
        background-color: #1e2130 !important;
        color: white !important;
        border: 1px solid #2d3748 !important;
        border-radius: 8px !important;
    }
    .stButton > button {
        background: linear-gradient(135deg, #00C4CC, #006BFF);
        color: white; border: none; border-radius: 8px;
        font-weight: bold; padding: 8px 20px;
    }
</style>
""", unsafe_allow_html=True)

# ── Conexão SQL Server ───────────────────────────────────────────
@st.cache_resource
def conectar_sqlserver():
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={SERVIDOR};"
        f"DATABASE={BANCO};"
        f"Trusted_Connection=yes;"
        f"TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)

conn = conectar_sqlserver()

# ── Schema para o LLM ────────────────────────────────────────────
SCHEMA = """
Você é um analista de dados especialista em varejo. Converta perguntas em português para SQL Server (T-SQL).

TABELAS:

fato_vendas:
  id_venda, data (DATE), ano (INT), mes (INT), dia_semana (VARCHAR),
  id_vendedor (INT), nome_vendedor (VARCHAR), regiao (VARCHAR), canal (VARCHAR),
  id_produto (INT), produto (VARCHAR), categoria (VARCHAR),
  quantidade (INT), preco_unitario (DECIMAL), valor_total (DECIMAL)

dim_vendedores:
  id_vendedor, nome, regiao, canal_principal, data_admissao

dim_produtos:
  id_produto, produto, categoria, preco_unitario

REGIÕES: Sul, Sudeste, Centro-Oeste, Norte, Nordeste
CANAIS: Loja Física, E-commerce, Aplicativo, Televendas
CATEGORIAS: Mercearia, Bebidas, Limpeza, Higiene Pessoal, Frios e Laticínios, Hortifruti
PERÍODO: 2020 a 2026

REGRAS:
- Use T-SQL (SQL Server). Para TOP use SELECT TOP N, não LIMIT.
- Retorne APENAS um JSON com as chaves: "sql", "resposta", "tipo_grafico"
- tipo_grafico pode ser: "bar", "line", "pie", "table" ou null
- Para rankings use TOP 10 por padrão
- "esse ano" = ano = 2026 | "ano passado" = ano = 2025
- Sem texto fora do JSON, sem markdown, sem explicações

EXEMPLO:
{"sql": "SELECT TOP 10 nome_vendedor, SUM(valor_total) as faturamento FROM fato_vendas WHERE ano = 2025 GROUP BY nome_vendedor ORDER BY faturamento DESC", "resposta": "Top 10 vendedores de 2025:", "tipo_grafico": "bar"}
"""

# ── Chamar API Claude ─────────────────────────────────────────────
def consultar_agente(pergunta: str) -> dict:
    try:
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "Content-Type": "application/json",
                "x-api-key": API_KEY,
                "anthropic-version": "2023-06-01"
            },
            json={
                "model": "claude-sonnet-4-6",
                "max_tokens": 1000,
                "system": SCHEMA,
                "messages": [{"role": "user", "content": pergunta}]
            },
            timeout=30
        )
        texto = resp.json()["content"][0]["text"]
        texto = re.sub(r"```json|```", "", texto).strip()
        return json.loads(texto)
    except Exception as e:
        return {"sql": None, "resposta": f"Erro ao consultar IA: {e}", "tipo_grafico": None}

# ── Executar SQL no SQL Server ───────────────────────────────────
def executar_sql(sql: str) -> pd.DataFrame | None:
    try:
        return pd.read_sql(sql, conn)
    except Exception as e:
        st.error(f"Erro SQL: {e}")
        return None

# ── Gerar gráfico ────────────────────────────────────────────────
def gerar_grafico(df: pd.DataFrame, tipo: str, titulo: str):
    if df is None or df.empty or tipo is None:
        return

    cols_num = df.select_dtypes(include="number").columns.tolist()
    cols_txt = df.select_dtypes(exclude="number").columns.tolist()
    if not cols_num:
        return

    x_col = cols_txt[0] if cols_txt else df.columns[0]
    y_col = cols_num[0]
    cores = ["#00C4CC","#006BFF","#FFD166","#06D6A0","#EF476F"]

    if tipo == "bar":
        fig = px.bar(df, x=x_col, y=y_col, color_discrete_sequence=cores,
                     title=titulo, template="plotly_dark")
        fig.update_layout(paper_bgcolor="#0f1117", plot_bgcolor="#1e2130")
        st.plotly_chart(fig, use_container_width=True)

    elif tipo == "line":
        fig = px.line(df, x=x_col, y=y_col, color_discrete_sequence=cores,
                      title=titulo, template="plotly_dark", markers=True)
        fig.update_layout(paper_bgcolor="#0f1117", plot_bgcolor="#1e2130")
        st.plotly_chart(fig, use_container_width=True)

    elif tipo == "pie":
        fig = px.pie(df, names=x_col, values=y_col,
                     color_discrete_sequence=cores,
                     title=titulo, template="plotly_dark")
        fig.update_layout(paper_bgcolor="#0f1117")
        st.plotly_chart(fig, use_container_width=True)

# ── Métricas gerais (cache) ──────────────────────────────────────
@st.cache_data
def metricas_gerais():
    fat  = pd.read_sql("SELECT SUM(valor_total) FROM fato_vendas", conn).iloc[0,0]
    qtd  = pd.read_sql("SELECT COUNT(*) FROM fato_vendas", conn).iloc[0,0]
    fat26 = pd.read_sql("SELECT SUM(valor_total) FROM fato_vendas WHERE ano=2026", conn).iloc[0,0]
    fat25 = pd.read_sql("SELECT SUM(valor_total) FROM fato_vendas WHERE ano=2025", conn).iloc[0,0]
    return fat, qtd, fat26, fat25

# ── Layout ───────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
  <h1>🛒 Agente Comercial IA</h1>
  <p>Pergunte qualquer coisa sobre as vendas em linguagem natural</p>
</div>
""", unsafe_allow_html=True)

fat, qtd, fat26, fat25 = metricas_gerais()

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="metric-card"><h3>Faturamento Total</h3><p>R$ {fat/1e6:.1f}M</p></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="metric-card"><h3>Total de Vendas</h3><p>{qtd:,}</p></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="metric-card"><h3>Faturamento 2026</h3><p>R$ {fat26/1e6:.1f}M</p></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="metric-card"><h3>Faturamento 2025</h3><p>R$ {fat25/1e6:.1f}M</p></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Sugestões rápidas
st.markdown("**Sugestões:**")
sugestoes = [
    "Top 10 vendedores de 2025",
    "Faturamento por região em 2024",
    "Evolução mensal de vendas em 2023",
    "Categoria mais vendida por canal",
    "Vendas por canal em 2026",
]
cols = st.columns(len(sugestoes))
for i, (col, s) in enumerate(zip(cols, sugestoes)):
    with col:
        if st.button(s, key=f"s{i}"):
            st.session_state.pergunta_ativa = s

# ── Chat ─────────────────────────────────────────────────────────
if "historico" not in st.session_state:
    st.session_state.historico = []
if "pergunta_ativa" not in st.session_state:
    st.session_state.pergunta_ativa = ""

pergunta_digitada = st.text_input(
    "💬 Faça sua pergunta:",
    placeholder="Ex: Qual o produto mais vendido no Sudeste em 2025?",
    key="input"
)

pergunta = st.session_state.pergunta_ativa if st.session_state.pergunta_ativa else pergunta_digitada

if st.session_state.pergunta_ativa:
    st.session_state.pergunta_ativa = ""

if pergunta:
    st.session_state.historico.append({"role": "user", "texto": pergunta})

    with st.spinner("Consultando..."):
        resultado = consultar_agente(pergunta)

    sql_gerado = resultado.get("sql")
    resposta   = resultado.get("resposta", "Não foi possível responder.")
    tipo_graf  = resultado.get("tipo_grafico")
    df_result  = executar_sql(sql_gerado) if sql_gerado else None

    st.session_state.historico.append({
        "role": "agent", "texto": resposta,
        "sql": sql_gerado, "df": df_result,
        "tipo": tipo_graf, "pergunta": pergunta
    })

# Exibir histórico
for msg in reversed(st.session_state.historico):
    if msg["role"] == "user":
        st.markdown(f'<div class="chat-user">👤 <b>Você:</b> {msg["texto"]}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="chat-agent">🤖 <b>Agente:</b> {msg["texto"]}</div>', unsafe_allow_html=True)
        if msg.get("df") is not None and not msg["df"].empty:
            gerar_grafico(msg["df"], msg.get("tipo"), msg.get("pergunta",""))
            st.dataframe(msg["df"], use_container_width=True, hide_index=True)
        if msg.get("sql"):
            with st.expander("Ver SQL gerado"):
                st.code(msg["sql"], language="sql")

# ── Sidebar ──────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 📊 Sobre a Base")
    st.info("**500.000 vendas**\n\n2020 a 2026\n\n50 vendedores\n\n30 produtos\n\n5 regiões\n\n4 canais")
    st.markdown("### 🗂️ Categorias")
    for cat in ["Mercearia","Bebidas","Limpeza","Higiene Pessoal","Frios e Laticínios","Hortifruti"]:
        st.markdown(f"- {cat}")
    st.markdown("---")
    st.markdown("**github.com/RoneyGalan**")
    if st.button("🗑️ Limpar conversa"):
        st.session_state.historico = []
        st.rerun()
