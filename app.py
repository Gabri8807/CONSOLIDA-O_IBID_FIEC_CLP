import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
import altair as alt
import os
import logging

# Configuração da página
st.set_page_config(
    page_title="Dashboard Rankings - IBID, CLP, FIEC",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS customizado
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1e40af;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #64748b;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        padding: 0 24px;
        background-color: #f1f5f9;
        border-radius: 8px 8px 0 0;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #3b82f6;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# Mapeamento de regiões
REGIOES = {
    "Norte": ["AC", "AP", "AM", "PA", "RO", "RR", "TO"],
    "Nordeste": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Centro-Oeste": ["DF", "GO", "MS", "MT"],
    "Sudeste": ["ES", "MG", "RJ", "SP"],
    "Sul": ["PR", "RS", "SC"]
}

def get_regiao(uf):
    """Retorna a região de uma UF"""
    for regiao, ufs in REGIOES.items():
        if uf in ufs:
            return regiao
    return "Desconhecida"

# Hierarquia das instituições
HIERARQUIA = {
    "IBID": {
        "Instituições": ["Ambiente institucional", "Ambiente regulatório", "Ambiente de negócios"],
        "Capital Humano": ["Educação básica", "Ensino superior", "P&D"],
        "Infraestrutura": ["TICs", "Infraestrutura geral", "Sustentabilidade"],
        "Economia": ["Crédito", "Investimento", "Indústria, comércio e serviços"],
        "Negócios": ["Força de trabalho qualificada", "Apoio à inovação", "Absorção de conhecimento"],
        "Conhecimento e tecnologia": ["Criação de conhecimento", "Impacto do conhecimento", "Difusão do conhecimento"],
        "Economia Criativa": ["Ativos intangíveis", "Bens e serviços criativos", "Criatividade online"]
    },
    "CLP": {
        "Inovação": []  # CLP não tem dimensões
    },
    "FIEC": {
        "Indice de Inovação dos Estados": [
            "Capacidades", "Resultados"
        ]
    }
}

@st.cache_data
def carregar_dados_excel(arquivo):
    """Carrega todas as planilhas do Excel"""
    try:
        xls = pd.ExcelFile(arquivo)
        dfs = {}
        for sheet_name in xls.sheet_names:
            df = pd.read_excel(arquivo, sheet_name=sheet_name)
            # Tratar valores vazios e "-"
            df = df.replace(['-', ''], np.nan)
            dfs[sheet_name] = df
        return dfs
    except Exception as e:
        st.error(f"Erro ao carregar arquivo: {e}")
        return None

def criar_grafico_ranking(df, coluna_nota, coluna_uf, titulo, cor='#3b82f6'):
    """Cria gráfico de barras para ranking"""
    df_sorted = df.sort_values(by=coluna_nota, ascending=False)
    
    fig = px.bar(
        df_sorted,
        x=coluna_uf,
        y=coluna_nota,
        title=titulo,
        labels={coluna_uf: 'Estado', coluna_nota: 'Nota'},
        color_discrete_sequence=[cor]
    )
    
    fig.update_layout(
        xaxis_tickangle=-45,
        height=500,
        showlegend=False,
        hovermode='x unified'
    )
    
    return fig

def criar_grafico_comparacao_regional(df, coluna_uf, coluna_nota):
    """Cria gráfico de média por região"""
    df['Regiao'] = df[coluna_uf].apply(get_regiao)
    df_regiao = df.groupby('Regiao')[coluna_nota].mean().reset_index()
    df_regiao = df_regiao.sort_values(by=coluna_nota, ascending=False)
    
    fig = px.bar(
        df_regiao,
        x='Regiao',
        y=coluna_nota,
        title='Média de Notas por Região',
        labels={'Regiao': 'Região', coluna_nota: 'Média'},
        color='Regiao',
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    
    fig.update_layout(height=400, showlegend=False)
    return fig

def criar_tabela_top10(df, coluna_posicao, coluna_uf, coluna_nota):
    """Cria tabela com top 10"""
    df['Regiao'] = df[coluna_uf].apply(get_regiao)
    df_top = df.nsmallest(10, coluna_posicao)
    
    return df_top[[coluna_posicao, coluna_uf, 'Regiao', coluna_nota]].reset_index(drop=True)

def criar_grafico_cascata_delta(df, coluna_uf, coluna_delta):
    """Cria gráfico de cascata para delta de posição"""
    df_sorted = df.sort_values(by=coluna_delta)
    
    fig = go.Figure(go.Waterfall(
        name="Delta",
        orientation="v",
        measure=["relative"] * len(df_sorted),
        x=df_sorted[coluna_uf].tolist(),
        y=df_sorted[coluna_delta].tolist(),
        connector={"line": {"color": "rgb(63, 63, 63)"}},
    ))
    
    fig.update_layout(
        title="Variação de Posição entre Anos",
        showlegend=False,
        height=500
    )
    
    return fig

# Título principal
st.markdown('<h1 class="main-header">📊 Dashboard Consolidação </h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Análise Comparativa: IBID, CLP e FIEC</p>', unsafe_allow_html=True)

# Sidebar - Filtros
st.sidebar.title("🔍 Filtros")

# Upload de arquivo
arquivo_excel = "ComparacaoIBID_CLP_FIEC.xlsx"

# Inicializar dados
dados_excel = carregar_dados_excel(arquivo_excel)

# Filtros
st.sidebar.markdown("---")
organizacoes_disponiveis = ["IBID", "CLP", "FIEC"]
organizacoes_selecionadas = st.sidebar.multiselect(
    "🏛️ Organização",
    organizacoes_disponiveis,
    default=[]
)

# Filtro de Pilares
pilares_disponiveis = []
if organizacoes_selecionadas:
    for inst in organizacoes_selecionadas:
        pilares_disponiveis.extend(list(HIERARQUIA[inst].keys()))
    pilares_disponiveis = list(set(pilares_disponiveis))

pilares_selecionados = st.sidebar.multiselect(
    "📊 Pilares",
    pilares_disponiveis,
    default=[]
)

# Filtro de Dimensões
dimensoes_disponiveis = []
if organizacoes_selecionadas and pilares_selecionados:
    for inst in organizacoes_selecionadas:
        for pilar in pilares_selecionados:
            if pilar in HIERARQUIA[inst]:
                dimensoes_disponiveis.extend(HIERARQUIA[inst][pilar])
    dimensoes_disponiveis = list(set(dimensoes_disponiveis))
    
    if not dimensoes_disponiveis:
        st.sidebar.info("ℹ️ Não possui dimensão para a seleção atual")

dimensoes_selecionadas = st.sidebar.multiselect(
    "📋 Dimensões",
    dimensoes_disponiveis,
    default=[]
)

# Filtro de Anos
anos_selecionados = st.sidebar.multiselect(
    "📅 Anos",
    [2020, 2021, 2022, 2023, 2024, 2025],
    default=[2025]
)

# Filtro de Estados
estados_disponiveis = sorted([uf for regiao in REGIOES.values() for uf in regiao])
estados_selecionados = st.sidebar.multiselect(
    "🗺️ Estados",
    estados_disponiveis,
    default=["PI"]
)

# Filtro de Regiões
regioes_selecionadas = st.sidebar.multiselect(
    "🌎 Regiões",
    list(REGIOES.keys()),
    default=[]
)

# Abas principais
tab0, tab1, tab2 = st.tabs([
    "📊 Informações Gerais",
    "🎯 Pilares e Dimensões",
    "🔄 Comparação"
])

# ABA 0: GERAL - NOVA ABA COM 5 VISUALIZAÇÕES
with tab0:
    st.header("Análise Geral - Comparação das Instituições")
    
    if dados_excel:
        # ===== SELETOR DE MÉTRICA =====
        col1, col2 = st.columns([2, 1])
        with col1:
            metrica_selecionada = st.selectbox(
                "📊 Selecione a Métrica para Visualizar:",
                ["Posição", "Nota", "Delta"],
                key="metrica_selector"
            )
        
        st.markdown("---")
        
        # ===== GRÁFICO 1: Métrica Selecionada ao Longo dos Anos =====
        st.subheader(f"1. {metrica_selecionada} ao Longo dos Anos")

        try:
            chart_data_geral = []
            
            # ===== PROCESSAR CLP =====
            if 'CLP Geral' in dados_excel:
                df_clp = dados_excel['CLP Geral'].copy()
                
                if metrica_selecionada == "Posição":
                    pos_cols = [col for col in df_clp.columns if col.upper().startswith('POS')]
                    df_clp_melt = df_clp.melt(
                        id_vars=['UF'],
                        value_vars=pos_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_clp_melt['Ano'] = df_clp_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    
                elif metrica_selecionada == "Nota":
                    nota_cols = [col for col in df_clp.columns if col.upper().startswith('NOTA')]
                    df_clp_melt = df_clp.melt(
                        id_vars=['UF'],
                        value_vars=nota_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_clp_melt['Ano'] = df_clp_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    
                else:  # Delta
                    delta_cols = [col for col in df_clp.columns if col.upper().startswith('DELTA')]
                    df_clp_melt = df_clp.melt(
                        id_vars=['UF'],
                        value_vars=delta_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_clp_melt['Ano'] = df_clp_melt['Ano'].str.extract(r'(\d{4})').astype(int)

                df_clp_melt['Instituição'] = 'CLP'
                df_clp_melt['Valor'] = pd.to_numeric(df_clp_melt['Valor'], errors='coerce')
                
                # FILTRAR POR ESTADOS SELECIONADOS
                if estados_selecionados:
                    df_clp_filtrado = df_clp_melt[df_clp_melt['UF'].isin(estados_selecionados)]
                else:
                    df_clp_filtrado = df_clp_melt
                
                chart_data_geral.append(df_clp_filtrado)
            
            # ===== PROCESSAR IBID =====
            if 'IBID GERAL' in dados_excel:
                df_ibid = dados_excel['IBID GERAL'].copy()
                
                if metrica_selecionada == "Posição":
                    pos_cols = [col for col in df_ibid.columns if str(col).upper().startswith('POS')]
                    df_ibid_melt = df_ibid.melt(
                        id_vars=['UF'] if 'UF' in df_ibid.columns else [],
                        value_vars=pos_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_ibid_melt['Ano'] = df_ibid_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    
                elif metrica_selecionada == "Nota":
                    nota_cols = [col for col in df_ibid.columns if str(col).upper().startswith('NOTA')]
                    df_ibid_melt = df_ibid.melt(
                        id_vars=['UF'] if 'UF' in df_ibid.columns else [],
                        value_vars=nota_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_ibid_melt['Ano'] = df_ibid_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    
                else:  # Delta
                    delta_cols = [col for col in df_ibid.columns if str(col).upper().startswith('DELTA')]
                    df_ibid_melt = df_ibid.melt(
                        id_vars=['UF'] if 'UF' in df_ibid.columns else [],
                        value_vars=delta_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_ibid_melt['Ano'] = df_ibid_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    

                df_ibid_melt['Instituição'] = 'IBID'
                df_ibid_melt['Valor'] = pd.to_numeric(df_ibid_melt['Valor'], errors='coerce')
                
                # FILTRAR POR ESTADOS SELECIONADOS
                if estados_selecionados and 'UF' in df_ibid_melt.columns:
                    df_ibid_filtrado = df_ibid_melt[df_ibid_melt['UF'].isin(estados_selecionados)]
                else:
                    df_ibid_filtrado = df_ibid_melt
                
                chart_data_geral.append(df_ibid_filtrado)
            
            # ===== PROCESSAR FIEC =====
            if 'FIEC GERAL' in dados_excel:
                df_fiec = dados_excel['FIEC GERAL'].copy()
                
                if metrica_selecionada == "Posição":
                    pos_cols = [col for col in df_fiec.columns if str(col).upper().startswith('POS')]
                    df_fiec_melt = df_fiec.melt(
                        id_vars=['UF'],
                        value_vars=pos_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_fiec_melt['Ano'] = df_fiec_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    df_fiec_melt['Valor'] = df_fiec_melt['Valor'].astype(str).str.replace('°', '').str.replace('º', '').str.strip()
                    
                elif metrica_selecionada == "Nota":
                    nota_cols = [col for col in df_fiec.columns if str(col).lower().startswith('nota')]
                    df_fiec_melt = df_fiec.melt(
                        id_vars=['UF'],
                        value_vars=nota_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_fiec_melt['Ano'] = df_fiec_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    
                else:  # Delta
                    delta_cols = [col for col in df_fiec.columns if str(col).upper().startswith('DELTA')]
                    df_fiec_melt = df_fiec.melt(
                        id_vars=['UF'],
                        value_vars=delta_cols,
                        var_name='Ano',
                        value_name='Valor'
                    )
                    df_fiec_melt['Ano'] = df_fiec_melt['Ano'].str.extract(r'(\d{4})').astype(int)

                df_fiec_melt['Instituição'] = 'FIEC'
                df_fiec_melt['Valor'] = pd.to_numeric(df_fiec_melt['Valor'], errors='coerce')
                
                # FILTRAR POR ESTADOS SELECIONADOS
                if estados_selecionados:
                    df_fiec_filtrado = df_fiec_melt[df_fiec_melt['UF'].isin(estados_selecionados)]
                else:
                    df_fiec_filtrado = df_fiec_melt
                
                chart_data_geral.append(df_fiec_filtrado)
            
            # ===== CRIAR GRÁFICO =====
            if estados_selecionados:
                st.info(f"📍 Exibindo dados para: {', '.join(estados_selecionados)}")
            else:
                st.warning("⚠️ Nenhum estado selecionado. Exibindo todos os estados.")

            if chart_data_geral:
                df_chart = pd.concat(chart_data_geral, ignore_index=True)
                df_chart = df_chart.dropna(subset=['Valor'])
                
                if not df_chart.empty:
                    scale_config = alt.Scale(reverse=True) if metrica_selecionada == "Posição" else alt.Scale()
                    
                    # Definir formato do tooltip baseado na métrica
                    if metrica_selecionada == "Posição":
                        tooltip_format = '.0f'  # Sem casas decimais para posição
                    else:
                        tooltip_format = '.2f'  # 2 casas decimais para Nota e Delta
                    
                    # Criar identificador único: Instituição + UF
                    if 'UF' in df_chart.columns:
                        df_chart['Label'] = df_chart['Instituição'] + ' - ' + df_chart['UF']
                        
                        chart = alt.Chart(df_chart).mark_line(point=True, size=2).encode(
                            x=alt.X('Ano:O', title='Ano', axis=alt.Axis(labelAngle=0)),
                            y=alt.Y('Valor:Q', title=metrica_selecionada, scale=scale_config),
                            color=alt.Color('Label:N', legend=alt.Legend(title="Estado/Instituição")),
                            tooltip=['Ano:O', 'Instituição:N', 'UF:N', alt.Tooltip('Valor:Q', format=tooltip_format)]
                        ).properties(
                            title=f'Evolução da {metrica_selecionada} - Estados Selecionados',
                            height=450
                        ).interactive()
                    else:
                        chart = alt.Chart(df_chart).mark_line(point=True, size=3).encode(
                            x=alt.X('Ano:O', title='Ano', axis=alt.Axis(labelAngle=0)),
                            y=alt.Y('Valor:Q', title=metrica_selecionada, scale=scale_config),
                            color=alt.Color('Instituição:N', 
                                        scale=alt.Scale(domain=['CLP', 'IBID', 'FIEC'],
                                                        range=['#3b82f6', '#10b981', '#f59e0b'])),
                            tooltip=['Ano:O', 'Instituição:N', alt.Tooltip('Valor:Q', format=tooltip_format)]
                        ).properties(
                            title=f'Evolução da {metrica_selecionada}',
                            height=450
                        ).interactive()
                    
                    st.altair_chart(chart, use_container_width=True)
                    
                    # ===== ESTATÍSTICAS RESUMIDAS =====
                    # Calcular média por Ano e Instituição para os estados filtrados
                    df_chart_media = df_chart.groupby(['Ano', 'Instituição'])['Valor'].mean().reset_index()
                    
                    col1, col2, col3 = st.columns(3)
                    
                    for idx, inst in enumerate(['CLP', 'IBID', 'FIEC']):
                        df_inst = df_chart_media[df_chart_media['Instituição'] == inst]
                        if not df_inst.empty:
                            with [col1, col2, col3][idx]:
                                ultimo_valor = df_inst.iloc[-1]['Valor']
                                primeiro_valor = df_inst.iloc[0]['Valor']
                                variacao = ultimo_valor - primeiro_valor
                                
                                # Formatar valor baseado na métrica
                                if metrica_selecionada == "Posição":
                                    valor_formatado = f"{ultimo_valor:.0f}"
                                    delta_formatado = f"{variacao:+.0f}"
                                else:
                                    valor_formatado = f"{ultimo_valor:.2f}"
                                    delta_formatado = f"{variacao:+.2f}"
                                
                                st.metric(
                                    label=f"{inst} - {metrica_selecionada}",
                                    value=valor_formatado,
                                    delta=delta_formatado,
                                    delta_color="inverse" if metrica_selecionada == "Posição" else "normal"
                                )
                else:
                    st.info("Dados insuficientes para gerar o gráfico.")
            else:
                st.info("Nenhum dado disponível para a métrica selecionada.")
                
        except Exception as e:
            st.error(f"Erro ao gerar gráfico: {e}")
            import traceback
            st.code(traceback.format_exc())
        # ===== NOVO SUBTÓPICO 1.1: GRÁFICOS DE COLUNAS AGRUPADAS POR MÉTRICA =====
        st.markdown("---")
        st.subheader("1.1. Comparação de Médias por Métrica")
        
        try:
            # Preparar dados para todas as métricas
            all_metrics_data = []
            
            for metrica in ["Posição", "Nota", "Delta"]:
                chart_data_temp = []
                
                # ===== PROCESSAR CLP =====
                if 'CLP Geral' in dados_excel:
                    df_clp = dados_excel['CLP Geral'].copy()
                    
                    if metrica == "Posição":
                        pos_cols = [col for col in df_clp.columns if col.upper().startswith('POS')]
                        df_clp_melt = df_clp.melt(id_vars=['UF'], value_vars=pos_cols, var_name='Ano', value_name='Valor')
                        df_clp_melt['Ano'] = df_clp_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    elif metrica == "Nota":
                        nota_cols = [col for col in df_clp.columns if col.upper().startswith('NOTA')]
                        df_clp_melt = df_clp.melt(id_vars=['UF'], value_vars=nota_cols, var_name='Ano', value_name='Valor')
                        df_clp_melt['Ano'] = df_clp_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    else:  # Delta
                        delta_cols = [col for col in df_clp.columns if col.upper().startswith('DELTA')]
                        df_clp_melt = df_clp.melt(id_vars=['UF'], value_vars=delta_cols, var_name='Ano', value_name='Valor')
                        df_clp_melt['Ano'] = df_clp_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    
                    df_clp_melt['Instituição'] = 'CLP'
                    df_clp_melt['Valor'] = pd.to_numeric(df_clp_melt['Valor'], errors='coerce')
                    
                    if estados_selecionados:
                        df_clp_melt = df_clp_melt[df_clp_melt['UF'].isin(estados_selecionados)]
                    
                    chart_data_temp.append(df_clp_melt)
                
                # ===== PROCESSAR IBID =====
                if 'IBID GERAL' in dados_excel:
                    df_ibid = dados_excel['IBID GERAL'].copy()
                    
                    if metrica == "Posição":
                        pos_cols = [col for col in df_ibid.columns if str(col).upper().startswith('POS')]
                        df_ibid_melt = df_ibid.melt(id_vars=['UF'] if 'UF' in df_ibid.columns else [], 
                                                     value_vars=pos_cols, var_name='Ano', value_name='Valor')
                        df_ibid_melt['Ano'] = df_ibid_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    elif metrica == "Nota":
                        nota_cols = [col for col in df_ibid.columns if str(col).upper().startswith('NOTA')]
                        df_ibid_melt = df_ibid.melt(id_vars=['UF'] if 'UF' in df_ibid.columns else [], 
                                                     value_vars=nota_cols, var_name='Ano', value_name='Valor')
                        df_ibid_melt['Ano'] = df_ibid_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    else:  # Delta
                        delta_cols = [col for col in df_ibid.columns if str(col).upper().startswith('DELTA')]
                        df_ibid_melt = df_ibid.melt(id_vars=['UF'] if 'UF' in df_ibid.columns else [], 
                                                     value_vars=delta_cols, var_name='Ano', value_name='Valor')
                        df_ibid_melt['Ano'] = df_ibid_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    
                    df_ibid_melt['Instituição'] = 'IBID'
                    df_ibid_melt['Valor'] = pd.to_numeric(df_ibid_melt['Valor'], errors='coerce')
                    
                    if estados_selecionados and 'UF' in df_ibid_melt.columns:
                        df_ibid_melt = df_ibid_melt[df_ibid_melt['UF'].isin(estados_selecionados)]
                    
                    chart_data_temp.append(df_ibid_melt)
                
                # ===== PROCESSAR FIEC =====
                if 'FIEC GERAL' in dados_excel:
                    df_fiec = dados_excel['FIEC GERAL'].copy()
                    
                    if metrica == "Posição":
                        pos_cols = [col for col in df_fiec.columns if str(col).upper().startswith('POS')]
                        df_fiec_melt = df_fiec.melt(id_vars=['UF'], value_vars=pos_cols, var_name='Ano', value_name='Valor')
                        df_fiec_melt['Ano'] = df_fiec_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                        df_fiec_melt['Valor'] = df_fiec_melt['Valor'].astype(str).str.replace('°', '').str.replace('º', '').str.strip()
                    elif metrica == "Nota":
                        nota_cols = [col for col in df_fiec.columns if str(col).lower().startswith('nota')]
                        df_fiec_melt = df_fiec.melt(id_vars=['UF'], value_vars=nota_cols, var_name='Ano', value_name='Valor')
                        df_fiec_melt['Ano'] = df_fiec_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    else:  # Delta
                        delta_cols = [col for col in df_fiec.columns if str(col).upper().startswith('DELTA')]
                        df_fiec_melt = df_fiec.melt(id_vars=['UF'], value_vars=delta_cols, var_name='Ano', value_name='Valor')
                        df_fiec_melt['Ano'] = df_fiec_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                    
                    df_fiec_melt['Instituição'] = 'FIEC'
                    df_fiec_melt['Valor'] = pd.to_numeric(df_fiec_melt['Valor'], errors='coerce')
                    
                    if estados_selecionados:
                        df_fiec_melt = df_fiec_melt[df_fiec_melt['UF'].isin(estados_selecionados)]
                    
                    chart_data_temp.append(df_fiec_melt)
                
                # Combinar dados e calcular média
                if chart_data_temp:
                    df_combined = pd.concat(chart_data_temp, ignore_index=True)
                    df_combined = df_combined.dropna(subset=['Valor'])

                    # st.dataframe(df_combined, use_container_width=True)
                    
                    # Calcular média por instituição (todos os anos)
                    df_media = df_combined.groupby('Instituição')['Valor'].mean().reset_index()
                    df_media['Métrica'] = metrica
                    
                    all_metrics_data.append(df_media)
            
            # Criar gráficos de colunas agrupadas
            if all_metrics_data:
                df_all_metrics = pd.concat(all_metrics_data, ignore_index=True)
                
                # Criar 3 colunas para os 3 gráficos
                col1, col2, col3 = st.columns(3)
                
                # Gráfico 1: Posição
                with col1:
                    df_posicao = df_all_metrics[df_all_metrics['Métrica'] == 'Posição']
                    if not df_posicao.empty:
                        chart_posicao = alt.Chart(df_posicao).mark_bar(size=40).encode(
                            x=alt.X('Instituição:N', title='Instituição', axis=alt.Axis(labelAngle=0)),
                            y=alt.Y('Valor:Q', title='Média de Posição', scale=alt.Scale(reverse=True)),
                            color=alt.Color('Instituição:N',
                                          scale=alt.Scale(domain=['CLP', 'IBID', 'FIEC'],
                                                        range=['#3b82f6', '#10b981', '#f59e0b']),
                                          legend=None),
                            tooltip=['Instituição:N', alt.Tooltip('Valor:Q', format='.2f', title='Média')]
                        ).properties(
                            title='Média de Posição',
                            height=350
                        )
                        st.altair_chart(chart_posicao, use_container_width=True)
                
                # Gráfico 2: Nota
                with col2:
                    df_nota = df_all_metrics[df_all_metrics['Métrica'] == 'Nota']
                    if not df_nota.empty:
                        chart_nota = alt.Chart(df_nota).mark_bar(size=40).encode(
                            x=alt.X('Instituição:N', title='Instituição', axis=alt.Axis(labelAngle=0)),
                            y=alt.Y('Valor:Q', title='Média de Nota'),
                            color=alt.Color('Instituição:N',
                                          scale=alt.Scale(domain=['CLP', 'IBID', 'FIEC'],
                                                        range=['#3b82f6', '#10b981', '#f59e0b']),
                                          legend=None),
                            tooltip=['Instituição:N', alt.Tooltip('Valor:Q', format='.2f', title='Média')]
                        ).properties(
                            title='Média de Nota',
                            height=350
                        )
                        st.altair_chart(chart_nota, use_container_width=True)
                
                # Gráfico 3: Delta
                with col3:
                    df_delta = df_all_metrics[df_all_metrics['Métrica'] == 'Delta']
                    if not df_delta.empty:
                        chart_delta = alt.Chart(df_delta).mark_bar(size=40).encode(
                            x=alt.X('Instituição:N', title='Instituição', axis=alt.Axis(labelAngle=0)),
                            y=alt.Y('Valor:Q', title='Média de Delta'),
                            color=alt.Color('Instituição:N',
                                          scale=alt.Scale(domain=['CLP', 'IBID', 'FIEC'],
                                                        range=['#3b82f6', '#10b981', '#f59e0b']),
                                          legend=None),
                            tooltip=['Instituição:N', alt.Tooltip('Valor:Q', format='.2f', title='Média')]
                        ).properties(
                            title='Média de Delta',
                            height=350
                        )
                        st.altair_chart(chart_delta, use_container_width=True)
                
                # Tabela resumo com todas as médias
                st.markdown("---")
                st.subheader("📋 Tabela Resumo das Médias")
                
                # Pivotar para melhor visualização
                df_pivot = df_all_metrics.pivot(index='Instituição', columns='Métrica', values='Valor')
                df_pivot = df_pivot.round(2)
                
                # Reordenar colunas
                df_pivot = df_pivot[['Posição', 'Nota', 'Delta']]
                
                st.dataframe(df_pivot, use_container_width=True)
                
            else:
                st.info("Dados insuficientes para gerar os gráficos de comparação.")
                
        except Exception as e:
            st.error(f"Erro ao gerar gráficos de comparação: {e}")
            import traceback
            st.code(traceback.format_exc())

        # ===== GRÁFICO 2: Posição Regional ao Longo dos Anos =====
        st.subheader("2. Posição Regional ao Longo dos Anos")
        
        try:
            if 'CLP Geral' in dados_excel:
                df_clp_geral = dados_excel['CLP Geral']
                regioes = sorted(df_clp_geral['REGIÕES'].unique())
                regiao_selecionada = st.selectbox("Selecione uma Região", regioes, key="regiao_select_geral")
                
                # Filtrar dados da região
                df_regiao = df_clp_geral[df_clp_geral['REGIÕES'] == regiao_selecionada]
                
                if not df_regiao.empty:
                    # Preparar dados de posição para a região
                    clp_pos_cols = [col for col in df_clp_geral.columns if col.startswith('pos')]
                    clp_anos = sorted([int(col.split()[-1]) for col in clp_pos_cols])
                    
                    chart_data_regional = []
                    
                    for _, row in df_regiao.iterrows():
                        for ano, pos in zip(clp_anos, row[clp_pos_cols].values):
                            chart_data_regional.append({
                                'Ano': ano,
                                'Posição': pos,
                                'Estado': row['ESTADOS'],
                                'Instituição': 'CLP'
                            })
                    
                    df_chart_regional = pd.DataFrame(chart_data_regional)
                    df_chart_regional['Posição'] = pd.to_numeric(df_chart_regional['Posição'], errors='coerce')
                    
                    if not df_chart_regional.empty:
                        chart_regional = alt.Chart(df_chart_regional).mark_line(point=True).encode(
                            x=alt.X('Ano:O', title='Ano'),
                            y=alt.Y('Posição:Q', title='Posição', scale=alt.Scale(reverse=True)),
                            color='Estado:N',
                            tooltip=['Ano', 'Posição', 'Estado']
                        ).properties(
                            title=f'Evolução da Posição Regional - {regiao_selecionada} (CLP)',
                            height=400
                        ).interactive()
                        
                        st.altair_chart(chart_regional, use_container_width=True)
                    else:
                        st.info("Dados insuficientes para gerar o gráfico de posição regional.")
                else:
                    st.info("Nenhum dado disponível para a região selecionada.")
            else:
                st.info("Dados de CLP Geral não disponíveis.")
        except Exception as e:
            st.error(f"Erro ao gerar gráfico 2: {e}")

        st.subheader("3. Variação Delta (Mudança de Posição)")

        try:
            dfs_list = []
            
            # IBID
            if 'IBID GERAL' in dados_excel:
                df_ibid = dados_excel['IBID GERAL'].copy()
                delta_cols = [col for col in df_ibid.columns if str(col).upper().startswith('DELTA')]
                df_ibid_melt = df_ibid.melt(
                    id_vars=['UF'] if 'UF' in df_ibid.columns else [],
                    value_vars=delta_cols,
                    var_name='Ano',
                    value_name='Delta'
                )
                df_ibid_melt['Ano'] = df_ibid_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                df_ibid_melt['Instituição'] = 'IBID'
                df_ibid_melt['Delta'] = pd.to_numeric(df_ibid_melt['Delta'], errors='coerce').fillna(0)
                dfs_list.append(df_ibid_melt)
            
            # CLP
            if 'CLP Geral' in dados_excel:
                df_clp_geral = dados_excel['CLP Geral']
                delta_cols = [col for col in df_clp_geral.columns if col.startswith('delta')]
                df_clp_melt = df_clp_geral.melt(
                    id_vars=['UF'],
                    value_vars=delta_cols,
                    var_name='Ano',
                    value_name='Delta'
                )
                df_clp_melt['Ano'] = df_clp_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                df_clp_melt['Instituição'] = 'CLP'
                df_clp_melt['Delta'] = pd.to_numeric(df_clp_melt['Delta'], errors='coerce').fillna(0)
                dfs_list.append(df_clp_melt)
            
            # FIEC
            if 'FIEC GERAL' in dados_excel:
                df_fiec = dados_excel['FIEC GERAL'].copy()
                delta_cols = [col for col in df_fiec.columns if str(col).upper().startswith('DELTA')]
                df_fiec_melt = df_fiec.melt(
                    id_vars=['UF'],
                    value_vars=delta_cols,
                    var_name='Ano',
                    value_name='Delta'
                )
                df_fiec_melt['Ano'] = df_fiec_melt['Ano'].str.extract(r'(\d{4})').astype(int)
                df_fiec_melt['Instituição'] = 'FIEC'
                df_fiec_melt['Delta'] = pd.to_numeric(df_fiec_melt['Delta'], errors='coerce').fillna(0)
                dfs_list.append(df_fiec_melt)
            
            # CONCATENAR
            if dfs_list:
                df_chart_delta = pd.concat(dfs_list, ignore_index=True)
                
                if len(estados_selecionados) == 1:
                    df_chart_delta = df_chart_delta[
                        (df_chart_delta['UF'].isin(estados_selecionados)) &
                        (df_chart_delta['Instituição'].isin(organizacoes_selecionadas))
                    ]

                    df_chart_delta = df_chart_delta.dropna(subset=['Delta'])
                
                    if not df_chart_delta.empty:
                        fig = px.bar(
                            df_chart_delta,
                            x='Ano',
                            y='Delta',
                            color='Instituição',
                            title=f'Variação Delta da Posição - {estados_selecionados[0]}',
                            labels={'Delta': 'Variação de Posição', 'Ano': 'Ano'},
                            color_discrete_map={
                                'CLP': '#3b82f6',
                                'IBID': '#10b981',
                                'FIEC': '#f59e0b'
                            },
                            barmode='group',
                            text='Delta',
                            hover_data={
                                'Delta': ':.2f',
                                'Instituição': True,
                                'Ano': True,
                                'UF': True
                            }
                        )
                        
                        fig.update_traces(textposition='outside', texttemplate='%{text:.1f}')
                        
                        fig.update_layout(
                            height=500,
                            yaxis=dict(
                                title="Delta",
                                range=[df_chart_delta['Delta'].max() * -1.15, df_chart_delta['Delta'].max() * 1.15] 
                            ),
                            xaxis_tickangle=0,
                            showlegend=True,
                            yaxis_title="Variação de Posição",
                            xaxis_title="Ano"
                        )
                        
                        # Linha no zero
                        fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
                        
                        fig.update_xaxes(type='category')
                        
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("Dados insuficientes para gerar o gráfico de variação delta.")

                elif len(estados_selecionados) > 1:
                    st.warning("⚠️ Selecione um estado por vez.")
                else:
                    st.warning("⚠️ Nenhum estado selecionado. Selecione algum estado.")
            else:
                st.info("Dados não disponíveis.")
                
        except Exception as e:
            st.error(f"Erro ao gerar gráfico 3: {e}")
        
        # ===== GRÁFICO 5: Tabela Geral =====
        st.subheader("4. Tabela Geral de Indicadores")
        
        try:
            if 'Geral' in dados_excel:
                df_geral = dados_excel['Geral']
                if not df_geral.empty:
                    st.dataframe(df_geral, use_container_width=True)
                else:
                    st.info("Nenhum dado disponível para a tabela geral.")
            else:
                st.info("Dados Geral não disponíveis.")
        except Exception as e:
            st.error(f"Erro ao exibir tabela geral: {e}")

# ABA 2: PILARES E DIMENSÕES
with tab1:
    st.header("Pilares e Dimensões")
    
    if dados_excel:
        try:
            if 'IBID_PILARES_UF' in dados_excel:
                df_ibid_pilar = dados_excel['IBID_PILARES_UF'].copy()
                df_ibid_pilar['Organização'] = 'IBID'
                df_ibid_pilar = df_ibid_pilar.drop('Pos.', axis=1)


            # Processar CLP Pilar
            if 'CLP Pilar' in dados_excel:
                df_clp_pilar = dados_excel['CLP Pilar'].copy()
                # Renomear SIGLA ESTADO para UF
                if 'SIGLA ESTADO' in df_clp_pilar.columns:
                    df_clp_pilar.rename(columns={'SIGLA ESTADO': 'UF'}, inplace=True)
                if 'INSTITUIÇÃO' in df_clp_pilar.columns:
                    df_clp_pilar.rename(columns={'INSTITUIÇÃO': 'Organização'}, inplace=True)
                
                # Identificar colunas de anos
                ano_cols_clp = [col for col in df_clp_pilar.columns if str(col).isdigit()]

                # Melt da tabela CLP
                df_clp_melt = df_clp_pilar.melt(
                    id_vars=['Organização', 'SIGLA', 'PILAR', 'ESTADOS', 'REGIÕES', 'UF', 'TIPO'],
                    value_vars=ano_cols_clp,
                    var_name='Ano_Nota',
                    value_name='Nota_Valor'
                )
                
                # Adicionar identificador
                df_clp_melt['ANO'] = df_clp_melt['Ano_Nota'].astype(int)
                df_clp_melt['Nota'] = pd.to_numeric(df_clp_melt['Nota_Valor'], errors='coerce')
                df_clp_melt = df_clp_melt.drop(columns=['Ano_Nota', 'Nota_Valor'])

                df_final = pd.concat([df_ibid_pilar, df_clp_melt], ignore_index=True)

            # Unir as tabelas
            if not df_final.empty:
                # ===== VISUALIZAÇÃO 1: Comparação de Notas por Pilar =====
                st.subheader("1. Comparação de Notas por Pilar e Organização")
                # Filtrar dados
                df_pilar_filtrado = df_final[
                    (df_final['PILAR'].isin(pilares_selecionados)) &
                    (df_final['ANO'].isin(anos_selecionados)) &
                    (
                        df_final['TIPO'].isna() |
                        (df_final['TIPO'] == 'Dados Normalizados')
                    )
                ]

                if not df_pilar_filtrado.empty:
                    # Criar identificador único: Instituição + Pilar
                    df_pilar_filtrado['Inst_Pilar'] = df_pilar_filtrado['Organização'] + ' - ' + df_pilar_filtrado['PILAR']
                    
                    # Ordenar por nota (maior para menor)
                    df_pilar_filtrado = df_pilar_filtrado.sort_values(by='Nota', ascending=False)

                    # Gráfico de colunas agrupadas
                    fig_pilar = px.bar(
                        df_pilar_filtrado,
                        x='UF',
                        y='Nota',
                        color='Inst_Pilar', 
                        title=f'Comparação de Pilares - {anos_selecionados[0]}',
                        labels={'Nota': 'Nota', 'UF': 'Estado'},
                        barmode='group',
                        text='Nota',
                        hover_data={
                            'Nota': ':.2f',
                            'Organização': True,
                            'PILAR': True,
                            'UF': True,
                            'Inst_Pilar': False 
                        }
                    )
                    
                    fig_pilar.update_traces(
                        textposition='outside',
                        texttemplate='%{text:.1f}'
                    )
                    
                    fig_pilar.update_layout(
                        height=500,
                        yaxis=dict(
                            title="Nota",
                            range=[0, df_pilar_filtrado['Nota'].max() * 1.15] 
                        ),
                        xaxis_tickangle=-0,
                        xaxis_title="Estado",
                        showlegend=True,
                        legend=dict(
                            title="Instituição - Pilar",
                            orientation="v",
                            yanchor="top",
                            y=1,
                            xanchor="left",
                            x=1.02
                        )
                    )
                    
                    st.plotly_chart(fig_pilar, use_container_width=True)
                    
                    # Estatísticas
                    st.markdown("---")
                    st.markdown("**📊 Estatísticas do Pilar**")
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        maior_nota = df_pilar_filtrado.loc[df_pilar_filtrado['Nota'].idxmax()]
                        st.success(f"🏆 **Maior Nota**  \n{maior_nota['UF']} ({maior_nota['Inst_Pilar']})  \nNota: {maior_nota['Nota']:.2f}")
                    
                    with col2:
                        menor_nota = df_pilar_filtrado.loc[df_pilar_filtrado['Nota'].idxmin()]
                        st.error(f"📉 **Menor Nota**  \n{menor_nota['UF']} ({menor_nota['Inst_Pilar']})  \nNota: {menor_nota['Nota']:.2f}")
                    
                    with col3:
                        pi_row = df_pilar_filtrado.loc[df_pilar_filtrado['UF'] == 'PI'].iloc[0]
                        st.info(f"📊 **Nota do Piauí**  \n{pi_row['UF']} ({pi_row['Inst_Pilar']})  \nNota: {pi_row['Nota']:.2f}")

                    
                    # Comparação por Organização
                    st.markdown("---")
                    st.markdown("**🏢 Desempenho por Organização**")
                    
                    cols_inst = st.columns(len(df_pilar_filtrado['Inst_Pilar'].unique()))
                    
                    for idx, inst in enumerate(sorted(df_pilar_filtrado['Inst_Pilar'].unique())):
                        with cols_inst[idx]:
                            st.markdown(f"**{inst}**")
                            df_inst = df_pilar_filtrado[df_pilar_filtrado['Inst_Pilar'] == inst]
                            
                            nota_media = df_inst['Nota'].mean()
                            num_estados = len(df_inst)
                            
                            st.metric("Nota Média", f"{nota_media:.2f}")
                            st.write(f"Estados: {num_estados}")
                    
                    # Tabela detalhada
                    with st.expander("📋 Ver tabela completa"):
                        df_tabela = df_pilar_filtrado[['UF', 'Organização', 'Inst_Pilar', 'Nota']].copy()
                        df_tabela['Nota'] = df_tabela['Nota'].round(2)
                        df_tabela = df_tabela.sort_values('Nota', ascending=False)
                        st.dataframe(df_tabela, use_container_width=True, hide_index=True)
                
                else:
                    st.warning("⚠️ Selecione a organização e indicador no filtro lateral.")
                
                # ===== VISUALIZAÇÃO 3: Ranking Geral dos Pilares =====
                st.markdown("---")
                st.subheader("2. Ranking Geral de Pilares por Estado")
                
                df_estado = df_final[
                    (df_final['UF'].isin(estados_selecionados)) &
                    (df_final['ANO'].isin(anos_selecionados)) & 
                    (
                        df_final['TIPO'].isna() |
                        (df_final['TIPO'] == 'Dados Normalizados')                        
                    )
                ]

                if len(estados_selecionados) > 1:
                    st.warning("⚠️ Mais de um estado selecionado. Será mostrado apenas o primeiro: " + estados_selecionados[0])

                df_estado = df_final[
                    (df_final['UF'] == estados_selecionados[0]) &
                    (df_final['ANO'].isin(anos_selecionados)) & 
                    (
                        df_final['TIPO'].isna() |
                        (df_final['TIPO'] == 'Dados Normalizados')                        
                    )
                ].copy()

                if not df_estado.empty:
                    # Agrupar para evitar duplicatas (média se houver múltiplos valores)
                    df_estado_grouped = df_estado.groupby(['PILAR', 'Organização'])['Nota'].mean().reset_index()
                    
                    # Ordenar por nota (descendente)
                    df_estado_grouped = df_estado_grouped.sort_values('Nota', ascending=False)
                    
                    fig_ranking = px.bar(
                        df_estado_grouped,
                        x='PILAR',
                        y='Nota',
                        color='Organização',
                        title=f'Ranking de Pilares - {estados_selecionados[0]} ({anos_selecionados[0]})',
                        labels={'Nota': 'Nota', 'PILAR': 'Pilar'},
                        color_discrete_map={'CLP': '#3b82f6', 'IBID': '#10b981'},
                        barmode='group',
                        text='Nota'
                    )
                    
                    fig_ranking.update_traces(
                        textposition='outside', 
                        texttemplate='%{text:.1f}'
                    )
                    
                    fig_ranking.update_layout(
                        height=500,
                        yaxis=dict(
                            title='Nota',
                            range=[0, df_estado_grouped['Nota'].max() * 1.20]  # 20% extra para os rótulos
                        ),
                        xaxis_tickangle=-45,
                        xaxis_title="Pilar",
                        showlegend=True
                    )
                    
                    st.plotly_chart(fig_ranking, use_container_width=True)
                else:
                    st.warning("⚠️ Nenhum dado disponível para o estado selecionado.")
            
            else:
                st.info("📁 Nenhuma das tabelas necessárias foi encontrada no arquivo Excel.")
        
        except Exception as e:
            st.error(f"Erro ao processar dados de pilares: {e}")
            import traceback
            st.code(traceback.format_exc())
    
    else:
        st.info("📁 Faça upload do arquivo Excel para visualizar os dados dos pilares")
# ABA 3: COMPARAÇÃO
with tab2:
    st.header("Comparação entre Instituições")

    if 'Comparacao_indicadores_tres' in dados_excel:
        df_comp_ind = dados_excel['Comparacao_indicadores_tres'].copy()

        pos_cols = [col for col in df_comp_ind.columns if str(col).startswith('pos ')]
        nota_cols = [col for col in df_comp_ind.columns if str(col).startswith('nota ')]
        delta_cols = [col for col in df_comp_ind.columns if str(col).startswith('delta ')]
        
        df_pos_melt = df_comp_ind.melt(
            id_vars=['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Fonte', 'Descrição'],
            value_vars=pos_cols,
            var_name='Ano_pos',
            value_name='Posição'
        )
        df_pos_melt['Ano'] = df_pos_melt['Ano_pos'].str.extract(r'(\d{4})').astype(int)
        
        df_nota_melt = df_comp_ind.melt(
            id_vars=['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Fonte', 'Descrição'],
            value_vars=nota_cols,
            var_name='Ano_nota',
            value_name='Nota'
        )
        df_nota_melt['Ano'] = df_nota_melt['Ano_nota'].str.extract(r'(\d{4})').astype(int)

        df_delta_melt = df_comp_ind.melt(
            id_vars=['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Fonte', 'Descrição'],
            value_vars=delta_cols,
            var_name="Ano_delta",
            value_name="Delta"
        )
        df_delta_melt['Ano'] = df_delta_melt['Ano_delta'].str.extract(r'(\d{4})').astype(int)

        df_combined_ind = pd.merge(
            df_pos_melt[['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Fonte', 'Descrição', 'Ano', 'Posição']],
            df_delta_melt[['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Fonte', 'Descrição', 'Ano', 'Delta']],
            on=['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Ano'],
            how='inner'
        )
        df_combined_ind = pd.merge(
            df_combined_ind[['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Ano', 'Posição', 'Delta']],
            df_nota_melt[['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Ano', 'Nota']],
            on=['Tema Principal', 'UF', 'Organização', 'Nome do Indicador', 'Ano'],
            how='inner'
        )
        
        df_combined_ind['Posição'] = pd.to_numeric(df_combined_ind['Posição'], errors='coerce').fillna(0)
        df_combined_ind['Delta'] = pd.to_numeric(df_combined_ind['Delta'], errors='coerce').fillna(0)
        df_combined_ind['Nota'] = pd.to_numeric(df_combined_ind['Nota'], errors='coerce').fillna(0)

        col1, col2, col3 = st.columns(3)
        
        with col1:
            df_fiec = df_comp_ind[df_comp_ind['Organização'] == 'FIEC']
            count_fiec = len(df_fiec['Nome do Indicador'].unique())
            st.metric(
                label="🏭 FIEC",
                value=f"{count_fiec} indicadores",
                delta=None
            )
        
        with col2:
            df_clp = df_comp_ind[df_comp_ind['Organização'] == 'CLP']
            count_clp = len(df_clp['Nome do Indicador'].unique())
            st.metric(
                label="📊 CLP",
                value=f"{count_clp} indicadores",
                delta=None
            )
        
        with col3:
            df_ibid = df_comp_ind[df_comp_ind['Organização'] == 'IBID']
            count_ibid = len(df_ibid['Nome do Indicador'].unique())
            st.metric(
                label="📈 IBID",
                value=f"{count_ibid} indicadores",
                delta=None
            )
    else:
        st.info("Planilha 'Comparacao_indicadores_tres' não encontrada no arquivo Excel.")
    st.markdown("---")

    st.markdown("## 🔎 Filtros")

    colA, colB, colC = st.columns(3)

    with colA:
        temas_disponiveis = sorted(df_combined_ind['Tema Principal'].unique())
        tema_global = st.selectbox(
            "📚 Tema Principal",
            temas_disponiveis,
            key="filtro_global_tema"
        )

    with colB:
        indicadores_disponiveis = sorted(df_combined_ind[df_combined_ind['Tema Principal'] == tema_global]['Nome do Indicador'].unique())
        indicador_global = st.selectbox(
            "📋 Indicador",
            indicadores_disponiveis,
            key="filtro_global_indicador"
        )

    with colC:
        anos_disponiveis = sorted(df_combined_ind['Ano'].unique())
        ano_global = st.selectbox(
            "📅 Ano",
            anos_disponiveis,
            key="filtro_global_ano"
        )

    st.markdown("---")


    try:
        if not df_combined_ind.empty:
            st.subheader("1. Nota e Posição por Tema e Estado")
            
            df_filtrado_tema = df_combined_ind[
                (df_combined_ind['Tema Principal'] == tema_global) &
                (df_combined_ind['UF'].isin(estados_selecionados))
            ]
            
            if "Nota" not in df_filtrado_tema.columns:
                st.error("A coluna 'Nota' não existe no DataFrame filtrado!")
                st.stop()
            
            indicadores_no_tema = df_filtrado_tema['Nome do Indicador'].unique()
            num_indicadores = len(indicadores_no_tema)
            
            with st.expander(f"ℹ️ {num_indicadores} Indicador(es) neste tema"):
                for idx, ind in enumerate(indicadores_no_tema, 1):
                    st.write(f"{idx}. {ind}")
            
            df_filtrado_tema = df_filtrado_tema.copy()
            df_filtrado_tema['Org_Indicador'] = df_filtrado_tema['Organização'] + ' - ' + df_filtrado_tema['Nome do Indicador']
            
            color_map_base = {
                'CLP': '#3b82f6', 
                'IBID': '#10b981',  
                'FIEC': '#f59e0b'  
            }
            
            color_map = {}
            for org in df_filtrado_tema['Organização'].unique():
                indicadores_org = df_filtrado_tema[df_filtrado_tema['Organização'] == org]['Nome do Indicador'].unique()
                base_color = color_map_base.get(org, '#888888')
                
                for idx, ind in enumerate(indicadores_org):
                    key = f"{org} - {ind}"
                    color_map[key] = base_color
            
            fig = px.bar(
                df_filtrado_tema,
                x='Ano',
                y='Nota',
                color='Org_Indicador',
                title=f'Nota por Tema: {tema_global}',
                labels={'Nota': 'Nota', 'Ano': 'Ano', 'Org_Indicador': 'Organização - Indicador'},
                color_discrete_map=color_map,
                barmode='group',
                text='Nota',
                hover_data={
                    'Nota': ':.2f',
                    'Posição': ':.0f',
                    'Organização': True,
                    'Nome do Indicador': True,
                    'Ano': True,
                    'UF': True,
                    'Org_Indicador': False 
                }
            )
            
            fig.update_traces(textposition='outside', texttemplate='%{text:.1f}')
            
            fig.update_layout(
                height=600,
                xaxis_tickangle=0,
                showlegend=True,
                legend=dict(
                    title="Organização - Indicador",
                    orientation="v", 
                    yanchor="top",
                    y=1,
                    xanchor="left",
                    x=1.02
                ),
                yaxis_title="Nota",
                xaxis_title="Ano",
                yaxis=dict(
                    range=[0, df_filtrado_tema['Nota'].max() * 1.15]
                )
            )
            
            fig.update_xaxes(type='category')
            
            st.plotly_chart(fig, use_container_width=True)
            
            st.markdown("---")
            st.markdown("**📊 Estatísticas por Organização no Tema**")
            
            cols = st.columns(len(df_filtrado_tema['Organização'].unique()))
            
            for idx, org in enumerate(sorted(df_filtrado_tema['Organização'].unique())):
                with cols[idx]:
                    st.markdown(f"**{org}**")
                    df_org = df_filtrado_tema[df_filtrado_tema['Organização'] == org]
                    
                    # Maior nota da organização
                    maior_nota = df_org.loc[df_org['Nota'].idxmax()]
                    st.info(f"🏆 Melhor: {maior_nota['Nota']:.2f}  \n📅 {maior_nota['Ano']:.0f}  \n📋 {maior_nota['Nome do Indicador'][:30]}...")
                    
                    # Média geral
                    media = df_org['Nota'].mean()
                    st.metric("Média Geral", f"{media:.2f}")
            
            # Tabela detalhada
            st.markdown("---")
            
    except Exception as e:
        st.error(f"Erro ao gerar o gráfico de notas por tema: {e}")

    st.subheader("2. Comparação de Indicadores (Nota) - FIEC, CLP e IBID")

    try: 
        if not df_combined_ind.empty:
            # Filtrar dados
            df_filtrado_ind = df_combined_ind[
                (df_combined_ind['Nome do Indicador'] == indicador_global) &
                (df_combined_ind['Ano'] == ano_global)
            ]
            
            # Ordenar por nota (maior para menor)
            df_filtrado_ind = df_filtrado_ind.sort_values(by="Nota", ascending=False)
            
            if not df_filtrado_ind.empty:
                # Criar gráfico de colunas agrupadas usando NOTAS
                fig_ind = px.bar(
                    df_filtrado_ind,
                    x='UF',
                    y='Nota',  # Agora usa Nota diretamente
                    color='Organização',
                    title=f'{indicador_global} - {ano_global}',
                    labels={'Nota': 'Nota', 'UF': 'Estado'},
                    color_discrete_map={'CLP': '#3b82f6', 'IBID': '#10b981', 'FIEC': '#f59e0b'},
                    barmode='group', 
                    text='Nota',  # Mostra a nota nas barras
                    hover_data={
                        'Nota': ':.2f',
                        'Posição': ':.0f',
                        'Organização': True,
                        'UF': True
                    }
                )
                
                fig_ind.update_traces(
                    textposition='outside',
                    texttemplate='%{text:.1f}'  # Formata o texto com 1 casa decimal
                )
                
                fig_ind.update_layout(
                    height=500,
                    yaxis=dict(
                        title="Nota",
                        range=[0, df_filtrado_ind['Nota'].max() * 1.15]  # Ajusta o range automaticamente
                    ),
                    xaxis_tickangle=-0,  # Inclina os estados para melhor legibilidade
                    xaxis_title="Estado",
                    showlegend=True,
                    legend=dict(
                        title="Instituição",
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1
                    )
                )
                
                st.plotly_chart(fig_ind, use_container_width=True)
                
                st.markdown("---")
                st.markdown("**📊 Estatísticas do Indicador**")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    # Maior nota
                    maior_nota_row = df_filtrado_ind.loc[df_filtrado_ind['Nota'].idxmax()]
                    st.success(f"🏆 **Maior Nota**  \n{maior_nota_row['UF']} ({maior_nota_row['Organização']})  \nNota: {maior_nota_row['Nota']:.2f}  \nPosição: {maior_nota_row['Posição']:.0f}º")
                
                with col2:
                    # Menor nota
                    menor_nota_row = df_filtrado_ind.loc[df_filtrado_ind['Nota'].idxmin()]
                    st.error(f"📉 **Menor Nota**  \n{menor_nota_row['UF']} ({menor_nota_row['Organização']})  \nNota: {menor_nota_row['Nota']:.2f}  \nPosição: {menor_nota_row['Posição']:.0f}º")
                
                with col3:
                    # Melhor posição
                    pi_row = df_filtrado_ind.loc[df_filtrado_ind['UF'] == 'PI'].iloc[0]
                    st.info(f"🥇 **Posição e Nota - PI**  \n{pi_row['UF']} ({pi_row['Organização']})  \nPosição: {pi_row['Posição']:.0f}º  \nNota: {pi_row['Nota']:.2f}")

                # Análise por Organização
                st.markdown("---")
                st.markdown("**📊 Desempenho por Organização**")
                
                cols_org = st.columns(len(df_filtrado_ind['Organização'].unique()))
                
                for idx, org in enumerate(sorted(df_filtrado_ind['Organização'].unique())):
                    with cols_org[idx]:
                        st.markdown(f"**{org}**")
                        df_org = df_filtrado_ind[df_filtrado_ind['Organização'] == org]
                        
                        # Estatísticas da organização
                        nota_media = df_org['Nota'].mean()
                        posicao_media = df_org['Posição'].mean()
                        
                        st.metric("Nota Média", f"{nota_media:.2f}")
                        st.write(f"Posição Média: {posicao_media:.1f}")
                        st.write(f"Estados: {len(df_org)}")
                
                # Tabela completa
                st.markdown("---")
                with st.expander("📋 Ver tabela completa de dados"):
                    df_tabela = df_filtrado_ind[['UF', 'Organização', 'Nota', 'Posição']].copy()
                    df_tabela['Nota'] = df_tabela['Nota'].round(2)
                    df_tabela = df_tabela.sort_values('Nota', ascending=False)
                    st.dataframe(df_tabela, use_container_width=True, hide_index=True)
                
                # Descrição e Fonte (se disponíveis)
                if 'Descrição' in df_filtrado_ind.columns or 'Fonte' in df_filtrado_ind.columns:
                    st.markdown("---")
                    st.markdown("**ℹ️ Informações Adicionais**")
                    
                    if 'Descrição' in df_filtrado_ind.columns:
                        descricao = df_filtrado_ind['Descrição'].iloc[0]
                        if pd.notna(descricao):
                            st.write(f"**Descrição:** {descricao}")
                    
                    if 'Fonte' in df_filtrado_ind.columns:
                        fonte = df_filtrado_ind['Fonte'].iloc[0]
                        if pd.notna(fonte):
                            st.caption(f"**Fonte:** {fonte}")
            else:
                st.warning("⚠️ Nenhum dado disponível para a combinação selecionada.")
        else:
            st.info("Dados insuficientes para gerar o gráfico de comparação de indicadores.")
    except Exception as e:
        st.error(f"Erro ao gerar gráfico 1: {e}")
        import traceback
        st.code(traceback.format_exc())

    st.markdown("---")

    try:
        if not df_combined_ind.empty:
            st.subheader("3. Variação do Delta por Tema")
      
            # Filtrar dados por Tema Principal e estados selecionados
            df_filtrado_tema = df_combined_ind[
                (df_combined_ind['Tema Principal'] == tema_global) &
                (df_combined_ind['UF'].isin(estados_selecionados))
            ]
            
            if "Delta" not in df_filtrado_tema.columns:
                st.error("A coluna 'Delta' não existe no DataFrame filtrado!")
                st.stop()
            
            # Verificar quantos indicadores existem no tema
            indicadores_no_tema = df_filtrado_tema['Nome do Indicador'].unique()
            num_indicadores = len(indicadores_no_tema)
            
            # Mostrar informação sobre os indicadores do tema
            with st.expander(f"ℹ️ {num_indicadores} Indicador(es) neste tema"):
                for idx, ind in enumerate(indicadores_no_tema, 1):
                    st.write(f"{idx}. {ind}")
            
            # Mostrar DataFrame filtrado
            df_filtrado_tema_copy = df_filtrado_tema.copy()
            df_filtrado_tema_copy["Ano"] = df_filtrado_tema_copy["Ano"].astype(str)
            st.dataframe(df_filtrado_tema_copy, use_container_width=True)
            
            # Criar uma coluna auxiliar que combina Organização, Indicador e sinal do Delta
            df_filtrado_tema = df_filtrado_tema.copy()
            df_filtrado_tema['Org_Ind_Sinal'] = df_filtrado_tema.apply(
                lambda row: f"{row['Organização']} - {row['Nome do Indicador']}_negativo" if row['Delta'] < 0 
                        else f"{row['Organização']} - {row['Nome do Indicador']}", 
                axis=1
            )
            
            # Mapeamento de cores: cores normais para positivo, cores escuras para negativo
            # Criar cores dinamicamente para cada combinação
            color_map = {}
            color_base = {
                'CLP': {'normal': '#3b82f6', 'escuro': '#1e40af'},
                'IBID': {'normal': '#10b981', 'escuro': '#047857'},
                'FIEC': {'normal': '#f59e0b', 'escuro': '#b45309'}
            }
            
            for org in df_filtrado_tema['Organização'].unique():
                for ind in indicadores_no_tema:
                    key_positivo = f"{org} - {ind}"
                    key_negativo = f"{org} - {ind}_negativo"
                    
                    if org in color_base:
                        color_map[key_positivo] = color_base[org]['normal']
                        color_map[key_negativo] = color_base[org]['escuro']
            
            # Criar gráfico de barras agrupadas
            fig = px.bar(
                df_filtrado_tema,
                x='Ano',
                y='Delta',
                color='Org_Ind_Sinal',
                title=f'Variação Delta - {tema_global}',
                labels={'Delta': 'Delta', 'Ano': 'Ano', 'Org_Ind_Sinal': 'Organização - Indicador'},
                color_discrete_map=color_map,
                barmode='group',
                text='Delta',
                hover_data={
                    'Delta': ':.2f',
                    'Organização': True,
                    'Nome do Indicador': True,
                    'Ano': True,
                    'UF': True,
                    'Org_Ind_Sinal': False 
                }
            )
            
            fig.update_traces(textposition='outside', texttemplate='%{text:.1f}')
            
            # Limpar os nomes na legenda
            fig.for_each_trace(lambda t: t.update(
                name=t.name.replace('_negativo', ' (↓)')
            ))
            
            fig.update_layout(
                height=600,
                xaxis_tickangle=0,
                showlegend=True,
                legend=dict(
                    title="Organização - Indicador",
                    orientation="v",
                    yanchor="top",
                    y=1,
                    xanchor="left",
                    x=1.02
                ),
                yaxis_title="Delta",
                xaxis_title="Ano"
            )
            
            # Adicionar linha no zero para referência
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
            
            fig.update_xaxes(type='category')
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Estatísticas por Organização
            st.markdown("---")
            st.markdown("**📊 Análise de Variação por Organização**")
            
            cols = st.columns(len(df_filtrado_tema['Organização'].unique()))
            
            for idx, org in enumerate(sorted(df_filtrado_tema['Organização'].unique())):
                with cols[idx]:
                    st.markdown(f"**{org}**")
                    df_org = df_filtrado_tema[df_filtrado_tema['Organização'] == org]
                    
                    # Maior delta positivo
                    deltas_positivos = df_org[df_org['Delta'] > 0]
                    if not deltas_positivos.empty:
                        maior_delta = deltas_positivos.loc[deltas_positivos['Delta'].idxmax()]
                        st.success(f"⬆️ Maior avanço: +{maior_delta['Delta']:.2f}  \n📅 {maior_delta['Ano']:.0f}  \n📋 {maior_delta['Nome do Indicador'][:25]}...")
                    
                    # Maior delta negativo
                    deltas_negativos = df_org[df_org['Delta'] < 0]
                    if not deltas_negativos.empty:
                        menor_delta = deltas_negativos.loc[deltas_negativos['Delta'].idxmin()]
                        st.error(f"⬇️ Maior queda: {menor_delta['Delta']:.2f}  \n📅 {menor_delta['Ano']:.0f}  \n📋 {menor_delta['Nome do Indicador'][:25]}...")
                    
                    # Delta médio
                    delta_medio = df_org['Delta'].mean()
                    cor = "🟢" if delta_medio > 0 else "🔴" if delta_medio < 0 else "⚪"
                    st.metric("Delta Médio", f"{delta_medio:.2f}", delta=None, delta_color="off")
            
            # Resumo geral
            st.markdown("---")
            st.markdown("**📈 Resumo Geral do Tema**")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                total_positivos = len(df_filtrado_tema[df_filtrado_tema['Delta'] > 0])
                st.metric("Variações Positivas", total_positivos)
            
            with col2:
                total_negativos = len(df_filtrado_tema[df_filtrado_tema['Delta'] < 0])
                st.metric("Variações Negativas", total_negativos)
            
            with col3:
                total_neutros = len(df_filtrado_tema[df_filtrado_tema['Delta'] == 0])
                st.metric("Sem Variação", total_neutros)
            
    except Exception as e:
        st.error(f"Erro ao gerar o gráfico 2 (Delta por tema): {e}")
        import traceback
        st.code(traceback.format_exc)

    st.markdown("---")

    try:
        if not df_combined_ind.empty:
            st.subheader("4. Distribuição de Indicadores")
            
            # Criar duas colunas para os gráficos lado a lado
            col1, col2 = st.columns(2)
            
            # ============= GRÁFICO 1: Indicadores por Organização =============
            with col1:
                st.markdown("### 🏢 Indicadores por Organização")
                
                # Contar indicadores únicos por organização
                indicadores_por_org = df_combined_ind.groupby('Organização')['Nome do Indicador'].nunique().reset_index()
                indicadores_por_org.columns = ['Organização', 'Quantidade']
                indicadores_por_org = indicadores_por_org.sort_values('Quantidade', ascending=False)
                
                # Criar gráfico de pizza
                fig_org = px.pie(
                    indicadores_por_org,
                    values='Quantidade',
                    names='Organização',
                    title='Distribuição de Indicadores por Organização',
                    color='Organização',
                    color_discrete_map={
                        'CLP': '#3b82f6',
                        'IBID': '#10b981',
                        'FIEC': '#f59e0b'
                    },
                    hover_data=['Quantidade']
                )
                
                fig_org.update_traces(
                    textposition='inside',
                    textinfo='percent+label',
                    hovertemplate='<b>%{label}</b><br>Indicadores: %{value}<br>Percentual: %{percent}<extra></extra>'
                )
                
                fig_org.update_layout(
                    height=400,
                    showlegend=True,
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=-0.2,
                        xanchor="center",
                        x=0.5
                    )
                )
                
                st.plotly_chart(fig_org, use_container_width=True)
                
                # Tabela resumo
                st.markdown("**📋 Resumo por Organização:**")
                total_org = indicadores_por_org['Quantidade'].sum()
                for _, row in indicadores_por_org.iterrows():
                    percentual = (row['Quantidade'] / total_org) * 100
                    st.write(f"**{row['Organização']}**: {row['Quantidade']} indicadores ({percentual:.1f}%)")
            
            # ============= GRÁFICO 2: Indicadores por Tema Principal =============
            with col2:
                st.markdown("### 📚 Indicadores por Tema Principal")
                
                # Contar indicadores únicos por tema
                indicadores_por_tema = df_combined_ind.groupby('Tema Principal')['Nome do Indicador'].nunique().reset_index()
                indicadores_por_tema.columns = ['Tema Principal', 'Quantidade']
                indicadores_por_tema = indicadores_por_tema.sort_values('Quantidade', ascending=False)
                
                # Criar gráfico de pizza
                fig_tema = px.pie(
                    indicadores_por_tema,
                    values='Quantidade',
                    names='Tema Principal',
                    title='Distribuição de Indicadores por Tema',
                    hover_data=['Quantidade']
                )
                
                fig_tema.update_traces(
                    textposition='inside',
                    textinfo='percent+label',
                    hovertemplate='<b>%{label}</b><br>Indicadores: %{value}<br>Percentual: %{percent}<extra></extra>'
                )
                
                fig_tema.update_layout(
                    height=400,
                    showlegend=True,
                    legend=dict(
                        orientation="v",  # Vertical
                        yanchor="middle",
                        y=0.5,
                        xanchor="left",
                        x=1.05  # Posiciona à direita do gráfico
                    )
                )
                
                st.plotly_chart(fig_tema, use_container_width=True)
                
                # Tabela resumo
                st.markdown("**📋 Resumo por Tema:**")
                total_tema = indicadores_por_tema['Quantidade'].sum()
                
                for idx, row in indicadores_por_tema.iterrows():
                    percentual = (row['Quantidade'] / total_tema) * 100
                    st.write(f"**{row['Tema Principal']}**: {row['Quantidade']} ({percentual:.1f}%)")
                
                # if len(indicadores_por_tema) > 5:
                #     st.caption(f"... e mais {len(indicadores_por_tema) - 5} tema(s)")
            
            # ============= ANÁLISE COMBINADA =============
            st.markdown("---")
            st.markdown("### 📊 Análise Detalhada")
            
            # Mostrar tabela completa de indicadores por tema e organização
            with st.expander("🔍 Ver distribuição completa por Tema e Organização"):
                # Criar tabela cruzada
                tabela_cruzada = df_combined_ind.groupby(['Tema Principal', 'Organização'])['Nome do Indicador'].nunique().reset_index()
                tabela_cruzada.columns = ['Tema Principal', 'Organização', 'Quantidade de Indicadores']
                
                # Pivot para melhor visualização
                tabela_pivot = tabela_cruzada.pivot(index='Tema Principal', columns='Organização', values='Quantidade de Indicadores').fillna(0).astype(int)
                tabela_pivot['Total'] = tabela_pivot.sum(axis=1)
                tabela_pivot = tabela_pivot.sort_values('Total', ascending=False)
                
                st.dataframe(tabela_pivot, use_container_width=True)
            
            # Estatísticas gerais
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                total_indicadores = df_combined_ind['Nome do Indicador'].nunique()
                st.metric("Total de Indicadores", total_indicadores)
            
            with col2:
                total_temas = df_combined_ind['Tema Principal'].nunique()
                st.metric("Total de Temas", total_temas)
            
            with col3:
                media_ind_por_tema = total_indicadores / total_temas if total_temas > 0 else 0
                st.metric("Média Ind./Tema", f"{media_ind_por_tema:.1f}")
            
            with col4:
                total_organizacoes = df_combined_ind['Organização'].nunique()
                st.metric("Organizações", total_organizacoes)
            
        else:
            st.info("Dados insuficientes para gerar os gráficos de distribuição.")
            
    except Exception as e:
        st.error(f"Erro ao gerar gráficos de pizza: {e}")

    st.markdown("---")

    if dados_excel and 'Comparação' in dados_excel:
        df_comparacao = dados_excel['Comparação']
        
        st.subheader("5. Indicadores Comuns entre IBID, CLP e FIEC")
        
        # Exibir tabela de comparação
        drop_cols = [col for col in df_comparacao.columns if str(col).upper().startswith('POS') or str(col).upper().startswith('NOTA')]
        st.dataframe(df_comparacao.drop(drop_cols, axis=1), use_container_width=True)
    
    else:
        st.info("📁 Faça upload do arquivo Excel com a planilha 'Comparação' para visualizar os dados")
        st.markdown("""
        **A planilha deve conter:**
        - Nome do indicador
        - Descrição
        - Fonte
        - Valores para cada instituição (IBID, CLP, FIEC)
        """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #64748b; padding: 2rem;'>
    <p>Dashboard de Rankings - IBID, CLP e FIEC</p>
    <p style='font-size: 0.8rem;'>Desenvolvido com Streamlit 🎈</p>
</div>
""", unsafe_allow_html=True)
