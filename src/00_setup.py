# Databricks notebook source
# MAGIC %md
# MAGIC # 00 — Infraestrutura isolada de SST
# COMMAND ----------
import re
dbutils.widgets.text('catalog','sst')
catalog=dbutils.widgets.get('catalog')
assert re.fullmatch(r'[a-z][a-z0-9_]*',catalog) and catalog == 'sst', 'Use o catálogo sst'
spark.sql(f'CREATE CATALOG IF NOT EXISTS {catalog}')
for schema in ('landing','control','bronze','silver','gold'):
    spark.sql(f'CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}')
for volume in ('raw_files','prepared_files','checkpoints'):
    spark.sql(f'CREATE VOLUME IF NOT EXISTS {catalog}.landing.{volume}')
print('INFRAESTRUTURA OK:',catalog)
