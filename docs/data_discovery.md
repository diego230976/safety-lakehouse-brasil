# Safety Lakehouse Brasil
## Relatório de Data Discovery & Data Profiling

- Versão: 1.0.0
- Data de referência: 09/12/2026
- Status: Descoberta inicial concluída
- Abrangência: Brasil
- Período de referência dos arquivos: 2024 a 2026

## 1. Objetivo

Avaliar a disponibilidade, estrutura, qualidade e viabilidade de integração das fontes nacionais de Segurança e Saúde do Trabalho, subsidiando a construção de uma arquitetura Lakehouse Medalhão.

O projeto busca atender aos requisitos acadêmicos e estabelecer uma base para análises corporativas de prevenção de acidentes, benchmarking setorial e redução de custos.

## 2. Fontes de dados

### INSS — CAT

- Protocolo: HTTPS.
- Catálogo: API REST CKAN.
- Dataset ID: `e6219d53-5478-4143-bcb9-a922ee622eca`.
- Distribuição: arquivos ZIP.
- Formatos disponíveis nos pilotos: CSV, JSON e XML.
- Formato principal selecionado: CSV.
- Codificação observada: CP1252.
- Delimitador: ponto e vírgula (`;`).
- DataStore: não validado.
- Endpoint do catálogo: https://dadosabertos.inss.gov.br/api/3/action/package_show

### IBGE

APIs REST com respostas JSON, conforme os testes de descoberta:

| Fonte | Registros identificados | Endpoint |
|---|---:|---|
| Estados | 27 | https://servicodados.ibge.gov.br/api/v1/localidades/estados |
| Municípios | 5571 | https://servicodados.ibge.gov.br/api/v1/localidades/municipios |
| Subclasses CNAE | 1332 | https://servicodados.ibge.gov.br/api/v2/cnae/subclasses |

### ONU — ODS 8.8.1

Fonte investigada, mas não selecionada para o MVP devido à ausência de registros brasileiros no período recente consultado.

## 3. Cobertura temporal

| Ano | Arquivos | Registros publicados |
|---|---:|---:|
| 2024 | 12 | 509971 |
| 2025 | 12 | 579723 |
| 2026 | 10 | 850045 |
| **Total** | **34** | **1939739** |

Competências não localizadas no inventário: 2026-11 e 2026-12.

Os totais representam linhas publicadas nos arquivos, não acidentes distintos comprovados. O ano de 2026 possui cobertura parcial no inventário. Competências ausentes não devem ser tratadas como zero registros.

## 4. Validação estrutural

- Arquivos analisados: 34.
- Campos por registro: 27.
- Nomes distintos de campos: 23.
- Alterações de cabeçalho: 0.
- Linhas estruturalmente inconsistentes: 0.
- Divergências entre as duas colunas Data Acidente: 0.

Campos com nomes duplicados:

| Campo | Posições (base 1) |
|---|---|
| Data Acidente | 2 e 23 |
| CBO | 3 e 4 |
| CID-10 | 5 e 6 |
| CNAE2.0 Empregador | 7 e 8 |

Os campos serão preservados por posição com nomes técnicos únicos.

## 5. Reconciliação CSV x JSON

| Competência piloto | Registros CSV | Registros JSON | Campos reconciliados |
|---|---:|---:|---:|
| 2024-01 | 44261 | 44261 | 27 |
| 2025-01 | 7276 | 7276 | 27 |
| 2026-01 | 53595 | 53595 | 27 |
| **Total** | **105132** | **105132** | — |

- Equivalência após normalização textual: 100% nos pilotos.
- Divergências remanescentes após normalização: 0.
- Estrutura JSON: `nodes[*].node`.
- Integridade SHA-256: confirmada nas comparações dos ZIPs piloto.

Os arquivos JSON apresentam chaves internas duplicadas. A leitura convencional pode ocasionar perda de campos. A igualdade após normalização não implica identidade textual dos arquivos.

Decisão: utilizar CSV como formato principal da CAT e preservar os arquivos ZIP oficiais.

## 6. Validação semântica

Oito competências selecionadas intencionalmente foram analisadas:

| Competência | Registros | Repetições integrais adicionais |
|---|---:|---:|
| 2024-01 | 44261 | 0 |
| 2024-09 | 3379 | 0 |
| 2025-01 | 7276 | 0 |
| 2025-06 | 214745 | 43 |
| 2025-11 | 205 | 0 |
| 2025-12 | 126 | 0 |
| 2026-01 | 53595 | 8 |
| 2026-05 | 214049 | 52 |
| **Total** | **537636** | **103** |

Percentual de repetições integrais adicionais: aproximadamente 0,0192%.

Domínios observados na amostra:

| Indicador | Registros |
|---|---:|
| Acidente típico | 385139 |
| Acidente de trajeto | 138612 |
| Doença | 13885 |
| Indicação de óbito | 2380 |

A amostra não é aleatória e os resultados não representam estimativas nacionais. Repetições integrais não serão automaticamente excluídas, pois a unicidade de negócio não foi comprovada.

## 7. Formatos observados

| Campo | Formato |
|---|---|
| CBO | 6 dígitos |
| CNAE | 4 dígitos |
| CID-10 | Letra e 2 ou 3 dígitos; 16 vazios na amostra |
| Identificador do empregador | 14 dígitos; não necessariamente CNPJ |
| Município do empregador | Código de 6 dígitos e descrição |
| Datas | dd/MM/yyyy |

Os códigos devem permanecer como STRING para preservar zeros à esquerda. Valores não classificados e marcadores de ausência devem ser tratados por campo.

## 8. Qualidade temporal

| Campo | Datas interpretadas | Não interpretadas |
|---|---:|---:|
| Acidente (cada ocorrência) | 537636 | 0 |
| Emissão CAT | 537636 | 0 |
| Nascimento | 537610 | 26 |
| Afastamento | 480038 | 57598 |
| Despacho benefício | 23 | 537613 |

A competência do arquivo não representa necessariamente o mês do acidente ou da emissão da CAT.

Exemplos observados:

- Arquivo 2025-06: 130297 registros com data de acidente posterior ao mês do arquivo.
- Arquivo 2026-05: 120772 registros com data de acidente posterior ao mês do arquivo.
- Arquivos 2025-11 e 2025-12: somente 205 e 126 registros, respectivamente.

Os volumes de publicação apresentam anomalias. A causa das diferenças e a sobreposição entre arquivos ainda não foram comprovadas. Datas não interpretadas podem representar marcadores de ausência, formatos não mapeados ou valores inválidos.

## 9. Decisões arquiteturais

1. Preservar os arquivos originais na Landing.
2. Preservar os 27 campos na Bronze.
3. Utilizar cabeçalhos técnicos únicos.
4. Manter os campos brutos como STRING.
5. Aplicar tipagem e normalização na Silver.
6. Integrar CNAE no nível de classe, validando a correspondência dos quatro dígitos.
7. Validar a correspondência dos códigos municipais de seis e sete dígitos e a cardinalidade dos relacionamentos.
8. Não excluir registros iguais automaticamente.
9. Utilizar a data do acidente para análises de ocorrência e separar a data de emissão da competência do arquivo.
10. Utilizar SHA-256, identificador do recurso e posição lógica do registro para rastreabilidade e idempotência técnica.
11. Controlar versões ativas das publicações, preservando o histórico.
12. Publicar apenas dados agregados adequados ou sintéticos no repositório público, sem registros individuais, identificadores de empregadores ou datas de nascimento.
13. Utilizar APIs JSON do IBGE e CSV da CAT no pipeline Medalhão com Delta Lake, Auto Loader, PySpark e SQL.

## 10. Limitações

- Ausência de identificador explícito da CAT.
- Unicidade dos acidentes não comprovada.
- Possível sobreposição entre competências.
- Ausência de exposição populacional e horas-homem trabalhadas (HHT).
- Ausência de custos financeiros por acidente.
- Ausência de dias perdidos explicitamente informados.
- Integridade referencial ainda não validada.
- Anomalias nos volumes de publicação.
- Validação semântica realizada por amostragem intencional.
- Possível truncamento de descrições.
- Cobertura incompleta do ano de 2026 no inventário.
- Equivalência CSV x JSON verificada apenas nos três pilotos.
- Aderência acadêmica da arquitetura híbrida sujeita aos requisitos do curso.

## 11. Conclusão

As fontes INSS e IBGE apresentam viabilidade técnica para a construção do MVP. A fase inicial de descoberta está concluída.

As pendências de qualidade serão tratadas por contratos de dados, testes e validações automatizadas durante a implementação. Os indicadores deverão distinguir contagens de registros, comunicações e acidentes distintos, conforme a evidência disponível.

A próxima fase contempla a especificação dos contratos, a documentação da arquitetura e a criação da infraestrutura do Unity Catalog.

## 12. Referências

- https://dadosabertos.inss.gov.br/
- https://servicodados.ibge.gov.br/
- https://cnae.ibge.gov.br/
- https://www.ibge.gov.br/explica/codigos-dos-municipios.php

Evidências de execução: notebook privado `00_data_discovery`, no Databricks, e relatórios compartilhados durante o desenvolvimento do projeto. As quantidades refletem os resultados observados em 09/12/2026, não uma nova consulta às fontes.
