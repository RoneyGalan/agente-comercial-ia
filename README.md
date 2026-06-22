# 🛒 Agente Comercial IA - Varejo

Agente conversacional que responde perguntas sobre dados de vendas em linguagem natural, gera SQL automaticamente e plota gráficos interativos.

## Stack
- **Python** + **Streamlit** (interface)
- **Claude API** (linguagem natural → SQL)
- **SQLite** (banco em memória)
- **Plotly** (visualizações)

## Base de Dados
- 500.000 vendas | 2020–2026
- 50 vendedores | 5 regiões | 4 canais
- 30 produtos | 6 categorias

## Como rodar
```bash
pip install streamlit plotly pandas requests
streamlit run app.py
```

## Exemplos de perguntas
- "Top 10 vendedores de 2025"
- "Faturamento por região em 2024"
- "Qual categoria mais vendida no Nordeste?"
- "Evolução mensal de vendas em 2023"
- "Compare vendas de Bebidas vs Mercearia"

## Autor
**Roney Galan** | github.com/RoneyGalan
