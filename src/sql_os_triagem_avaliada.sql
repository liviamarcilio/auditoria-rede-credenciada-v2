CREATE TABLE IF NOT EXISTS workspace.gold.os_triagem_avaliada (
  data_envio STRING,
  data_avaliacao_gold TIMESTAMP,
  os_id STRING,
  oficina STRING,
  regiao STRING,
  categoria_servico STRING,
  tipo_manutencao STRING,
  valor_tabela_referencia_gold DOUBLE,
  valor_cobrado_num DOUBLE,
  sobrepreco_reais DOUBLE,
  desvio_pct_exato DOUBLE,
  probabilidade_anomalia_rl DOUBLE,
  predicao_regressao_logistica INT,
  status_auditoria STRING,
  descricao_status_detalhada STRING,
  justificativa_ia STRING,
  observacao_texto STRING
);

SELECT
  data_envio,
  data_avaliacao_gold,
  os_id,
  oficina,
  regiao,
  categoria_servico,
  tipo_manutencao,
  valor_tabela_referencia_gold,
  valor_cobrado_num,
  sobrepreco_reais,
  desvio_pct_exato,
  probabilidade_anomalia_rl,
  predicao_regressao_logistica,
  status_auditoria,
  descricao_status_detalhada,
  justificativa_ia,
  observacao_texto
FROM workspace.gold.os_triagem_avaliada
ORDER BY predicao_regressao_logistica DESC, probabilidade_anomalia_rl DESC, data_avaliacao_gold DESC;