# Databricks notebook source
# MAGIC %md
# MAGIC # 02 — Bronze parametrizada, Auto Loader e checkpoint por fatia
# COMMAND ----------
import re,json,yaml
from datetime import date
from pathlib import Path
from pyspark.sql import functions as F, types as T
for k,v in {'catalog':'sst','source':'ibge_municipios','slice_id':'br','snapshot':'2026-12-10','config_root':''}.items(): dbutils.widgets.text(k,v)
catalog,source,slice_id,snapshot,config_root=[dbutils.widgets.get(k) for k in ('catalog','source','slice_id','snapshot','config_root')]
assert catalog=='sst' and source in ('ibge_municipios','cat') and re.fullmatch(r'[a-z0-9-]+',slice_id) and date.fromisoformat(snapshot).isoformat()==snapshot
suffix=slice_id.replace('-','_'); table=f'{catalog}.bronze.{source}_raw_{suffix}'
base=Path(f'/Volumes/{catalog}/landing'); landing=base/'prepared_files'/source/slice_id; cp=base/'checkpoints'/source/slice_id
m=json.loads((base/'raw_files'/source/slice_id/snapshot/'manifest.json').read_text(encoding='utf-8'))
if source=='cat':
    c=yaml.safe_load((Path(config_root)/'data_contracts.yml').read_text(encoding='utf-8'))['contracts']['cat']['bronze']
    names=c['columns']+c['audit_columns']+['_snapshot_version']
else: names=['payload','_source_row_number','_file_sha256','_snapshot_version']
schema=T.StructType([T.StructField(n,T.LongType() if n=='_source_row_number' else T.StringType()) for n in names])
# Todos os campos de negócio CAT continuam STRING; sem inferência ou deduplicação.
stream=(spark.readStream.format('cloudFiles').option('cloudFiles.format','json').option('cloudFiles.schemaLocation',str(cp/'schema')).option('cloudFiles.schemaEvolutionMode','none').option('rescuedDataColumn','_rescued_data').schema(schema).load(str(landing)))
q=(stream.writeStream.format('delta').option('checkpointLocation',str(cp/'stream')).trigger(availableNow=True).toTable(table))
q.awaitTermination()
df=spark.table(table).where(F.col('_snapshot_version')==snapshot)
actual=df.count(); assert actual==m['rows'], f'Bronze {actual} != Landing {m["rows"]}'
assert df.where(F.col('_rescued_data').isNotNull()).count()==0 if '_rescued_data' in df.columns else True
assert df.where(F.col('_file_sha256')!=m['raw_sha256']).count()==0
print('LANDING -> BRONZE:',actual,'registros',table)
