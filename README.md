# Safety Lakehouse Brasil

Projeto de Engenharia de Dados end-to-end em Databricks Free Edition para inteligência em Saúde e Segurança do Trabalho (SST). MVP acadêmico executado e validado para um piloto nacional em 10/12/2026. A publicação final e a entrega no curso ainda dependem do autor.

## Objetivo e perguntas de negócio

- IBGE: como os municípios se distribuem por UF e região, formando uma referência territorial para SST?
- INSS/CAT: quais tipos de ocorrência, períodos e códigos de atividade econômica concentram os registros publicados?
- Integração: qual a cobertura do relacionamento candidato entre o município e a UF do empregador publicados na CAT e a referência territorial IBGE?

## Escopo e fontes

O escopo-alvo é Brasil, 2024–2026. O piloto executado não cobre os três anos: processou o arquivo CAT de janeiro/2024 e a captura nacional de municípios IBGE, ambos com snapshot lógico `2026-12-10`. O Discovery identificou 34 recursos mensais CAT (12 em 2024, 12 em 2025 e 10 em 2026), mas não são todos ingeridos neste MVP. Competência de arquivo não equivale necessariamente ao mês da ocorrência.

| Fonte | Endpoint | Entrada |
|---|---|---|
| IBGE — municípios | [API REST](https://servicodados.ibge.gov.br/api/v1/localidades/municipios) | JSON direto; fatia nacional `br` ou UF, por exemplo `/api/v1/localidades/estados/35/municipios` |
| INSS — CAT | [API CKAN package_show](https://dadosabertos.inss.gov.br/api/3/action/package_show?id=e6219d53-5478-4143-bcb9-a922ee622eca) | Metadados JSON e download ZIP/CSV por competência `AAAA-MM` |

As APIs utilizadas não exigem chave. Estados e subclasses CNAE do IBGE foram explorados no Discovery, mas não há pipeline independente para essas duas fontes no MVP.

## Arquitetura

```mermaid
flowchart TD
    A[API IBGE JSON] --> L[Landing: original, JSONL e manifesto SHA-256]
    B[INSS CKAN ZIP/CSV] --> L
    L --> BR[Bronze: Auto Loader, Delta e checkpoints]
    BR --> S[Silver: schema explícito, DQ e MERGE]
    S --> G[Gold: agregações SQL e integração territorial]
```

Catálogo `sst` no Unity Catalog; schemas `landing`, `bronze`, `silver`, `gold` e `control` (reservado, ainda sem tabelas). Volumes `sst.landing.raw_files`, `prepared_files` e `checkpoints`. Os Jobs `ibge_mvp` e `cat_piloto` usam os mesmos cinco notebooks, com parâmetros de fonte, fatia e snapshot e dependências entre as tarefas.

| Notebook | Responsabilidade |
|---|---|
| `src/00_setup.py` | Infraestrutura no Unity Catalog |
| `src/01_extract.py` | Extração, preservação do original, preparação JSONL e manifesto |
| `src/02_bronze.py` | Auto Loader parametrizado e reconciliação Landing × Bronze |
| `src/03_silver.py` | Tipagem, contrato, DQ, MERGE por chave e versão |
| `src/04_gold.py` | Agregações SQL com COMMENT, conferências e integração territorial |

## Decisões de dados

- IBGE: grão de município por fatia, chave `municipio_id` (sete dígitos). CAT: grão de linha publicada, chave técnica por recurso + SHA-256 do ZIP + posição da linha; não é ID de acidente único. A Bronze preserva os 27 campos originais da CAT.
- O snapshot é uma versão lógica imutável, não uma data de atualização oficial. O MERGE atualiza somente quando a versão recebida é maior, e insere chaves ainda inexistentes. Reutilizar o snapshot existente verifica os hashes e evita nova captura. Não representa um histórico SCD2 completo.
- A Silver CAT minimiza identificadores e data de nascimento. Datas de ocorrência são convertidas para DATE. Linhas inválidas para ocorrência são preservadas e sinalizadas; os indicadores de ocorrência filtram `dq_valido_ocorrencia` e anos 2024–2026.
- A Gold territorial preserva todas as linhas do snapshot CAT e usa o snapshot IBGE mais recente disponível, explicitado na saída. O código da UF é resolvido por nome, sigla ou código publicado, com referência JSON IBGE e normalização. O relacionamento exige prefixo municipal de seis dígitos e concordância independente da UF; não força correspondências.
- A Gold pode ser recalculada com CREATE OR REPLACE; a comprovação de zero alterações refere-se aos MERGEs da Silver. Novos arquivos CAT ou versões podem repetir ocorrências reais; isso exige estudo de sobreposição antes de consolidação.

## Execução reproduzível

Requisitos: Git, Databricks CLI autenticada, Databricks Free Edition, Unity Catalog, Serverless, Python com `requests` e `PyYAML` no ambiente de execução. Clone o repositório, acesse sua raiz e configure seu próprio perfil OAuth (não versione credenciais). O exemplo abaixo usa PowerShell e o perfil `SAFETY_LAKEHOUSE`.

```powershell
git clone https://github.com/diego230976/safety-lakehouse-brasil.git
cd safety-lakehouse-brasil
databricks auth login --host https://SEU-WORKSPACE.cloud.databricks.com --profile SAFETY_LAKEHOUSE
databricks bundle validate --target dev --profile SAFETY_LAKEHOUSE
databricks bundle deploy --target dev --profile SAFETY_LAKEHOUSE
databricks bundle run --target dev --profile SAFETY_LAKEHOUSE ibge_mvp
databricks bundle run --target dev --profile SAFETY_LAKEHOUSE cat_piloto
```

Execute os Jobs sequencialmente, IBGE antes de CAT. Parâmetros padrão: `slice_id=br` no IBGE, `slice_id=2024-01` na CAT, `snapshot=2026-12-10` em ambos, `catalog=sst`. Use os mesmos parâmetros para reprocessar; não apague volumes ou checkpoints. Uma nova instalação posterior pode capturar fontes revisadas: as contagens históricas abaixo são referências da execução realizada, não promessa de identidade com futuras capturas.

## Resultados observados em 10/12/2026

| Fonte | Discovery | Landing | Bronze | Silver | Gold (cada agregação) |
|---|---:|---:|---:|---:|---:|
| IBGE municípios | 5.571 | 5.571 | 5.571 | 5.571 | 5.571 |
| CAT janeiro/2024 | 44.261 | 44.261 | 44.261 | 44.261 | 44.261 |

Total de 49.832 linhas nas duas tabelas Silver. As 15 verificações consolidadas de qualidade passaram. O histórico Delta registrou a carga inicial e três MERGEs subsequentes com zero inserções, atualizações e exclusões para cada fonte.

| Job | Primeira execução | Segunda execução | Resultado |
|---|---:|---:|---|
| IBGE | 2m04s | 1m42s | SUCCESS nas duas |
| CAT | 3m21s | 1m45s | SUCCESS nas duas |

Duração observada entre mensagens RUNNING e TERMINATED SUCCESS da CLI, não benchmark de custo. A correção territorial foi implantada entre as duas execuções; a estabilidade comprovada pelos MERGEs refere-se à Silver.

| Integração territorial CAT × IBGE | Registros | Percentual |
|---|---:|---:|
| Prefixo e UF coincidentes | 44.164 | 99,7808% |
| Não confirmado | 97 | 0,2192% |
| Total | 44.261 | 100% |

A integração inicialmente obteve 0% porque a Silver esperava uma UF numérica, enquanto a origem apresentava nomes por extenso. A correção `edefc82` resolveu a UF na Gold e preservou Bronze e Silver. São Paulo apresentou 15.995 registros com correspondência candidata, seguido por MG (4.233), PR (3.689), RS (3.604) e SC (3.129). Esses volumes são registros publicados por UF do empregador, não taxas de risco.

## Tabelas Gold

| Tabela em `sst.gold` | Finalidade |
|---|---|
| `municipios_por_uf_br` | Municípios por UF |
| `municipios_por_regiao_br` | Municípios por região |
| `cat_por_mes_tipo_2024_01` | Registros por mês de ocorrência e tipo |
| `cat_por_classe_cnae_2024_01` | Registros por código CNAE publicado (classe candidata) |
| `cat_por_uf_empregador_2024_01` | Registros por UF publicada do empregador |
| `cat_integracao_territorial_2024_01` | Cobertura territorial candidata por UF |

```sql
SELECT * FROM sst.gold.cat_por_mes_tipo_2024_01;
SELECT * FROM sst.gold.cat_por_classe_cnae_2024_01 ORDER BY registros DESC LIMIT 10;
SELECT status_integracao, SUM(registros) AS registros
FROM sst.gold.cat_integracao_territorial_2024_01 GROUP BY status_integracao;
DESCRIBE HISTORY sst.silver.cat_2024_01;
DESCRIBE HISTORY sst.silver.ibge_municipios_br;
```

Veja [resultados de validação](docs/academic_validation.md) para métricas dos MERGEs, regras de qualidade, conferências e limitações. As seis Gold e as contagens dos manifestos foram conferidas em 10/12/2026. Permanecem a coleta do grafo de tarefas verdes e das métricas adicionais de DQ na saída Silver para a entrega do curso.

## Respostas às perguntas de negócio

No piloto, a Gold mensal contém apenas janeiro de 2024. A distribuição por tipo de ocorrência é:

| Tipo | Registros | Participação |
|---|---:|---:|
| Típico | 33.636 | 75,99% |
| Trajeto | 10.017 | 22,63% |
| Doença | 608 | 1,37% |

O código CNAE publicado `8610` lidera a contagem (4.718), seguido de `4711` (2.019) e `4930` (1.319). São códigos de quatro dígitos ainda não enriquecidos pela classificação oficial; as 626 linhas agrupadas não equivalem necessariamente a 626 classes CNAE válidas. São Paulo lidera a distribuição por UF publicada (15.995). Santa Catarina possui 3.135 registros por UF publicada e 3.129 com correspondência territorial candidata.

A dimensão IBGE apresenta Nordeste: 1.794, Sudeste: 1.668, Sul: 1.191, Centro-Oeste: 468, Norte: 450.

| Tabela Gold | Linhas agregadas | Soma de registros |
|---|---:|---:|
| `municipios_por_uf_br` | 27 | 5.571 |
| `municipios_por_regiao_br` | 5 | 5.571 |
| `cat_por_mes_tipo_2024_01` | 3 | 44.261 |
| `cat_por_classe_cnae_2024_01` | 626 | 44.261 |
| `cat_por_uf_empregador_2024_01` | 28 | 44.261 |
| `cat_integracao_territorial_2024_01` | 28 | 44.261 |

Cada Gold é uma perspectiva agregada da mesma fonte; não somar as contagens entre tabelas. Volumes absolutos não são taxas de risco e não comprovam acidentes únicos nem reduções de custo.

## Documentação e evolução

- [Discovery](docs/data_discovery.md), [requisitos](docs/business_requirements.md), [dicionário](docs/data_dictionary.md), [arquitetura](docs/architecture.md), [qualidade](docs/data_quality.md), [plano](docs/implementation_plan.md).
- Configuração e contratos em `config/`; Jobs em `resources/`; Bundle em `databricks.yml`.
- Investigar 97 registros não confirmados, códigos CNAE de quatro dígitos, marcadores de ausência e sobreposição das competências; ampliar ingestão após validação; materializar controles de auditoria no schema `control`.
- Evolução corporativa: integrar dados internos de exposição, afastamentos e custos; calcular taxas comparáveis, custos e avaliar ações preventivas. Não inferir redução de acidentes ou economia financeira a partir de contagens públicas isoladas.

Não publicar dados individuais, arquivos originais CAT, identificadores, credenciais ou saídas com informações pessoais. O repositório público deve conter código, documentação e somente evidências agregadas revisadas. O MVP acadêmico não equivale a uma implantação corporativa em produção.
