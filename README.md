# Dashboard de Rankings - IBID, CLP e FIEC

Dashboard interativo desenvolvido em Streamlit para análise comparativa dos rankings de competitividade e inovação dos estados brasileiros.

## 📋 Funcionalidades

- **4 Abas Principais:**

  - 📈 Informações Gerais (rankings, notas, posições)
  - 🎯 Pilares e Dimensões
  - 📊 Indicadores Detalhados
  - 🔄 Comparação entre Instituições

- **Filtros Interativos:**

  - Instituições (IBID, CLP, FIEC)
  - Pilares e Dimensões (respeitando hierarquia)
  - Anos
  - Estados
  - Regiões

- **Visualizações:**
  - Gráficos de ranking
  - Comparações regionais
  - Análise de delta de posição
  - Gráficos de cascata
  - Tabelas interativas

## 🚀 Instalação

### Pré-requisitos

- Python 3.8 ou superior
- pip (gerenciador de pacotes do Python)

### Passo a Passo

1. **Clone ou baixe os arquivos do projeto**

   ```bash
   mkdir dashboard-rankings
   cd dashboard-rankings
   ```

2. **Crie os arquivos necessários:**

   - `app.py` (código principal)
   - `requirements.txt` (dependências)
   - `README.md` (este arquivo)

3. **Crie um ambiente virtual (recomendado):**

   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Linux/Mac
   python3 -m venv venv
   source venv/bin/activate
   ```

4. **Instale as dependências:**

   ```bash
   pip install -r requirements.txt
   ```

5. **Execute a aplicação:**

   ```bash
   streamlit run app.py
   ```

6. **Acesse no navegador:**
   - O Streamlit abrirá automaticamente em `http://localhost:8501`
   - Se não abrir, acesse manualmente o endereço

## 📁 Estrutura do Arquivo Excel

O arquivo Excel deve conter as seguintes planilhas:

### Planilhas Obrigatórias:

1. **Geral** - Informações gerais
2. **CLP GERAL** - Dados gerais do CLP
3. **CLP_atualizacao** - Atualizações do CLP
4. **CLP pilar** - Dados dos pilares CLP
5. **CLP_Indicadores** - Indicadores do CLP
6. **IBID GERAL** - Dados gerais do IBID
7. **IBID_UF** - Dados por UF do IBID (2025)
8. **IBID_GR** - Dados por região do IBID (2025)
9. **IBID_PILARES_UF** - Pilares por UF
10. **IBID_PILARES_GR** - Pilares por região
11. **IBID_DIMENSÃO_UF** - Dimensões por UF
12. **IBID_DIMENSÃO_GR** - Dimensões por região
13. **FIEC GERAL** - Dados gerais da FIEC
14. **Fiec_indicador** - Indicadores da FIEC
15. **Comparação** - Comparação entre instituições

### Formato dos Dados:

- **Colunas esperadas:** UF, Nota, Posição, Dimensão, Pilar, etc.
- **Valores vazios:** Células vazias ou com "-" serão tratadas como dados faltantes
- **Encoding:** UTF-8 recomendado

## 🏛️ Hierarquia das Instituições

### IBID

- **Pilares:**
  - Instituições (Dimensões: Ambiente institucional, Ambiente regulatório, Ambiente de negócios)
  - Capital Humano (Dimensões: Educação básica, Ensino superior, P&D)
  - Infraestrutura (Dimensões: TICs, Infraestrutura geral, Sustentabilidade)
  - Economia (Dimensões: Crédito, Investimento, Indústria, comércio e serviços)
  - Negócios (Dimensões: Força de trabalho qualificada, Apoio à inovação, Absorção de conhecimento)
  - Conhecimento e tecnologia (Dimensões: Criação, Impacto e Difusão de conhecimento)
  - Economia Criativa (Dimensões: Ativos intangíveis, Bens e serviços criativos, Criatividade online)

### CLP

- **Pilares:**
  - Inovação (sem dimensões)
- **Indicadores:** Investimentos Públicos em P&D, Patentes, Bolsa de Mestrado e Doutorado, etc.

### FIEC

- **Pilar:**
  - Índice de Inovação dos Estados
    - **Dimensão Capacidades:** Capital Humano, Investimento, Infraestrutura, Instituições
    - **Dimensão Resultados:** Competitividade Global, Empreendedorismo, Produção Científica, etc.

## 🎨 Recursos Visuais

- **Cores por Instituição:**

  - IBID: Azul (#3b82f6)
  - CLP: Verde (#10b981)
  - FIEC: Laranja (#f59e0b)

- **Gráficos Interativos:**
  - Hover para detalhes
  - Zoom e pan
  - Download de imagens
  - Exportação de dados

## 📊 Como Usar

1. **Carregue o arquivo Excel** através do botão de upload na barra lateral
2. **Aplique os filtros** desejados (instituições, estados, regiões, etc.)
3. **Navegue pelas abas** para explorar diferentes análises
4. **Interaja com os gráficos** para obter mais detalhes
5. **Exporte os dados** se necessário

## ⚠️ Notas Importantes

- Os dados do IBID em "IBID_UF" e "IBID_GR" são específicos do ano de 2025
- CLP não possui nível de dimensão
- Células vazias ou com "-" são ignoradas
- Os filtros são hierárquicos: selecione instituição → pilar → dimensão → indicador

## 🐛 Solução de Problemas

### Erro ao carregar Excel

- Verifique se o arquivo está no formato .xlsx ou .xls
- Certifique-se de que todas as planilhas necessárias existem
- Verifique se não há caracteres especiais nos nomes das planilhas

### Gráficos não aparecem

- Verifique se os dados foram carregados corretamente
- Confirme que as colunas necessárias existem (UF, Nota, Posição)
- Tente limpar os filtros

### Aplicação lenta

- Reduza o tamanho do arquivo Excel
- Use menos filtros simultâneos
- Feche outras abas do navegador

## 📞 Suporte

Para problemas ou dúvidas:

1. Verifique se todas as dependências foram instaladas
2. Confirme que o arquivo Excel está no formato correto
3. Revise as mensagens de erro no terminal

## 🔄 Atualizações

Para atualizar as dependências:

```bash
pip install --upgrade -r requirements.txt
```

## 📝 Licença

Este projeto é de código aberto e está disponível para uso e modificação.

---

**Desenvolvido com ❤️ usando Streamlit**
