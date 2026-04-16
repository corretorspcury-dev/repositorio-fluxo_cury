import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import re
from datetime import datetime

# Configuração da Página para Mobile-First
st.set_page_config(page_title="Analista Financeiro de Obras", layout="wide")

# Custom CSS para melhorar a visualização no celular
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stMetric { background-color: white; padding: 15px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
    </style>
    """, unsafe_allow_html=True)

def limpar_moeda(valor):
    if isinstance(valor, str):
        # Remove R$, pontos de milhar e troca vírgula por ponto
        valor = re.sub(r'[^\d,]', '', valor).replace(',', '.')
        return float(valor)
    return valor

def classificar_pagamento(row, media_mensal, primeira_data):
    valor = row['Valor']
    data = row['Data']
    
    if data == primeira_data and valor > media_mensal * 1.5:
        return "Entrada/Ato", "#FF4C4C", "🔑"
    elif valor == 0:
        return "Pausa", "#2ECC71", "🌴"
    elif valor > media_mensal * 1.8:
        return "Reforço/Intermediária", "#F39C12", "⚠️"
    else:
        return "Mensalidade Padrão", "#3498DB", "📅"

st.title("🏗️ Analista Financeiro de Obras")
st.subheader("Transforme seu fluxo de pagamentos em insights")

# Upload do Arquivo
uploaded_file = st.file_uploader("Envie seu CSV de pagamentos", type="csv")

if uploaded_file:
    # Parsing dos dados
    df = pd.read_csv(uploaded_file)
    
    # Tratamento de Colunas (ajuste os nomes conforme seu CSV)
    # Espera-se colunas: "Mes" e "Valor"
    df.columns = [c.strip() for c in df.columns]
    df['Valor'] = df.iloc[:, 1].apply(limpar_moeda) # Assume que a 2ª coluna é o valor
    
    # Agrupamento por Mês (Caso haja mais de um pagamento no mesmo mês)
    df_grouped = df.groupby(df.iloc[:, 0], sort=False).sum().reset_index()
    df_grouped.columns = ['Mes_Ano', 'Valor']
    
    # Cálculos de Apoio
    valores_positivos = df_grouped[df_grouped['Valor'] > 0]['Valor']
    media_mensal = valores_positivos.median()
    primeira_data = df_grouped['Mes_Ano'].iloc[0]
    
    # Aplicar Classificação
    classificacao = df_grouped.apply(lambda r: classificar_pagamento(r, media_mensal, primeira_data), axis=1)
    df_grouped['Categoria'] = [x[0] for x in classificacao]
    df_grouped['Cor'] = [x[1] for x in classificacao]
    df_grouped['Icone'] = [x[2] for x in classificacao]
    
    # --- INFOGRÁFICO DE ALTA PRECISÃO (Plotly) ---
    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=df_grouped['Mes_Ano'],
        y=df_grouped['Valor'],
        marker_color=df_grouped['Cor'],
        text=df_grouped['Icone'],
        textposition='outside',
        hovertemplate="<b>%{x}</b><br>Total: R$ %{y:,.2f}<br>Tipo: %{customdata}<extra></extra>",
        customdata=df_grouped['Categoria']
    ))

    fig.update_layout(
        xaxis_type='category', # REGRA DE OURO: Não interpola datas
        title="Fluxo de Pagamentos Detalhado",
        xaxis_title="Mês/Ano",
        yaxis_title="Valor (R$)",
        showlegend=False,
        margin=dict(l=20, r=20, t=60, b=20),
        height=500,
        yaxis=dict(tickprefix="R$ "),
        hoverlabel=dict(bgcolor="white", font_size=16)
    )

    st.plotly_chart(fig, use_container_width=True)

    # --- RESUMO EXECUTIVO ---
    st.markdown("---")
    st.header("📋 Resumo Executivo")
    
    col1, col2 = st.columns(2)
    total_geral = df_grouped['Valor'].sum()
    
    with col1:
        st.metric("Investimento Total", f"R$ {total_geral:,.2f}")
    
    with col2:
        num_reforcos = len(df_grouped[df_grouped['Categoria'] == "Reforço/Intermediária"])
        st.metric("Parcelas de Reforço", f"{num_reforcos}x")

    st.markdown("### 📝 Faseamento da Obra")
    
    # Lógica de Texto Dinâmico
    entrada = df_grouped.iloc[0]
    st.write(f"• **Fase 1 (Entrada):** Seu compromisso inicial em {entrada['Mes_Ano']} foi de **R$ {entrada['Valor']:,.2f}** {entrada['Icone']}.")
    
    st.write(f"• **Fase 2 (Mensalidades):** Você terá parcelas padrão em torno de **R$ {media_mensal:,.2f}**.")
    
    reforcos = df_grouped[df_grouped['Categoria'] == "Reforço/Intermediária"]
    if not reforcos.empty:
        meses_ref = ", ".join(reforcos['Mes_Ano'].tolist())
        st.write(f"• **Atenção (Reforços):** Nos meses **{meses_ref}**, os valores são significativamente maiores {reforcos['Icone'].iloc[0]}. Planeje seu caixa para essas datas.")

    # Dicas Financeiras
    st.markdown("---")
    st.markdown("### 💡 Dica do Especialista")
    pausas = df_grouped[df_grouped['Categoria'] == "Pausa"]
    if not pausas.empty:
        st.info(f"Vimos que você tem {len(pausas)} meses de folga (🌴). Use esse período para investir o valor da mensalidade e criar uma reserva para a entrega das chaves.")
    
    if not reforcos.empty:
        st.warning("Dica: Como existem parcelas de reforço (⚠️), considere provisionar 1/12 do valor dessas parcelas todos os meses para evitar sustos no orçamento.")

else:
    st.info("Aguardando upload do arquivo CSV para gerar o dashboard. Certifique-se de que o arquivo tenha as colunas 'Mês' e 'Valor'.")
