# Databricks notebook source
# MAGIC %md
# MAGIC # 03 — Silver: contratos, qualidade, MERGE e idempotência
# MAGIC Grão IBGE: município por fatia; CAT: linha publicada por recurso, versão do arquivo e posição. Não deduplicar por conteúdo.
# COMMAND ----------
import re,json
from datetime import date
from pathlib import Path
from pyspark.sql import functions as F
for k,v in {'catalog':'sst','source':'ibge_municipios','slice_id':'br','snapshot':'2026-12-10'}.items(): dbutils.widgets.text(k,v)
catalog,source,slice_id,snapshot=[dbutils.widgets.get(k) for k in ('catalog','source','slice_id','snapshot')]
assert catalog=='sst' and source in ('ibge_municipios','cat') and re.fullmatch(r'[a-z0-9-]+',slice_id) and date.fromisoformat(snapshot).isoformat()==snapshot
suffix=slice_id.replace('-','_'); bronze=f'{catalog}.bronze.{source}_raw_{suffix}'; target=f'{catalog}.silver.{source}_{suffix}'
b=spark.table(bronze).where(F.col('_snapshot_version')==snapshot)
m=json.loads(Path(f'/Volumes/{catalog}/landing/raw_files/{source}/{slice_id}/{snapshot}/manifest.json').read_text(encoding='utf-8'))
n=b.count(); assert n==m['rows'] and n>0
if source=='ibge_municipios':
    # A hierarquia imediata é preferida; a microrregião é fallback para estruturas legadas.
    def j(p): return F.get_json_object('payload',p)
    uf1="$.regiao-imediata.regiao-intermediaria.UF"; uf2='$.microrregiao.mesorregiao.UF'
    d=b.select(j('$.id').alias('municipio_id'),j('$.nome').alias('municipio_nome'),F.coalesce(j(uf1+'.id'),j(uf2+'.id')).alias('uf_id'),F.coalesce(j(uf1+'.sigla'),j(uf2+'.sigla')).alias('uf_sigla'),F.coalesce(j(uf1+'.regiao.id'),j(uf2+'.regiao.id')).alias('regiao_id'),F.coalesce(j(uf1+'.regiao.nome'),j(uf2+'.regiao.nome')).alias('regiao_nome'),F.sha2('payload',256).alias('content_hash'),F.col('_snapshot_version').alias('snapshot_version'))
    key='municipio_id'
    fields=[('municipio_id','STRING','Código oficial IBGE de sete dígitos'),('municipio_nome','STRING','Nome oficial'),('uf_id','STRING','Código UF'),('uf_sigla','STRING','Sigla UF'),('regiao_id','STRING','Código região'),('regiao_nome','STRING','Nome região'),('content_hash','STRING','SHA256 do conteúdo recebido'),('snapshot_version','STRING','Data lógica do snapshot imutável')]
    rules={'id_invalido':F.col(key).isNull()|~F.col(key).rlike('^[0-9]{7}$'),'nome_ausente':F.col('municipio_nome').isNull()|(F.trim('municipio_nome')==''),'uf_incoerente':F.col('uf_id').isNull()|~F.col('uf_id').isin('11','12','13','14','15','16','17','21','22','23','24','25','26','27','28','29','31','32','33','35','41','42','43','50','51','52','53')|(F.substring(key,1,2)!=F.col('uf_id')),'regiao_ausente':F.col('regiao_id').isNull()|~F.col('regiao_id').isin('1','2','3','4','5')|F.col('regiao_nome').isNull(),'sigla_ausente':F.col('uf_sigla').isNull()|~F.col('uf_sigla').rlike('^[A-Z]{2}$')}
    if slice_id!='br': rules['fora_da_fatia']=F.col('uf_id')!=slice_id
else:
    # A Bronze preserva todos os 27 campos; Silver piloto exclui identificador de empregador e nascimento por minimização.
    def dt(c): return F.expr(f"CAST(try_to_timestamp(trim(`{c}`), 'dd/MM/yyyy') AS DATE)")
    d=b.select(F.col('_record_id').alias('record_id'),F.col('_record_hash').alias('content_hash'),F.col('_competencia_arquivo').alias('competencia_arquivo'),F.col('_snapshot_version').alias('snapshot_version'),dt('data_acidente_01').alias('data_acidente'),dt('data_acidente_02').alias('data_acidente_02'),dt('data_emissao_cat').alias('data_emissao_cat'),dt('data_afastamento').alias('data_afastamento'),dt('data_despacho_beneficio').alias('data_despacho_beneficio'),*[F.trim(c).alias(c) for c in ('tipo_acidente','cnae_codigo','cnae_descricao','municipio_empregador','uf_empregador','agente_causador','natureza_lesao','parte_corpo_atingida','cbo_codigo','cid10_codigo','sexo')],F.when(F.trim('indicador_obito')=='Sim',True).when(F.trim('indicador_obito')=='Não',False).alias('indicador_obito'),F.regexp_extract('municipio_empregador',r'^([0-9]{6})-',1).alias('municipio_prefixo'),F.regexp_extract('uf_empregador',r'^([0-9]{2})\D',1).alias('uf_codigo_candidato'))
    key='record_id'
    rules={'data_acidente_invalida':F.col('data_acidente').isNull(),'datas_divergentes':~F.col('data_acidente').eqNullSafe(F.col('data_acidente_02')),'tipo_desconhecido':~F.col('tipo_acidente').isin('Típico','Trajeto','Doença')|F.col('tipo_acidente').isNull(),'cnae_formato':~F.col('cnae_codigo').rlike('^[0-9]{4}$')|F.col('cnae_codigo').isNull(),'obito_desconhecido':F.col('indicador_obito').isNull(),'emissao_invalida':F.col('data_emissao_cat').isNull()}
    fields=[('record_id','STRING','Chave técnica, não ID do acidente'),('content_hash','STRING','Hash dos 27 campos originais'),('competencia_arquivo','STRING','Competência da publicação'),('snapshot_version','STRING','Versão lógica imutável'),('data_acidente','DATE','Data da ocorrência'),('data_acidente_02','DATE','Segunda data na origem'),('data_emissao_cat','DATE','Data da emissão'),('data_afastamento','DATE','Data de afastamento, nula se não interpretável'),('data_despacho_beneficio','DATE','Data de despacho, nula se não interpretável')]+[(c,'STRING','Campo publicado '+c) for c in ('tipo_acidente','cnae_codigo','cnae_descricao','municipio_empregador','uf_empregador','agente_causador','natureza_lesao','parte_corpo_atingida','cbo_codigo','cid10_codigo','sexo')]+[('indicador_obito','BOOLEAN','Sim ou Não; desconhecido nulo'),('municipio_prefixo','STRING','Prefixo de seis dígitos extraído'),('uf_codigo_candidato','STRING','Código UF candidato, sujeito a validação'),('dq_valido_ocorrencia','BOOLEAN','Data e tipo adequados às métricas de ocorrência')]
    d=d.withColumn('dq_valido_ocorrencia',~(rules['data_acidente_invalida']|rules['datas_divergentes']|rules['tipo_desconhecido']))
# DQ: chave nula/repetida falha; IBGE falha por integridade; CAT preserva e sinaliza.
nulls=d.where(F.col(key).isNull()).count(); duplicates=d.groupBy(key).count().where('count > 1').count()
metrics=d.agg(*[F.sum(F.when(F.coalesce(cond,F.lit(True)),1).otherwise(0)).alias(name) for name,cond in rules.items()]).first().asDict()
print('DQ:',{'chave_nula':nulls,'chaves_repetidas':duplicates,**metrics}); assert nulls==0 and duplicates==0
if source=='ibge_municipios': assert all(v==0 for v in metrics.values()), 'DQ IBGE: falha de integridade'
else: print('CAT: ocorrências inválidas sinalizadas; Bronze preservada; outras regras reportadas')
assert d.count()==n
cols=', '.join(f'`{c}` {typ} COMMENT \'{comment}\'' for c,typ,comment in fields)
spark.sql(f'CREATE TABLE IF NOT EXISTS {target} ({cols}) USING DELTA COMMENT \'Silver de {source}; granularidade documentada\'')
latest=spark.sql(f'SELECT max(snapshot_version) AS v FROM {target}').first()['v']; assert latest is None or latest<=snapshot, 'Snapshot antigo não pode substituir atual'
d.select(*[x[0] for x in fields]).createOrReplaceTempView('incoming_sst')
# MERGE por chave com versão estritamente crescente; snapshot idêntico não altera o destino.
sql=f'''MERGE INTO {target} t USING incoming_sst s ON t.{key}=s.{key}
WHEN MATCHED AND s.snapshot_version > t.snapshot_version THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *'''
def merge_metrics():
    before=spark.sql(f'DESCRIBE HISTORY {target} LIMIT 1').first()['version']
    spark.sql(sql).collect()
    after=spark.sql(f'DESCRIBE HISTORY {target} LIMIT 1').first()
    if after['version']==before: return {'numTargetRowsInserted':0,'numTargetRowsUpdated':0,'numTargetRowsDeleted':0}
    assert after['operation']=='MERGE'
    mm=after['operationMetrics']; return {k:int(mm.get(k,'0')) for k in ('numTargetRowsInserted','numTargetRowsUpdated','numTargetRowsDeleted')}
first=merge_metrics(); second=merge_metrics(); print('MERGE 1:',first); print('MERGE 2:',second); assert sum(second.values())==0
active=spark.table(target).where(F.col('snapshot_version')==snapshot); assert active.count()==n
print('BRONZE -> SILVER:',n,'registros; idempotência confirmada',target)
