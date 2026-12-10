# Evidências de validação acadêmica

Data: 10/12/2026. Escopo: IBGE nacional e CAT arquivo janeiro/2024; snapshot lógico `2026-12-10`. Evidências fornecidas pelo autor em capturas do terminal, SQL Editor e notebook `01_validacao_final_academica`. Resultados abaixo são transcrições agregadas, não execução independente.

## Execuções e infraestrutura

Dois Jobs Serverless, cinco tarefas em cada: setup, extract, bronze, silver, gold. As duas execuções de cada Job terminaram com `TERMINATED SUCCESS` na CLI. Duração observada: IBGE 124s e 102s; CAT 201s e 105s. Deploy inicial: 2 Jobs criados. Deploy corretivo: 1 arquivo enviado, 2 recursos inalterados. Commits observados: `389a923` (MVP) e `edefc82` (correção Gold). A entrega ainda requer a captura visual do grafo de tarefas verdes no Databricks, conforme orientação do curso.

Unity Catalog: `sst`, 3 volumes, 2 tabelas Bronze, 2 Silver e 6 Gold. Schema `control` criado, sem tabelas.

## Reconciliação quantitativa

| Fonte | Referência Discovery | Landing | Bronze | Silver | Gold (cada agregação) |
|---|---:|---:|---:|---:|---:|
| CAT | 44261 | 44261 | 44261 | 44261 | 44261 |
| IBGE | 5571 | 5571 | 5571 | 5571 | 5571 |

As contagens dos manifestos Landing foram recuperadas na quarta célula do notebook de validação, e as seis somas Gold coincidem com a Silver de cada fonte. As contagens de Discovery são referências obtidas nas consultas e no profiling anterior. As saídas individuais das tarefas podem complementar a evidência da conferência no momento da extração.

### Manifestos Landing — SHA-256 registrados

| Fonte | Arquivo original | Arquivo preparado |
|---|---|---|
| IBGE | `cf005d0277172793bc3c3409a926aeae307dff6a3468d75c7edf8ffb7b49cf7a` | `72a6b18e55991e616f8e0c355f7a0d18a709e1c14369bada0142080014aab6bc` |
| CAT | `40601098ffda51ccf7c07be7b7b9a497346959402c28b689ca1bf3d6474ae12e` | `30dfaabb1b4dd946144604f0b071d680ae9b912c7d9ea6a44c507213c054d55c` |

Os hashes acima são valores registrados nos manifestos lidos no Workspace, não uma recomputação independente dos arquivos nesta documentação.

### Conferência de todas as agregações

| Tabela Gold | Linhas agregadas | Soma de registros |
|---|---:|---:|
| `municipios_por_uf_br` | 27 | 5.571 |
| `municipios_por_regiao_br` | 5 | 5.571 |
| `cat_por_mes_tipo_2024_01` | 3 | 44.261 |
| `cat_por_classe_cnae_2024_01` | 626 | 44.261 |
| `cat_por_uf_empregador_2024_01` | 28 | 44.261 |
| `cat_integracao_territorial_2024_01` | 28 | 44.261 |

## Histórico Delta: idempotência

| Fonte | Versão | Origem | Inseridos | Atualizados | Excluídos |
|---|---:|---:|---:|---:|---:|
| CAT | 1 | 44261 | 44261 | 0 | 0 |
| CAT | 2 | 44261 | 0 | 0 | 0 |
| CAT | 3 | 44261 | 0 | 0 | 0 |
| CAT | 4 | 44261 | 0 | 0 | 0 |
| IBGE | 1 | 5571 | 5571 | 0 | 0 |
| IBGE | 2 | 5571 | 0 | 0 | 0 |
| IBGE | 3 | 5571 | 0 | 0 | 0 |
| IBGE | 4 | 5571 | 0 | 0 | 0 |

Versão 0: CREATE TABLE. Versões 2, 3 e 4 de cada tabela: zero alterações de destino com os mesmos dados. A Gold territorial foi corrigida intencionalmente entre as execuções; não se afirma identidade do conteúdo Gold antes e depois da correção.

## Data Quality — 15 verificações consolidadas

| Fonte | Regra | Esperado | Encontrado | Resultado |
|---|---|---:|---:|---|
| CAT | Chaves técnicas nulas | 0 | 0 | APROVADO |
| CAT | Contagem de referência | 44261 | 44261 | APROVADO |
| CAT | Datas de acidente não interpretadas | 0 | 0 | APROVADO |
| CAT | Divergências entre datas de acidente | 0 | 0 | APROVADO |
| CAT | Reconciliação Bronze × Silver | 44261 | 44261 | APROVADO |
| CAT | Reconciliação Silver × Gold territorial | 44261 | 44261 | APROVADO |
| CAT | Tipos de acidente fora do domínio | 0 | 0 | APROVADO |
| CAT | Chaves técnicas distintas | 44261 | 44261 | APROVADO |
| IBGE | Códigos municipais inválidos | 0 | 0 | APROVADO |
| IBGE | Contagem de referência | 5571 | 5571 | APROVADO |
| IBGE | Quantidade de UFs | 27 | 27 | APROVADO |
| IBGE | Quantidade de regiões | 5 | 5 | APROVADO |
| IBGE | Reconciliação Bronze × Silver | 5571 | 5571 | APROVADO |
| IBGE | Reconciliação Silver × Gold por UF | 5571 | 5571 | APROVADO |
| IBGE | Municípios distintos | 5571 | 5571 | APROVADO |

Política implementada na Silver: chaves nulas ou duplicadas fazem o Job falhar; IBGE falha por integridade inválida; CAT preserva linhas e sinaliza datas de ocorrência inválidas, divergência entre datas e tipo desconhecido, excluindo-as das Gold de ocorrência. CNAE fora do formato, indicador de óbito desconhecido e emissão inválida são reportados sem descarte automático. As contagens dessas últimas três regras não foram exibidas nas evidências recebidas; coletar a saída `DQ:` da tarefa Silver. As 15 verificações aprovadas não significam ausência absoluta de problemas ou acidentes duplicados na fonte.

## Integração territorial

Antes: 0 correspondências; depois: 44164 (99,7808%) candidatas, 97 (0,2192%) não confirmadas. Total preservado: 44261. Causa: regex da Silver esperava UF numérica; fonte apresentou nomes. A Gold corrigida resolve nomes, siglas e códigos usando a referência IBGE, exige concordância de prefixo e UF e preserva os não confirmados. O campo candidato numérico original da Silver não foi reescrito.

| UF | Registros candidatos |
|---|---:|
| SP | 15995 |
| MG | 4233 |
| PR | 3689 |
| RS | 3604 |
| SC | 3129 |
| RJ | 2989 |
| GO | 1236 |
| BA | 1199 |
| ES | 1043 |
| PE | 878 |

A quarta célula consolidou as saídas analíticas. O snapshot de ambas as fontes é `2026-12-10`. As 97 correspondências não confirmadas permanecem preservadas.

## Indicadores Gold observados

### CAT por tipo — janeiro de 2024

| Tipo | Registros | Participação |
|---|---:|---:|
| Típico | 33.636 | 75,99% |
| Trajeto | 10.017 | 22,63% |
| Doença | 608 | 1,37% |

### Top 10 códigos CNAE publicados

| Código | Registros |
|---|---:|
| 8610 | 4.718 |
| 4711 | 2.019 |
| 4930 | 1.319 |
| 1012 | 1.066 |
| 5611 | 866 |
| 4120 | 787 |
| 8411 | 729 |
| 1011 | 681 |
| 7820 | 674 |
| 8660 | 636 |

### Top 10 UFs publicadas do empregador (sem filtro de integração)

| UF | Registros |
|---|---:|
| SP | 15.995 |
| MG | 4.233 |
| PR | 3.689 |
| RS | 3.604 |
| SC | 3.135 |
| RJ | 2.989 |
| GO | 1.236 |
| BA | 1.199 |
| ES | 1.043 |
| PE | 878 |

### IBGE — municípios por região

| Região | Registros |
|---|---:|
| Nordeste | 1.794 |
| Sudeste | 1.668 |
| Sul | 1.191 |
| Centro-Oeste | 468 |
| Norte | 450 |

### IBGE — top 10 UFs por quantidade de municípios

| UF | Registros |
|---|---:|
| MG | 853 |
| SP | 645 |
| RS | 497 |
| BA | 417 |
| PR | 399 |
| SC | 295 |
| GO | 246 |
| PI | 224 |
| PB | 223 |
| MA | 217 |

Os rankings CNAE e UF são volumes absolutos de linhas publicadas, não taxas de incidência. Os códigos CNAE ainda não têm equivalência de classe validada. As 626 linhas Gold são agrupamentos por código publicado; não afirmar que todos os códigos são classes válidas. A contagem por UF publicada pode diferir da integração candidata (SC: 3.135 versus 3.129).


## Pendências para entrega e expansão

- Capturar o grafo de tarefas verdes dos Jobs e saídas Extract, Bronze, Silver e Gold, incluindo contagens de violação. As seis somas Gold e as contagens Landing já foram conferidas; preservar essas evidências.
- Publicar código e documentação revisados no GitHub; não publicar dados individuais, tokens, identificadores do Workspace ou capturas sem revisão.
- Registrar no formulário do curso o link público, API/pergunta, conferências, DQ, idempotência e dificuldades encontradas.
- O piloto não cobre todas as competências 2024–2026; CNAE completo, sobreposição de registros, 97 não confirmados e persistência da auditoria em `control` seguem pendentes para evolução.
