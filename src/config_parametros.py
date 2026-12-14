# Parametros centralizados do projeto: Auditoria Inteligente da Rede Credenciada

# 1. Identificacao do catalogo, camadas e tabelas (Delta / Databricks)
CATALOGO = "workspace"
SCHEMA_BRONZE = "bronze"
SCHEMA_SILVER = "silver"
SCHEMA_GOLD = "gold"

TABELA_BRONZE_OS = f"{CATALOGO}.{SCHEMA_BRONZE}.os_bruta"
TABELA_SILVER_OS = f"{CATALOGO}.{SCHEMA_SILVER}.os_tratada"
TABELA_QUARENTENA_SILVER = f"{CATALOGO}.{SCHEMA_SILVER}.os_quarentena"
TABELA_GOLD_INDICADORES = f"{CATALOGO}.{SCHEMA_GOLD}.indicadores_auditoria"
TABELA_GOLD_RL = f"{CATALOGO}.{SCHEMA_GOLD}.previsoes_regressao_logistica"
TABELA_GOLD_PRIORIZACAO = f"{CATALOGO}.{SCHEMA_GOLD}.priorizacao_risco"
TABELA_GOLD_ESTATISTICA = f"{CATALOGO}.{SCHEMA_GOLD}.estatistica_resumo"
TABELA_GOLD_RELATORIO = f"{CATALOGO}.{SCHEMA_GOLD}.relatorio_executivo_auditoria"

# 2. Volume e janela temporal do dataset sintetico (PDCA - secao 1.7)
DATA_INICIO = "2024-09-01"
DATA_FIM = "2026-08-31"
TOTAL_MESES = 24
QTD_OS_TOTAL = 2_000_000
QTD_OFICINAS = 600
TAXA_DEFEITOS_ALVO = 0.24  # ~24% com inconsistencias propositais na Bronze

# Modo de execucao rapida para testes antes da carga completa
MODO_TESTE_RAPIDO = True
QTD_OS_TESTE = 10_000

# 3. Corte temporal treino / teste (18 meses treino / 6 meses teste)
MESES_TREINO = 18
MESES_TESTE = 6

# 4. Colunas proibidas nas features de modelo (evitar vazamento / data leakage)
COLUNAS_PROIBIDAS_FEATURES = [
    "descricao_status",
    "anomalia_injetada",
]

# 5. Dominios de negocio do PDCA (secao 1.7)
REGIOES = ["N", "NE", "CO", "SE", "S"]
SEGMENTOS_FROTA = ["leve", "pesada"]
CATEGORIAS_SERVICO = [
    "mecanica",
    "eletrica",
    "funilaria_pintura",
    "ar_condicionado",
    "tapecaria_capotaria",
    "alinhamento_balanceamento_borracharia",
]
TIPOS_MANUTENCAO = [
    "preventivo",
    "corretivo_planejado",
    "corretivo_nao_planejado",
]
STATUS_OS = ["aprovado", "pendente", "rejeitado"]
SEGMENTOS_CLIENTE = [
    "industrial",
    "logistica_carga",
    "distribuicao",
    "servicos",
]

# 6. Metas e parametros de referencia (ajustaveis conforme validacao)
LIMITE_DESVIO_ANOMALIA = 0.20  # 20% acima da referencia como referencia inicial
META_COBERTURA_DEFEITOS = 0.95
META_PRECISAO_LIMPEZA = 0.99
META_R2_MINIMO = 0.60
META_RMSE_MAX_PCT = 0.15
META_PRECISAO_ANOMALIA = 0.70
META_RECALL_ANOMALIA = 0.60
AMOSTRA_MINIMA_AUDITORIA = 30

# Identidade visual (Data Storytelling - Ticket Log)
COR_AZUL_TICKET_LOG = "#005A9C"
COR_VERDE_TICKET_LOG = "#00A859"
COR_APOIO_NEUTRO = "#B0B5BA"
COR_TEXTO_GRAFICO = "#1E293B"