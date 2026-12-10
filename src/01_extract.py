# Databricks notebook source
# MAGIC %md
# MAGIC # 01 — Extração: API JSON IBGE ou CAT via CKAN/ZIP
# MAGIC O snapshot é uma versão lógica imutável; reutilizar a mesma data para reproduzir a execução.
# COMMAND ----------
import csv, hashlib, io, json, re, unicodedata, zipfile
from datetime import date, datetime, timezone
from pathlib import Path
import requests, yaml
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
for k,v in {'catalog':'sst','source':'ibge_municipios','slice_id':'br','snapshot':'2026-12-10','config_root':'','run_id':'manual'}.items():
    dbutils.widgets.text(k,v)
catalog,source,slice_id,snapshot,config_root=[dbutils.widgets.get(k) for k in ('catalog','source','slice_id','snapshot','config_root')]
assert catalog=='sst' and date.fromisoformat(snapshot).isoformat()==snapshot
assert source in ('ibge_municipios','cat')
assert (source=='ibge_municipios' and (slice_id=='br' or re.fullmatch(r'[0-9]{2}',slice_id))) or (source=='cat' and re.fullmatch(r'202[456]-(0[1-9]|1[012])',slice_id))
assert config_root, 'Execute pelo Job ou informe o caminho Workspace da pasta config'
config=yaml.safe_load((Path(config_root)/'sources.yml').read_text(encoding='utf-8'))
contract_doc=yaml.safe_load((Path(config_root)/'data_contracts.yml').read_text(encoding='utf-8'))
contract=contract_doc['contracts']['cat']
base=Path(f'/Volumes/{catalog}/landing')
raw=base/'raw_files'/source/slice_id/snapshot
prepared=base/'prepared_files'/source/slice_id
raw.mkdir(parents=True,exist_ok=True); prepared.mkdir(parents=True,exist_ok=True)
manifest=raw/'manifest.json'; destination=prepared/f'{snapshot}.jsonl'
sha=lambda b:hashlib.sha256(b).hexdigest()
if manifest.exists():
    m=json.loads(manifest.read_text(encoding='utf-8'))
    assert destination.exists() and sha(destination.read_bytes())==m['prepared_sha256'], 'Snapshot incompleto ou alterado'
    assert sha((raw/m['raw_file']).read_bytes())==m['raw_sha256'], 'Original alterado'
    print('REPROCESSAMENTO: snapshot existente, API original reconciliada:',m['rows'])
else:
    h=config['http_defaults']; s=requests.Session(); s.headers['User-Agent']=h['user_agent']
    retry=Retry(total=h['max_attempts']-1,backoff_factor=h['retry_backoff_seconds'],status_forcelist=h['retry_status_codes'],allowed_methods=['GET'])
    s.mount('https://',HTTPAdapter(max_retries=retry))
    def get(url,params=None,limit=104857600):
        assert url.startswith('https://')
        with s.get(url,params=params,timeout=(h['connect_timeout_seconds'],h['read_timeout_seconds']),stream=True,verify=True) as r:
            r.raise_for_status(); buf=io.BytesIO()
            for chunk in r.iter_content(1024*1024):
                if buf.tell()+len(chunk)>limit: raise ValueError('Limite de download')
                buf.write(chunk)
            return buf.getvalue()
    now=datetime.now(timezone.utc).isoformat(); rows=[]
    if source=='ibge_municipios':
        url=config['sources'][source]['url'] if slice_id=='br' else f'https://servicodados.ibge.gov.br/api/v1/localidades/estados/{slice_id}/municipios'
        original=get(url); data=json.loads(original); assert isinstance(data,list) and data
        raw_name='response.json'; digest=sha(original)
        for n,obj in enumerate(data,1):
            rows.append({'payload':json.dumps(obj,ensure_ascii=False,separators=(',',':')),'_source_row_number':n,'_file_sha256':digest,'_snapshot_version':snapshot})
        expected=len(data)
    else:
        c=config['sources']['cat']; package=json.loads(get(c['base_url']+'/package_show',c['discovery']['params']))
        assert package['success']
        def norm(x): return ''.join(t for t in unicodedata.normalize('NFKD',x.lower()) if not unicodedata.combining(t))
        months='janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro'.split()
        year,month=slice_id.split('-'); pattern=rf'\b{months[int(month)-1]}\b.*\b{year}\b'
        candidates=[r for r in package['result']['resources'] if re.search(pattern,norm(r.get('name') or ''))]
        assert len(candidates)==1, f'Competência {slice_id}: {len(candidates)} recursos'
        r=candidates[0]; url=r['url']; original=get(url,limit=c['download']['max_download_bytes']); digest=sha(original); raw_name='original.zip'
        columns=contract['bronze']['columns']
        expected_header=['Agente  Causador  Acidente','Data Acidente','CBO','CBO','CID-10','CID-10','CNAE2.0 Empregador','CNAE2.0 Empregador','Emitente CAT','Espécie do benefício','Filiação Segurado','Indica Óbito Acidente','Munic Empr','Natureza da Lesão','Origem de Cadastramento CAT','Parte Corpo Atingida','Sexo','Tipo do Acidente','UF  Munic.  Acidente','UF Munic. Empregador','Data  Afastamento','Data Despacho Benefício','Data Acidente','Data Nascimento','Data Emissão CAT','Tipo de Empregador','CNPJ/CEI Empregador']
        with zipfile.ZipFile(io.BytesIO(original)) as z:
            assert sum(i.file_size for i in z.infolist())<=c['download']['max_uncompressed_bytes']
            members=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith('.csv')]; assert len(members)==1
            member=members[0]; assert member.file_size<=c['download']['max_csv_bytes']
            with z.open(member) as b, io.TextIOWrapper(b,encoding='cp1252',newline='') as t:
                reader=csv.reader(t,delimiter=';',strict=True); header=next(reader)
                assert header==expected_header,'Cabeçalho CAT divergente; não ingerir'
                for n,line in enumerate(reader,1):
                    if not line or not any(x.strip() for x in line): continue
                    assert len(line)==27
                    rid=sha(json.dumps([r['id'],digest,n],separators=(',',':')).encode())
                    rh=sha(json.dumps(line,ensure_ascii=False,separators=(',',':')).encode())
                    rows.append(dict(zip(columns,line)) | {'_source_system':'INSS','_resource_id':r['id'],'_source_file':member.filename,'_file_sha256':digest,'_source_row_number':n,'_competencia_arquivo':slice_id,'_ingested_at':now,'_pipeline_run_id':dbutils.widgets.get('run_id'),'_schema_version':contract_doc['contract_version'],'_record_id':rid,'_record_hash':rh,'_snapshot_version':snapshot})
        expected=len(rows); assert expected>0
    s.close()
    payload=''.join(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n' for row in rows).encode('utf-8')
    assert len(payload.splitlines())==expected
    # Não sobrescrever publicação parcial ou diferente sem revisão.
    for p,b in ((raw/raw_name,original),(destination,payload)):
        if p.exists(): assert sha(p.read_bytes())==sha(b), f'Arquivo existente divergente: {p.name}'
        else: p.write_bytes(b)
    assert sha(destination.read_bytes())==sha(payload)
    m={'source':source,'slice':slice_id,'snapshot':snapshot,'rows':expected,'raw_file':raw_name,'raw_sha256':digest,'prepared_sha256':sha(payload),'url':url,'extracted_at':now}
    manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')
    print('API/CSV -> LANDING:',expected,'registros; SHA256 confirmado')
