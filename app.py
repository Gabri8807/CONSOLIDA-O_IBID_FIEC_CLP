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
st.markdown('<h1 class="main-header">📊 Dashboard de Rankings</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Análise Comparativa: IBID, CLP e FIEC</p>', unsafe_allow_html=True)

# Sidebar - Filtros
st.sidebar.title("🔍 Filtros")

# Upload de arquivo
arquivo_excel = "ComparacaoIBID_CLP_FIEC.xlsx"

# Inicializar dados
dados_excel = carregar_dados_excel(arquivo_excel)

# Filtros
st.sidebar.markdown("---")
instituicoes_disponiveis = ["IBID", "CLP", "FIEC"]
instituicoes_selecionadas = st.sidebar.multiselect(
    "🏛️ Instituições",
    instituicoes_disponiveis,
    default=[]
)

# Filtro de Pilares
pilares_disponiveis = []
if instituicoes_selecionadas:
    for inst in instituicoes_selecionadas:
        pilares_disponiveis.extend(list(HIERARQUIA[inst].keys()))
    pilares_disponiveis = list(set(pilares_disponiveis))

pilares_selecionados = st.sidebar.multiselect(
    "📊 Pilares",
    pilares_disponiveis,
    default=[]
)

# Filtro de Dimensões
dimensoes_disponiveis = []
if instituicoes_selecionadas and pilares_selecionados:
    for inst in instituicoes_selecionadas:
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
tab0, tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Geral",
    "📈 Informações Gerais",
    "🎯 Pilares e Dimensões",
    "📊 Indicadores",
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
                        tooltip_format = '.3f'  # 3 casas decimais para Nota e Delta
                    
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
                                    valor_formatado = f"{ultimo_valor:.3f}"
                                    delta_formatado = f"{variacao:+.3f}"
                                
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
                            tooltip=['Instituição:N', alt.Tooltip('Valor:Q', format='.3f', title='Média')]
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
                            tooltip=['Instituição:N', alt.Tooltip('Valor:Q', format='.3f', title='Média')]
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
                            tooltip=['Instituição:N', alt.Tooltip('Valor:Q', format='.3f', title='Média')]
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
                df_pivot = df_pivot.round(3)
                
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
        
        # ===== GRÁFICO 3: Tabela de Comparação =====
        st.subheader("3. Tabela de Comparação")
        
        try:
            if 'Comparação' in dados_excel:
                df_comparacao = dados_excel['Comparação']
                if not df_comparacao.empty:
                    st.dataframe(df_comparacao, use_container_width=True)
                else:
                    st.info("Nenhum dado disponível para a tabela de comparação.")
            else:
                st.info("Dados de Comparação não disponíveis.")
        except Exception as e:
            st.error(f"Erro ao exibir tabela de comparação: {e}")
        
        # ===== GRÁFICO 4: Variação Delta =====
        st.subheader("4. Variação Delta (Mudança de Posição)")
        
        try:
            if 'CLP Geral' in dados_excel:
                df_clp_geral = dados_excel['CLP Geral']
                delta_cols = [col for col in df_clp_geral.columns if col.startswith('delta')]
                delta_anos = sorted([int(col.split()[-1]) for col in delta_cols])
                
                if not df_clp_geral.empty:
                    delta_valores = df_clp_geral.iloc[0][delta_cols].values
                else:
                    delta_valores = []
                
                chart_data_delta = []
                for ano, delta in zip(delta_anos, delta_valores):
                    chart_data_delta.append({'Ano': ano, 'Delta': delta, 'Instituição': 'CLP'})
                
                df_chart_delta = pd.DataFrame(chart_data_delta)
                df_chart_delta['Delta'] = pd.to_numeric(df_chart_delta['Delta'], errors='coerce')
                
                if not df_chart_delta.empty:
                    chart_delta = alt.Chart(df_chart_delta).mark_bar().encode(
                        x=alt.X('Ano:O', title='Ano'),
                        y=alt.Y('Delta:Q', title='Variação de Posição'),
                        color=alt.condition(
                            alt.datum.Delta > 0,
                            alt.value('green'),  # Vermelho para piora (posição aumenta)
                            alt.value('red')  # Verde para melhora (posição diminui)
                        ),
                        tooltip=['Ano', 'Delta']
                    ).properties(
                        title='Variação Delta da Posição (CLP)',
                        height=400
                    ).interactive()
                    
                    st.altair_chart(chart_delta, use_container_width=True)
                else:
                    st.info("Dados insuficientes para gerar o gráfico de variação delta.")
            else:
                st.info("Dados de CLP Geral não disponíveis.")
        except Exception as e:
            st.error(f"Erro ao gerar gráfico 4: {e}")
        
        # ===== GRÁFICO 5: Tabela Geral =====
        st.subheader("5. Tabela Geral de Indicadores")
        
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
# ABA 1: INFORMAÇÕES GERAIS
with tab1:
    st.header("Informações Gerais")
    
    if dados_excel and 'FIEC GERAL' in dados_excel:
        df_fiec = dados_excel['FIEC GERAL']
        
        # Adicionar coluna de região
        if 'UF' in df_fiec.columns:
            df_fiec['Regiao'] = df_fiec['UF'].apply(get_regiao)
        
        # Aplicar filtros
        df_filtrado = df_fiec.copy()
        if estados_selecionados:
            df_filtrado = df_filtrado[df_filtrado['UF'].isin(estados_selecionados)]
        if regioes_selecionadas:
            df_filtrado = df_filtrado[df_filtrado['Regiao'].isin(regioes_selecionadas)]
        
        # Métricas gerais
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total de Estados", len(df_filtrado['UF'].unique()))
        with col2:
            st.metric("Instituições", len(instituicoes_disponiveis))
        with col3:
            if 'Nota' in df_filtrado.columns:
                st.metric("Nota Média", f"{df_filtrado['Nota'].mean():.3f}")
        with col4:
            st.metric("Regiões", len(REGIOES))
        
        st.markdown("---")
        
        # Filtro de região para gráficos
        col1, col2 = st.columns([3, 1])
        with col2:
            regiao_filtro = st.selectbox(
                "Filtrar Gráfico por Região:",
                ["Todas"] + list(REGIOES.keys())
            )
        
        # Aplicar filtro de região no gráfico
        df_grafico = df_filtrado.copy()
        if regiao_filtro != "Todas":
            df_grafico = df_grafico[df_grafico['Regiao'] == regiao_filtro]
        
        # Gráfico de ranking
        if 'Nota' in df_grafico.columns and 'UF' in df_grafico.columns:
            fig = criar_grafico_ranking(
                df_grafico,
                'Nota',
                'UF',
                f'Ranking FIEC - {regiao_filtro}',
                '#f59e0b'
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Layout de duas colunas
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🏆 Top 10 Estados")
            if 'Posição' in df_filtrado.columns:
                tabela = criar_tabela_top10(df_filtrado, 'Posição', 'UF', 'Nota')
                st.dataframe(tabela, use_container_width=True, hide_index=True)
        
        with col2:
            st.subheader("🌎 Análise Regional")
            if 'Nota' in df_filtrado.columns:
                fig_regiao = criar_grafico_comparacao_regional(df_filtrado, 'UF', 'Nota')
                st.plotly_chart(fig_regiao, use_container_width=True)
    
    else:
        st.info("📁 Faça upload do arquivo Excel para visualizar os dados")
        st.markdown("""
        **Planilhas necessárias:**
        - FIEC GERAL
        - IBID GERAL
        - IBID_UF (dados de 2025)
        - IBID_GR (dados de 2025)
        - CLP GERAL
        - CLP_atualizacao
        """)

# ABA 2: PILARES E DIMENSÕES
with tab2:
    st.header("Pilares e Dimensões")
    
    if dados_excel:
        # Seção CLP
        if 'CLP Pilar' in dados_excel:
            st.subheader("📊 CLP - Pilares")
            df_clp_pilar = dados_excel['CLP Pilar']
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Dados Brutos vs Normalizados**")
                if 'Dados Brutos' in df_clp_pilar.columns and 'Dados Normalizados' in df_clp_pilar.columns:
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=df_clp_pilar['UF'],
                        y=df_clp_pilar['Dados Brutos'],
                        mode='lines+markers',
                        name='Dados Brutos'
                    ))
                    fig.add_trace(go.Scatter(
                        x=df_clp_pilar['UF'],
                        y=df_clp_pilar['Dados Normalizados'],
                        mode='lines+markers',
                        name='Dados Normalizados'
                    ))
                    fig.update_layout(height=400)
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("**Posição vs Delta de Posição**")
                if 'Posição' in df_clp_pilar.columns and 'Delta' in df_clp_pilar.columns:
                    fig = criar_grafico_cascata_delta(df_clp_pilar, 'UF', 'Delta')
                    st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("---")
        
        # Seção IBID Dimensões
        if 'IBID_DIMENSÃO_UF' in dados_excel:
            st.subheader("📊 IBID - Dimensões por UF (2025)")
            df_ibid_dim = dados_excel['IBID_DIMENSÃO_UF']
            
            if 'Dimensão' in df_ibid_dim.columns:
                dimensao_selecionada = st.selectbox(
                    "Selecione a Dimensão:",
                    df_ibid_dim['Dimensão'].unique()
                )
                
                df_dim_filtrado = df_ibid_dim[df_ibid_dim['Dimensão'] == dimensao_selecionada]
                
                if 'Nota' in df_dim_filtrado.columns and 'UF' in df_dim_filtrado.columns:
                    fig = criar_grafico_ranking(
                        df_dim_filtrado,
                        'Nota',
                        'UF',
                        f'Ranking - {dimensao_selecionada}',
                        '#3b82f6'
                    )
                    st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("---")
        
        # Seção FIEC
        st.subheader("📊 FIEC - Comparação Capacidades vs Resultados")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**🎯 Índice de Inovação**")
            st.info("Top 3 Estados")
        
        with col2:
            st.markdown("**📈 Índice de Resultados**")
            st.info("Top 3 Estados")
        
        with col3:
            st.markdown("**💡 Índice de Capacidades**")
            st.info("Top 3 Estados")
    
    else:
        st.info("📁 Faça upload do arquivo Excel para visualizar os dados dos pilares")

# ABA 3: INDICADORES
with tab3:
    st.header("Indicadores Detalhados")
    
    if dados_excel:
        col1, col2 = st.columns([3, 1])
        
        with col1:
            instituicao_indicador = st.selectbox(
                "Selecione a Instituição:",
                ["CLP", "FIEC", "IBID"]
            )
        
        planilhas_indicadores = {
            "CLP": "CLP_Indicadores",
            "FIEC": "Fiec_indicador",
            "IBID": "Geral"
        }
        
        planilha = planilhas_indicadores.get(instituicao_indicador)
        
        if planilha and planilha in dados_excel:
            df_indicadores = dados_excel[planilha]
            
            st.subheader(f"Indicadores - {instituicao_indicador}")
            
            # Exibir dados
            if instituicao_indicador == "IBID":
                st.info("ℹ️ IBID possui apenas nomes de indicadores (sem valores)")
            
            st.dataframe(df_indicadores, use_container_width=True)
            
            # Gráfico se houver dados numéricos
            colunas_numericas = df_indicadores.select_dtypes(include=[np.number]).columns.tolist()
            if colunas_numericas and 'UF' in df_indicadores.columns:
                col_grafico = st.selectbox("Selecione o indicador para visualizar:", colunas_numericas)
                
                fig = px.bar(
                    df_indicadores,
                    x='UF',
                    y=col_grafico,
                    title=f'Indicador: {col_grafico}',
                    color=col_grafico,
                    color_continuous_scale='Viridis'
                )
                fig.update_layout(height=500)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning(f"Planilha '{planilha}' não encontrada no arquivo Excel")
    
    else:
        st.info("📁 Faça upload do arquivo Excel para visualizar os indicadores")

# ABA 4: COMPARAÇÃO
with tab4:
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
        
        # df_combined_ind = df_combined_ind.dropna(subset=['Posição', 'Nota'])

        # Cards superiores com contagem por instituição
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

    st.subheader("1. Comparação de Indicadores (Nota) - FIEC, CLP e IBID")
    
    try: 
        if not df_combined_ind.empty:
            # Filtros
            col1, col2 = st.columns(2)
            
            with col1:
                indicadores_disponiveis = sorted(df_combined_ind['Nome do Indicador'].unique())
                indicador_selecionado = st.selectbox(
                    "📋 Selecione o Indicador:",
                    indicadores_disponiveis,
                    key="indicador_select_comp"
                )
            
            with col2:
                anos_disponiveis = sorted(df_combined_ind['Ano'].unique())
                ano_selecionado = st.selectbox(
                    "📅 Selecione o Ano:",
                    anos_disponiveis,
                    key="ano_select_comp"
                )
            
            # Filtrar dados
            df_filtrado_ind = df_combined_ind[
                (df_combined_ind['Nome do Indicador'] == indicador_selecionado) &
                (df_combined_ind['Ano'] == ano_selecionado)
            ]

            df_filtrado_ind = df_filtrado_ind.sort_values(by="Posição", ascending=True)

            if not df_filtrado_ind.empty:
                # Criar gráfico de colunas agrupadas
                fig_ind = px.bar(
                    df_filtrado_ind,
                    x='UF',
                    y='Posição',
                    color='Organização',
                    title=f'{indicador_selecionado} - {ano_selecionado}',
                    labels={'Posição': 'Posição', 'UF': 'Estado'},
                    color_discrete_map={'CLP': '#3b82f6', 'IBID': '#10b981', 'FIEC': '#f59e0b'},
                    barmode='group', 
                    text='Nota',
                    hover_data={
                        'Posição': ':.0f',
                        'Nota': ':.2f',
                        'Organização': True,
                        'UF': True
                    }
                )

                fig_ind.update_traces(textposition='outside')
                
                fig_ind.update_layout(
                    height=500,
                    yaxis=dict(
                        autorange='reversed',
                        tickmode='linear',
                        tick0=1,
                        dtick=1,
                        range=[0.5, 27.5]
                    ),
                    xaxis_tickangle=-0,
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
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**📊 Estatísticas do Indicador**")
                    melhor_estado = df_filtrado_ind.loc[df_filtrado_ind['Posição'].idxmin()]
                    st.info(f"🏆 Melhor posição: **{melhor_estado['UF']}** ({melhor_estado['Organização']}) - Posição {melhor_estado['Posição']:.0f}")
                    st.info(f"📈 Maior nota: **{df_filtrado_ind.loc[df_filtrado_ind['Nota'].idxmax(), 'UF']}** - {df_filtrado_ind['Nota'].max():.2f}")
                
                with col2:
                    st.markdown("**ℹ️ Descrição**")
                    if 'Descrição' in df_filtrado_ind.columns:
                        descricao = df_filtrado_ind['Descrição'].iloc[0]
                        st.write(descricao if pd.notna(descricao) else "Sem descrição disponível")
                    
                    if 'Fonte' in df_filtrado_ind.columns:
                        fonte = df_filtrado_ind['Fonte'].iloc[0]
                        st.caption(f"**Fonte:** {fonte if pd.notna(fonte) else 'Não especificada'}")
            else:
                st.warning("⚠️ Nenhum dado disponível para a combinação selecionada.")
        else:
            st.info("Dados insuficientes para gerar o gráfico de comparação de indicadores.")
    except Exception as e:
        st.error(f"Erro ao gerar gráfico 1: {e}")

    st.markdown("---")

    try:
        if not df_combined_ind.empty:

            st.subheader("2. Variação do Delta")
            col1 = st.columns(1)[0]

            with col1:
                indicadores_disponiveis = sorted(df_combined_ind['Nome do Indicador'].unique())
                indicador_selecionado = st.selectbox(
                    "📋 Selecione o Indicador:",
                    indicadores_disponiveis,
                    key="indicador_select_comp_delta"
                )

            df_filtrado_ind = df_combined_ind[
                (df_combined_ind['Nome do Indicador'] == indicador_selecionado) &
                (df_combined_ind['UF'].isin(estados_selecionados))
            ]

            st.dataframe(df_filtrado_ind, use_container_width=True)

            if "Delta" not in df_filtrado_ind.columns:
                st.error("A coluna 'Delta' não existe no DataFrame filtrado!")
                st.stop()

            color_map = {'CLP': '#3b82f6', 'IBID': '#10b981', 'FIEC': '#f59e0b'}

            fig = px.bar(
                df_filtrado_ind,
                x='Ano',
                y='Delta',
                color='Organização',
                title=f'Variação Delta - {indicador_selecionado}',
                labels={'Delta': 'Delta', 'Ano': 'Ano'},
                color_discrete_map=color_map,
                barmode='group',
                text='Delta',
                hover_data={
                    'Delta': ':.2f',
                    'Organização': True,
                    'Ano': True,
                    'UF': True
                }
            )

            fig.update_traces(textposition='outside', texttemplate='%{text:.2f}')
            
            fig.update_layout(
                height=500,
                xaxis_tickangle=0,
                showlegend=True,
                legend=dict(
                    title="Instituição",
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                ),
                yaxis_title="Delta",
                xaxis_title="Ano"
            )
            
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
            
            st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.error(f"Erro ao gerar o gráfico 2: {e}")

    st.markdown("---")

    try:
        if not df_combined_ind.empty:
            st.subheader("3. Nota e Posição por Tema e Estado")
            col1 = st.columns(1)[0]
            
            with col1:
                # Agora filtra por Tema Principal em vez de Indicador
                temas_disponiveis = sorted(df_combined_ind['Tema Principal'].unique())
                tema_selecionado = st.selectbox(
                    "📚 Selecione o Tema Principal:",
                    temas_disponiveis,
                    key="tema_select_notas_agrupado"
                )
            
            # Filtrar dados por Tema Principal e estados selecionados
            df_filtrado_tema = df_combined_ind[
                (df_combined_ind['Tema Principal'] == tema_selecionado) &
                (df_combined_ind['UF'].isin(estados_selecionados))
            ]
            
            if "Nota" not in df_filtrado_tema.columns:
                st.error("A coluna 'Nota' não existe no DataFrame filtrado!")
                st.stop()
            
            # Verificar quantos indicadores existem no tema
            indicadores_no_tema = df_filtrado_tema['Nome do Indicador'].unique()
            num_indicadores = len(indicadores_no_tema)
            
            # Mostrar informação sobre os indicadores do tema
            with st.expander(f"ℹ️ {num_indicadores} Indicador(es) neste tema"):
                for idx, ind in enumerate(indicadores_no_tema, 1):
                    st.write(f"{idx}. {ind}")
            
            # Criar uma coluna que combina Organização e Indicador para agrupamento
            df_filtrado_tema = df_filtrado_tema.copy()
            df_filtrado_tema['Org_Indicador'] = df_filtrado_tema['Organização'] + ' - ' + df_filtrado_tema['Nome do Indicador']
            
            # Mapeamento de cores base por organização
            color_map_base = {
                'CLP': '#3b82f6',   # Azul
                'IBID': '#10b981',  # Verde
                'FIEC': '#f59e0b'   # Laranja
            }
            
            # Criar variações de cor para cada indicador dentro da organização
            color_map = {}
            for org in df_filtrado_tema['Organização'].unique():
                indicadores_org = df_filtrado_tema[df_filtrado_tema['Organização'] == org]['Nome do Indicador'].unique()
                base_color = color_map_base.get(org, '#888888')
                
                for idx, ind in enumerate(indicadores_org):
                    key = f"{org} - {ind}"
                    # Cria tons diferentes da mesma cor base
                    color_map[key] = base_color
            
            # Criar gráfico de barras agrupadas
            fig = px.bar(
                df_filtrado_tema,
                x='Ano',
                y='Nota',
                color='Org_Indicador',
                title=f'Nota por Tema: {tema_selecionado}',
                labels={'Nota': 'Nota', 'Ano': 'Ano', 'Org_Indicador': 'Organização - Indicador'},
                color_discrete_map=color_map,
                barmode='group',  # Barras agrupadas lado a lado
                text='Nota',
                hover_data={
                    'Nota': ':.2f',
                    'Posição': ':.0f',
                    'Organização': True,
                    'Nome do Indicador': True,
                    'Ano': True,
                    'UF': True,
                    'Org_Indicador': False  # Oculta no hover
                }
            )
            
            fig.update_traces(textposition='outside', texttemplate='%{text:.1f}')
            
            fig.update_layout(
                height=600,
                xaxis_tickangle=0,
                showlegend=True,
                legend=dict(
                    title="Organização - Indicador",
                    orientation="v",  # Vertical para melhor visualização com múltiplos itens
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
            
            # Estatísticas por Organização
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
            st.markdown("**📋 Dados Detalhados do Tema**")
            
            df_exibicao = df_filtrado_tema[['Ano', 'Nome do Indicador', 'Organização', 'UF', 'Nota', 'Posição']].copy()
            df_exibicao['Nota'] = df_exibicao['Nota'].round(2)
            df_exibicao = df_exibicao.sort_values(['Ano', 'Organização', 'Nome do Indicador'])
            
            st.dataframe(df_exibicao, use_container_width=True, hide_index=True)
            
    except Exception as e:
        st.error(f"Erro ao gerar o gráfico de notas por tema: {e}")
        import traceback
        st.code(traceback.format_exc())

    st.markdown("---")

    if dados_excel and 'Comparação' in dados_excel:
        df_comparacao = dados_excel['Comparação']
        
        st.subheader("4. Indicadores Comuns entre IBID, CLP e FIEC")
        
        # Exibir tabela de comparação
        st.dataframe(df_comparacao, use_container_width=True)
        
        # Análise comparativa
        if len(instituicoes_selecionadas) >= 2:
            st.markdown("---")
            st.subheader("📊 Análise Comparativa")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Distribuição de Indicadores**")
                if 'Instituição' in df_comparacao.columns:
                    fig = px.pie(
                        df_comparacao,
                        names='Instituição',
                        title='Proporção de Indicadores por Instituição'
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("**Fontes de Dados**")
                if 'Fonte' in df_comparacao.columns:
                    fontes = df_comparacao['Fonte'].value_counts().reset_index()
                    fontes.columns = ['Fonte', 'Quantidade']
                    fig = px.bar(
                        fontes,
                        x='Fonte',
                        y='Quantidade',
                        title='Indicadores por Fonte'
                    )
                    st.plotly_chart(fig, use_container_width=True)
        
        # Tabela de ranking comparativo
        st.markdown("---")
        st.subheader("🏆 Ranking Comparativo Geral")
        st.info("Esta seção mostrará o ranking consolidado quando todos os dados estiverem carregados")
    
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
