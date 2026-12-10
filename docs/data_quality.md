# Qualidade, reconciliação e critérios de aceitação

## Regras implementadas no piloto
| Etapa | Regra | Ação |
|---|---|---|
| Extração | HTTP válido, ZIP limitado, cabeçalho exato e 27 campos CAT | falhar antes de publicar manifesto |
| Landing/Bronze | contagem, checksum e ausência de dados resgatados | falhar se divergente |
| Silver ambas | chave técnica/municipal não nula e sem repetição | falhar |
| Silver IBGE | ID de 7 dígitos e nome presente | falhar |
| Silver IBGE | UF válida, prefixo coerente, região e sigla válidas, fatia correta | falhar |
| Silver CAT | datas de ocorrência válidas, datas repetidas iguais, tipo conhecido | marcar e excluir dos KPIs de ocorrência |
| Silver CAT | CNAE de 4 dígitos, óbito conhecido, emissão válida | reportar quantidade; preservar |
| Silver ambas | MERGE por chave e versão; segundo MERGE com zero alterações | falhar se não idempotente |
| Gold | soma reconciliada com população Silver elegível | falhar se divergente |
| Integração territorial piloto | prefixo IBGE único, LEFT JOIN com código UF candidato | falhar se multiplicar; informar não confirmados |

Regras de DQ imprimem contagens agregadas, sem mostrar linhas pessoais. Os marcadores sentinela e sobreposição entre competências permanecem pendentes. Não há eliminação automática de linhas idênticas. O piloto CAT processa uma competência por Job, não consolida diferentes competências. Nenhum dado real foi executado neste pacote local.
