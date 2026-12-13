from datetime import datetime
import importlib
import os
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Envio de OS — Ticket Log | Edenred",
    page_icon="🛠️",
    layout="centered",
)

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
    st.image(str(LOGO_PATH), width=140)
with col_titulo:
  st.title("Registro de Ordem de Serviço (OS)")
  st.caption(
      "Envio de informações da OS para análise e auditoria da equipe Ticket"
      " Log / Edenred."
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


def exibir_dataframe_seguro(df: pd.DataFrame):
  try:
    st.dataframe(df, use_container_width=True)
  except TypeError:
    st.dataframe(df)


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
                        INSERT INTO {CATALOGO_TABELA} (
                            data_envio,
                            os_id,
                            oficina,
                            regiao,
                            categoria_servico,
                            tipo_manutencao,
                            valor_referencia,
                            valor_cobrado,
                            sobrepreco_reais,
                            desvio_pct,
                            flag_anomalia,
                            status_triagem,
                            justificativa_triagem,
                            observacao_texto
                        ) VALUES (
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
      return True, f"OS enviada e registrada em `{CATALOGO_TABELA}`."
    except Exception as exc:
      return False, f"Falha ao gravar em `{CATALOGO_TABELA}`: {exc}"

  csv_fallback = Path("/tmp/os_triagem_app_fallback.csv")
  df_novo = pd.DataFrame([registro])
  if csv_fallback.exists():
    df_novo.to_csv(csv_fallback, mode="a", header=False, index=False)
  else:
    df_novo.to_csv(csv_fallback, index=False)

  return False, (
      "Conexão SQL ainda não configurada no ambiente do App. O envio foi"
      f" registrado temporariamente em `{csv_fallback}` para encaminhamento à"
      " equipe Ticket Log / Edenred."
  )


with st.form("form_envio_os"):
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
    valor_cobrado = st.number_input(
        "Valor cobrado na OS (R$)", min_value=0.0, value=840.0, step=10.0
    )

  observacao_texto = st.text_area(
      "Observação do serviço / relato",
      placeholder="Descreva peça, mão de obra ou contexto...",
  )

  enviado = st.form_submit_button("Enviar para equipe Ticket Log / Edenred")

if enviado:
  if not os_id.strip() or not oficina.strip():
    st.warning(
        "Preencha o **Número / ID da OS** e a **Oficina credenciada** antes de"
        " enviar."
    )
  else:
    registro = {
        "data_envio": datetime.now().isoformat(),
        "os_id": os_id.strip(),
        "oficina": oficina.strip(),
        "regiao": regiao,
        "categoria_servico": categoria_servico,
        "tipo_manutencao": tipo_manutencao,
        "valor_referencia": None,
        "valor_cobrado": float(valor_cobrado),
        "sobrepreco_reais": None,
        "desvio_pct": None,
        "flag_anomalia": None,
        "status_triagem": "Enviado para auditoria Ticket Log / Edenred",
        "justificativa_triagem": (
            f"OS {os_id.strip()} registrada pela oficina {oficina.strip()} com"
            f" valor cobrado de R$ {valor_cobrado:,.2f} para análise pela"
            " equipe Ticket Log / Edenred."
        ),
        "observacao_texto": observacao_texto.strip(),
    }

    st.divider()
    st.success(
        f"**OS {registro['os_id']} enviada com sucesso para a equipe da Ticket"
        " Log / Edenred.**"
    )
    st.write(
        "A ordem de serviço foi encaminhada para avaliação e auditoria conforme"
        " os critérios da operação."
    )

    ok_db, msg_db = salvar_no_unity_catalog(registro)
    if ok_db:
      st.info(msg_db)
    else:
      st.warning(msg_db)
      exibir_dataframe_seguro(pd.DataFrame([registro]))