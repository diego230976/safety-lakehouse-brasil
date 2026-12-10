# Databricks notebook source
# MAGIC %md
# MAGIC # 04 — Gold SQL: indicadores e conferências
# MAGIC Os números CAT contam linhas publicadas, não acidentes únicos. Não inferir risco ou custo sem exposição e dados financeiros.
# COMMAND ----------
import re
from datetime import date
for k,v in {'catalog':'sst','source':'ibge_municipios','slice_id':'br','snapshot':'2026-12-10'}.items(): dbutils.widgets.text(k,v)
catalog,source,slice_id,snapshot=[dbutils.widgets.get(k) for k in ('catalog','source','slice_id','snapshot')]
assert catalog=='sst' and source in ('ibge_municipios','cat') and re.fullmatch(r'[a-z0-9-]+',slice_id) and date.fromisoformat(snapshot).isoformat()==snapshot
suffix=slice_id.replace('-','_'); silver=f'{catalog}.silver.{source}_{suffix}'
base=f"SELECT * FROM {silver} WHERE snapshot_version='{snapshot}'"
if source=='ibge_municipios':
    views=[('municipios_por_uf','Quantidade de municípios no snapshot por UF', 'uf_id, uf_sigla', ''),('municipios_por_regiao','Quantidade de municípios no snapshot por região','regiao_id, regiao_nome','')]
else:
    views=[('cat_por_mes_tipo','Registros CAT por mês da ocorrência e tipo','date_trunc(\'MONTH\',data_acidente) AS mes_ocorrencia, tipo_acidente','WHERE dq_valido_ocorrencia AND year(data_acidente) BETWEEN 2024 AND 2026'),('cat_por_classe_cnae','Registros CAT por código CNAE publicado (classe candidata)','cnae_codigo','WHERE dq_valido_ocorrencia AND year(data_acidente) BETWEEN 2024 AND 2026'),('cat_por_uf_empregador','Registros CAT por UF publicada do empregador','uf_empregador','WHERE dq_valido_ocorrencia AND year(data_acidente) BETWEEN 2024 AND 2026')]
for name,comment,dimensions,where in views:
    table=f'{catalog}.gold.{name}_{suffix}'
    group='1, 2' if ',' in dimensions else '1'
    # SQL declarativo: grão das dimensões, contagem e versão de referência.
    spark.sql(f"CREATE OR REPLACE TABLE {table} USING DELTA COMMENT '{comment}' AS SELECT {dimensions}, count(*) AS registros, '{snapshot}' AS snapshot_version FROM ({base}) a {where} GROUP BY {group}")
    expected=spark.sql(f'SELECT count(*) AS n FROM ({base}) a {where}').first()['n']
    result=spark.sql(f'SELECT coalesce(sum(registros),0) AS n FROM {table}').first()['n']; assert expected==result
    print('SILVER -> GOLD:',table,'=',result,'excluídos do escopo:',spark.sql(f'SELECT count(*) AS n FROM ({base}) a').first()['n']-expected)
# COMMAND ----------
# Integração piloto: apenas correspondência municipal candidata, sem afirmar chave oficial CAT.
if source=='cat' and spark.catalog.tableExists(f'{catalog}.silver.ibge_municipios_br'):
    dim=f'{catalog}.silver.ibge_municipios_br'
    dim_base=f"SELECT substring(municipio_id,1,6) AS prefixo, uf_id, uf_sigla FROM {dim} WHERE snapshot_version=(SELECT max(snapshot_version) FROM {dim})"
    assert spark.sql(f'SELECT prefixo FROM ({dim_base}) d GROUP BY prefixo HAVING count(*)>1').count()==0, 'Prefixo municipal ambíguo'
    # Exige concordância do código de UF; caso não esteja disponível, reporta sem confirmação.
    table=f'{catalog}.gold.cat_integracao_territorial_{suffix}'
    spark.sql(f"""CREATE OR REPLACE TABLE {table} USING DELTA COMMENT 'Cobertura de correspondência candidata CAT e IBGE, por UF' AS
        SELECT coalesce(d.uf_sigla,'SEM_CORRESPONDENCIA') AS uf_ibge,
        CASE WHEN d.prefixo IS NULL THEN 'NAO_CONFIRMADO' ELSE 'PREFIXO_E_UF_COINCIDENTES' END AS status_integracao,
        count(*) AS registros, '{snapshot}' AS snapshot_version
        FROM ({base}) a LEFT JOIN ({dim_base}) d ON a.municipio_prefixo=d.prefixo AND a.uf_codigo_candidato=d.uf_id
        GROUP BY 1,2""")
    total=spark.sql(f'SELECT count(*) AS n FROM ({base}) a').first()['n']
    assert spark.sql(f'SELECT sum(registros) AS n FROM {table}').first()['n']==total
    print('INTEGRACAO CAT/IBGE:',table,'total preservado:',total)
