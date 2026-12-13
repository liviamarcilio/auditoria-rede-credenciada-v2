from datetime import datetime
import importlib
import os
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Triagem de OS — Ticket Log | Edenred",
    page_icon="🛠️",
    layout="centered",
)

# Estilo visual alinhado à identidade Ticket Log / Edenred (#F72717 e #5C0E0B)
st.markdown(
    """
    <style>
        h1 {
            color: #5C0E0B;
            font-size: 1.75rem !important;
            margin-bottom: 0.2rem !important;
        }
        div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
            background-color: #F72717;
            color: #FFFFFF;
            border: none;
            font-weight: 600;
        }
        div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {
            background-color: #5C0E0B;
            color: #FFFFFF;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def carregar_dbsql():
  """Carrega databricks.sql explicitamente evitando conflito de namespace interno."""
  try:
    return importlib.import_module("databricks.sql")
  except ImportError:
    return None


dbsql = carregar_dbsql()

BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "logo-ticket-log.png"

col_logo, col_titulo = st.columns([1.2, 3.8], vertical_alignment="center")
with col_logo:
  if LOGO_PATH.exists():
    st.image(str(LOGO_PATH), use_container_width=True)
with col_titulo:
  st.title("Triagem de Ordem de Serviço (OS)")
  st.caption(
      "Avaliação imediata de sobrepreço frente ao referencial de preço e"
      " registro para auditoria."
  )

st.divider()

CATALOGO_TABELA = "workspace.gold.os_triagem_app"

CATEGORIAS = [
    "Mecânica",
    "Elétrica",
    "Funilaria e pintura",
    "Ar-condicionado",
    "Tapeçaria e capotaria",
    "Alinhamento, balanceamento e borracharia",
]

REGIOES = ["Sudeste", "Nordeste", "Sul", "Centro-Oeste", "Norte"]


def avaliar_os(
    valor_ref: float, valor_cobrado: float, categoria: str, observacao: str
) -> dict:
  diferenca = round(valor_cobrado - valor_ref, 2)
  sobrepreco = round(max(diferenca, 0.0), 2)
  desvio_pct = (
      round(((valor_cobrado - valor_ref) / valor_ref) * 100, 2)
      if valor_ref > 0
      else 0.0
  )

  # Regra de triagem alinhada ao foco em sobrepreço positivo
  anomalia = (
      (sobrepreco > 0 and desvio_pct >= 20.0)
      or sobrepreco >= 1000.0
      or valor_cobrado < 0
  )

  if valor_cobrado < 0:
    status = "Inconsistência de valor"
    justificativa = (
        f"Valor cobrado negativo (R$ {valor_cobrado:,.2f}) exige verificação"
        " imediata do lançamento."
    )
  elif anomalia:
    status = "Alerta de anomalia / sobrepreço"
    justificativa = (
        f"Cobrança de R$ {valor_cobrado:,.2f} frente à referência de R$"
        f" {valor_ref:,.2f} gera sobrepreço de R$ {sobrepreco:,.2f}"
        f" ({desvio_pct:.1f}%) em {categoria}. Encaminhar para auditoria da"
        " rede credenciada."
    )
  else:
    status = "Dentro do padrão esperado"
    justificativa = (
        f"Cobrança de R$ {valor_cobrado:,.2f} frente à referência de R$"
        f" {valor_ref:,.2f} (diferença de R$ {diferenca:,.2f} /"
        f" {desvio_pct:.1f}%) sem alerta crítico de sobrepreço."
    )

  if observacao.strip():
    justificativa += f" Relato: {observacao.strip()}"

  return {
      "sobrepreco_reais": sobrepreco,
      "desvio_pct": desvio_pct,
      "flag_anomalia": int(anomalia),
      "status_triagem": status,
      "justificativa_triagem": justificativa,
  }


def salvar_no_unity_catalog(registro: dict) -> tuple[bool, str]:
  host = (
      (
          os.getenv("DATABRICKS_HOST")
          or os.getenv("DATABRICKS_SERVER_HOSTNAME")
          or ""
      )
      .replace("https://", "")
      .strip("/")
  )
  http_path = os.getenv("DATABRICKS_HTTP_PATH", "")
  token = os.getenv("DATABRICKS_TOKEN", "")

  if dbsql is not None and host and http_path and token:
    try:
      with dbsql.connect(
          server_hostname=host, http_path=http_path, access_token=token
      ) as conn:
        with conn.cursor() as cur:
          cur.execute(f"""
                        CREATE TABLE IF NOT EXISTS {CATALOGO_TABELA} (
                            data_envio TIMESTAMP,
                            os_id STRING,
                            oficina STRING,
                            regiao STRING,
                            categoria_servico STRING,
                            tipo_manutencao STRING,
                            valor_referencia DOUBLE,
                            valor_cobrado DOUBLE,
                            sobrepreco_reais DOUBLE,
                            desvio_pct DOUBLE,
                            flag_anomalia INT,
                            status_triagem STRING,
                            justificativa_triagem STRING,
                            observacao_texto STRING
                        )
                        """)
          cur.execute(
              f"""
                        INSERT INTO {CATALOGO_TABELA} VALUES (
                            CURRENT_TIMESTAMP(), ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                        )
                        """,
              (
                  registro["os_id"],
                  registro["oficina"],
                  registro["regiao"],
                  registro["categoria_servico"],
                  registro["tipo_manutencao"],
                  registro["valor_referencia"],
                  registro["valor_cobrado"],
                  registro["sobrepreco_reais"],
                  registro["desvio_pct"],
                  registro["flag_anomalia"],
                  registro["status_triagem"],
                  registro["justificativa_triagem"],
                  registro["observacao_texto"],
              ),
          )
      return True, f"Registro salvo em `{CATALOGO_TABELA}`."
    except Exception as exc:
      return False, f"Falha ao gravar em `{CATALOGO_TABELA}`: {exc}"

  # Fallback seguro em /tmp para não interromper o teste do formulário
  csv_fallback = Path("/tmp/os_triagem_app_fallback.csv")
  df_novo = pd.DataFrame([registro])
  if csv_fallback.exists():
    df_novo.to_csv(csv_fallback, mode="a", header=False, index=False)
  else:
    df_novo.to_csv(csv_fallback, index=False)

  motivo = (
      "Pacote `databricks-sql-connector` indisponível no runtime"
      if dbsql is None
      else (
          "Variáveis DATABRICKS_HOST / DATABRICKS_HTTP_PATH / DATABRICKS_TOKEN"
          " não configuradas"
      )
  )
  return False, (
      f"{motivo}. A avaliação foi exibida e salva temporariamente em"
      f" `{csv_fallback}`."
  )


with st.form("form_triagem_os"):
  col1, col2 = st.columns(2)
  with col1:
    os_id = st.text_input("Número / ID da OS", placeholder="Ex.: OS-2026-9001")
    oficina = st.text_input(
        "Oficina credenciada", placeholder="Ex.: oficina_credenciada_046"
    )
    regiao = st.selectbox("Região", REGIOES)
  with col2:
    categoria_servico = st.selectbox("Categoria de serviço", CATEGORIAS)
    tipo_manutencao = st.selectbox(
        "Tipo de manutenção", ["Corretiva", "Preventiva"]
    )
    valor_referencia = st.number_input(
        "Valor de referência (R$)", min_value=0.0, value=500.0, step=10.0
    )

  valor_cobrado = st.number_input(
      "Valor cobrado na OS (R$)", value=500.0, step=10.0
  )
  observacao_texto = st.text_area(
      "Observação do serviço / relato",
      placeholder="Descreva peça, mão de obra ou contexto...",
  )

  enviado = st.form_submit_button("Analisar e registrar OS")

if enviado:
  if not os_id.strip() or not oficina.strip():
    st.warning(
        "Preencha o **Número / ID da OS** e a **Oficina credenciada** antes de"
        " analisar."
    )
  else:
    resultado = avaliar_os(
        valor_referencia, valor_cobrado, categoria_servico, observacao_texto
    )

    st.divider()
    if resultado["flag_anomalia"] == 1:
      st.error(f"**{resultado['status_triagem']}**")
    else:
      st.success(f"**{resultado['status_triagem']}**")

    m1, m2, m3 = st.columns(3)
    m1.metric("Sobrepreço (R$)", f"R$ {resultado['sobrepreco_reais']:,.2f}")
    m2.metric("Desvio (%)", f"{resultado['desvio_pct']:.1f}%")
    m3.metric(
        "Alerta de Anomalia",
        "Sim (1)" if resultado["flag_anomalia"] == 1 else "Não (0)",
    )

    st.write(resultado["justificativa_triagem"])

    registro = {
        "data_envio": datetime.now().isoformat(),
        "os_id": os_id.strip(),
        "oficina": oficina.strip(),
        "regiao": regiao,
        "categoria_servico": categoria_servico,
        "tipo_manutencao": tipo_manutencao,
        "valor_referencia": float(valor_referencia),
        "valor_cobrado": float(valor_cobrado),
        **resultado,
        "observacao_texto": observacao_texto.strip(),
    }

    ok_db, msg_db = salvar_no_unity_catalog(registro)
    if ok_db:
      st.info(msg_db)
    else:
      st.warning(msg_db)
      st.dataframe(pd.DataFrame([registro]), use_container_width=True)