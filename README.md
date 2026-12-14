# auditoria-rede-credenciada-v2
# 🛡️ Auditoria de Rede Credenciada — Detecção de Anomalias em Ordens de Serviço (OS)

> **Pipeline End-to-End de Engenharia de Dados, Ciência de Dados e Aplicação Analítica no Databricks** para auditoria automatizada de manutenção de frotas e detecção de sobrepreço em oficinas credenciadas.

---

## 🎯 Contexto e Problema de Negócio

Em operações de gestão de frotas (como o ecossistema **Ticket Log / Edenred**), milhares de Ordens de Serviço (OS) são submetidas diariamente por oficinas credenciadas em todo o país. A auditoria manual de cada orçamento ou fatura é inviável em escala, abrindo margem para:

* **Sobrepreço e desvios de tabela:** cobranças acima da mediana praticada para a mesma categoria de serviço e região.
* **Inconsistências operacionais:** registros duplicados, valores nulos, tipagem incorreta ou categorias fora do padrão.
* **Gargalos na triagem:** necessidade de separar a experiência do mecânico/oficina (envio rápido e sem exposição de regras internas de fraude) da análise técnica realizada pela equipe de auditoria.

Este projeto resolve esse desafio unindo **arquitetura Medalhão (Bronze, Silver e Gold)** no **Databricks Unity Catalog**, **Machine Learning supervisionado (Regressão Logística)** e uma **aplicação de triagem em Streamlit (Databricks Apps)** integrada a fluxos agendados no **Lakeflow**.

---

## 🏗️ Arquitetura da Solução

```text
┌───────────────────────────┐      ┌────────────────────────────────────────┐
│   Geração & Ingestão      │      │           Camada Silver                │
│  2M+ OSs (2024_09–2026_08)│─────▶│  Saneamento, Deduplicação, Tipagem &   │
│  workspace.bronze.os_bruta│      │  Auditoria de Regras de Negócio        │
└───────────────────────────┘      └───────────────────┬────────────────────┘
                                                       │
                                                       ▼
┌───────────────────────────┐      ┌────────────────────────────────────────┐
│   App de Triagem (UI)     │      │           Camada Gold                  │
│  app_triagem_os/app.py    │      │  workspace.gold.indicadores_auditoria  │
│  (Envio simples p/ equipe)│      │  Referências por Categoria & Região    │
└─────────────┬─────────────┘      └───────────────────┬────────────────────┘
              │                                        │
              ▼                                        ▼
┌───────────────────────────┐      ┌────────────────────────────────────────┐
│ workspace.gold.           │      │  Modelagem Preditiva (Notebook 04)     │
│ os_triagem_app            │─────▶│  Regressão Logística (.joblib)         │
│ (ou fallback local CSV)   │      │  Probabilidade & Classificação         │
└───────────────────────────┘      └───────────────────┬────────────────────┘
                                                       │
                                                       ▼
                                   ┌────────────────────────────────────────┐
                                   │  Avaliação Periódica (Lakeflow - 05c)  │
                                   │  workspace.gold.os_triagem_avaliada    │
                                   │  Laudo pt-BR + Justificativa Analítica │
                                   └────────────────────────────────────────┘
```

---

## 🚀 Principais Entregas Técnicas

### 1. Engenharia de Dados & Arquitetura Medalhão (`Bronze` → `Silver` → `Gold`)
* **Geração Sintética Realista e Ingestão (`Bronze`):** simulação de **2.000.000 de OSs limpas** somadas a **528.461 anomalias/defeitos injetados** ao longo de **24 partições mensais** (`2024_09` a `2026_08`), consolidadas em `workspace.bronze.os_bruta` (2.009.523 registros).
* **Qualidade e Saneamento (`Silver`):** padronização de categorias de serviço, normalização regional, tratamento de valores ausentes/discrepantes e marcação de elegibilidade (`registro_apto_analise`).
* **Indicadores Analíticos (`Gold`):** construção da tabela `workspace.gold.indicadores_auditoria`, consolidando medianas históricas de referência por `categoria_servico_limpa` e `regiao` para servir de *baseline* auditável.

### 2. Ciência de Dados & Modelagem Preditiva (`04_modelo_regressao_logistica.ipynb`)
* Treinamento de modelo de **Regressão Logística** com pré-processamento completo (`StandardScaler` + codificação *one-hot* de variáveis categóricas e numéricas).
* Empacotamento do artefato produtivo em `artifacts/modelo_regressao_logistica/pacote_regressao_logistica.joblib`, contendo o estimador treinado, o padronizador e a lista exata de *features* para evitar *schema drift* na inferência.

### 3. Aplicação de Triagem (`app_triagem_os/app.py`)
* Interface desenvolvida em **Streamlit** para **Databricks Apps**, projetada sob o princípio de **blindagem operacional**: o mecânico ou operador preenche os dados da OS e recebe apenas a confirmação de envio para análise da equipe, sem expor *scores* ou gatilhos do modelo antifraude na ponta.
* **Compatibilidade com Repositório Público:** caso as variáveis de conexão ao SQL Warehouse (`DATABRICKS_HOST`, `DATABRICKS_HTTP_PATH`, `DATABRICKS_TOKEN`) não estejam configuradas no ambiente, o App opera automaticamente em modo de *fallback* seguro (`/tmp/os_triagem_app_fallback.csv`), permitindo a execução sem expor credenciais no GitHub.

### 4. Avaliação Automatizada e Agendamento (`05c` + `Lakeflow`)
* O notebook `05c_gold_avaliar_os_triagem_app` consome os envios registrados, cruza com as medianas de referência da camada Gold, calcula o desvio percentual e o sobrepreço em reais, executa a inferência da Regressão Logística e grava o resultado em Delta na tabela **`workspace.gold.os_triagem_avaliada`**.
* **Saída Executiva Padronizada (`pt-BR`):** geração automática das colunas `status_auditoria`, `descricao_status_detalhada` (com separadores monetários no padrão brasileiro, ex.: `R$ 1.350,00`) e `justificativa_ia` para consumo direto por analistas e dashboards.
* **Orquestração Contínua:** notebook agendado periodicamente via **Databricks Lakeflow Jobs**.

---

## 📂 Estrutura do Repositório

```text
auditoria-rede-credenciada-v2/
├── app_triagem_os/
│   ├── app.py                                      # Aplicação Streamlit de triagem de OSs
│   └── app.yaml                                    # Configuração de execução do Databricks App
├── artifacts/
│   └── modelo_regressao_logistica/
│       └── pacote_regressao_logistica.joblib       # Modelo, scaler e metadados de features
├── notebooks/                                      # Notebooks do pipeline (Bronze, Silver, Gold e ML)
│   ├── 04_modelo_regressao_logistica.ipynb         # Treinamento e validação da Regressão Logística
│   └── 05c_gold_avaliar_os_triagem_app.ipynb       # Avaliação em lote (Lakeflow) -> Gold
├── src/
│   ├── config_parametros.py                        # Parâmetros centralizados de catálogo e tabelas
│   └── sql_os_triagem_avaliada.sql                 # DDL/consultas da camada Gold
└── README.md                                       # Documentação principal do projeto
```

---

## 🛠️ Stack Tecnológica

* **Plataforma & Governança:** Databricks, Unity Catalog, Delta Lake, Databricks Lakeflow (Jobs), Databricks Apps
* **Linguagens & Processamento:** Python, PySpark, SQL, Pandas, NumPy
* **Machine Learning:** Scikit-learn (Regressão Logística, StandardScaler), Joblib
* **Front-end Analítico:** Streamlit

---

## ⚙️ Como Executar

1. **Configuração do Ambiente:** clone o repositório dentro do seu workspace Databricks (via *Repos / Git folders*) e revise os parâmetros de catálogo e schemas em `src/config_parametros.py`.
2. **Pipeline de Dados e Treinamento:** execute os notebooks das camadas **Bronze**, **Silver** e **Gold**, seguidos pelo notebook `04_modelo_regressao_logistica.ipynb` para gerar o pacote `.joblib`.
3. **Aplicação Streamlit (`app_triagem_os/app.py`):** publique o diretório `app_triagem_os` no **Databricks Apps**. Opcionalmente, configure via *Databricks Secrets* as variáveis `DATABRICKS_HOST`, `DATABRICKS_HTTP_PATH` e `DATABRICKS_TOKEN` para persistência direta no SQL Warehouse; na ausência delas, o modo *fallback* local entra em operação automaticamente.
4. **Avaliação Agendada (`05c`):** configure um **Lakeflow Job** apontando para `05c_gold_avaliar_os_triagem_app` e consulte os laudos consolidados em `workspace.gold.os_triagem_avaliada`.

---

## 👩‍💻 Autoria

Desenvolvido por **Lívia Marcílio** como projeto final do bootcamp Data Champions 2026 (parceria entre Edenred e Growdev).
