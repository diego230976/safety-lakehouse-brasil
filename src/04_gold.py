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
# Integração territorial: resolve nome/sigla/código da UF com o JSON oficial já ingerido.
# Preserva a Silver e exige simultaneamente prefixo municipal e concordância independente da UF.
if source=='cat' and spark.catalog.tableExists(f'{catalog}.silver.ibge_municipios_br'):
    dim=f'{catalog}.silver.ibge_municipios_br'
    raw=f'{catalog}.bronze.ibge_municipios_raw_br'
    dim_snapshot=spark.sql(f'SELECT max(snapshot_version) AS v FROM {dim}').first()['v']
    assert dim_snapshot and date.fromisoformat(dim_snapshot).isoformat()==dim_snapshot, 'Snapshot IBGE inválido'
    assert spark.catalog.tableExists(raw), 'Bronze nacional IBGE indisponível'
    dim_base=f"SELECT substring(municipio_id,1,6) AS prefixo, uf_id, uf_sigla FROM {dim} WHERE snapshot_version='{dim_snapshot}'"
    spark.sql(dim_base).createOrReplaceTempView('sst_dim_municipio')
    assert spark.sql('SELECT prefixo FROM sst_dim_municipio GROUP BY prefixo HAVING count(*)>1').count()==0, 'Prefixo municipal ambíguo'
    # Mesma hierarquia JSON usada na Silver; referência derivada da captura, sem nova chamada HTTP.
    uf1='$.regiao-imediata.regiao-intermediaria.UF'
    uf2='$.microrregiao.mesorregiao.UF'
    def norm(expr):
        return f"translate(lower(trim({expr})), 'áàâãäéèêëíìîïóòôõöúùûüç', 'aaaaaeeeeiiiiooooouuuuc')"
    uf_base=f"""SELECT DISTINCT
        coalesce(get_json_object(payload,'{uf1}.id'),get_json_object(payload,'{uf2}.id')) AS uf_id,
        coalesce(get_json_object(payload,'{uf1}.sigla'),get_json_object(payload,'{uf2}.sigla')) AS uf_sigla,
        coalesce(get_json_object(payload,'{uf1}.nome'),get_json_object(payload,'{uf2}.nome')) AS uf_nome
        FROM {raw} WHERE _snapshot_version='{dim_snapshot}'"""
    spark.sql(uf_base).createOrReplaceTempView('sst_uf_ref')
    assert spark.sql("SELECT * FROM sst_uf_ref WHERE uf_id IS NULL OR uf_sigla IS NULL OR uf_nome IS NULL OR trim(uf_nome)=''").count()==0, 'Referência UF incompleta'
    assert spark.sql('SELECT uf_id FROM sst_uf_ref GROUP BY uf_id HAVING count(*)<>1').count()==0, 'UF com nomes/siglas conflitantes'
    assert spark.table('sst_uf_ref').count()==27, 'Referência nacional deve conter 27 UFs'
    assert spark.sql('SELECT DISTINCT d.uf_id,d.uf_sigla FROM sst_dim_municipio d LEFT ANTI JOIN sst_uf_ref u ON d.uf_id=u.uf_id AND d.uf_sigla=u.uf_sigla').count()==0, 'UF Bronze e Silver divergentes'
    assert spark.sql('SELECT u.uf_id,u.uf_sigla FROM sst_uf_ref u LEFT ANTI JOIN sst_dim_municipio d ON d.uf_id=u.uf_id AND d.uf_sigla=u.uf_sigla').count()==0, 'UF ausente na dimensão municipal'
    aliases=f"""SELECT {norm('uf_nome')} AS uf_chave, uf_id FROM sst_uf_ref
        UNION SELECT {norm('uf_sigla')}, uf_id FROM sst_uf_ref
        UNION SELECT uf_id, uf_id FROM sst_uf_ref"""
    spark.sql(aliases).createOrReplaceTempView('sst_uf_alias')
    assert spark.sql('SELECT uf_chave FROM sst_uf_alias GROUP BY uf_chave HAVING count(*)>1').count()==0, 'Alias UF ambíguo'
    # UF é obtida do campo publicado, nunca inferida do prefixo municipal.
    # Não há fallback que aceite automaticamente um município sem UF independente.
    joined=f"""SELECT
        coalesce(d.uf_sigla,'SEM_CORRESPONDENCIA') AS uf_ibge,
        CASE WHEN d.prefixo IS NULL THEN 'NAO_CONFIRMADO' ELSE 'PREFIXO_E_UF_COINCIDENTES' END AS status_integracao,
        CASE WHEN a.municipio_prefixo IS NULL OR trim(a.municipio_prefixo)='' THEN 'PREFIXO_AUSENTE'
             WHEN u.uf_id IS NULL THEN 'UF_NAO_RECONHECIDA'
             WHEN d.prefixo IS NULL THEN 'MUNICIPIO_AUSENTE_OU_UF_DIVERGENTE'
             ELSE 'CORRESPONDENCIA_CANDIDATA' END AS diagnostico
        FROM ({base}) a
        LEFT JOIN sst_uf_alias u ON {norm('a.uf_empregador')}=u.uf_chave
        LEFT JOIN sst_dim_municipio d ON a.municipio_prefixo=d.prefixo AND u.uf_id=d.uf_id"""
    spark.sql(joined).createOrReplaceTempView('sst_cat_integracao')
    total=spark.sql(f'SELECT count(*) AS n FROM ({base}) a').first()['n']
    assert spark.table('sst_cat_integracao').count()==total, 'Join multiplicou ou perdeu registros'
    table=f'{catalog}.gold.cat_integracao_territorial_{suffix}'
    spark.sql(f"""CREATE OR REPLACE TABLE {table} USING DELTA COMMENT 'Cobertura de correspondência candidata CAT e IBGE, por UF; UF resolvida por referência oficial' AS
        SELECT uf_ibge,status_integracao,count(*) AS registros,'{snapshot}' AS snapshot_version,
        '{dim_snapshot}' AS ibge_snapshot_version FROM sst_cat_integracao GROUP BY 1,2""")
    assert spark.sql(f'SELECT coalesce(sum(registros),0) AS n FROM {table}').first()['n']==total
    print('INTEGRACAO CAT/IBGE:',table,'total preservado:',total,'snapshot IBGE:',dim_snapshot)
    for row in spark.sql('SELECT diagnostico,count(*) AS registros FROM sst_cat_integracao GROUP BY diagnostico ORDER BY diagnostico').collect():
        print('DQ TERRITORIAL:',row.asDict())
    spark.sql(f'SELECT status_integracao,sum(registros) AS registros FROM {table} GROUP BY status_integracao').show(truncate=False)
