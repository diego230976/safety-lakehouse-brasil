# Dicionário de dados — MVP acadêmico
Versão 0.2.0 (proposta). Referência: Discovery de 09/12/2026.

## CAT
A Bronze mantém os 27 campos posicionais do `config/data_contracts.yml`, como STRING. Os nomes repetidos são diferenciados pela posição; as duas datas do acidente são comparadas, não descartadas na Bronze. A chave técnica usa SHA-256 do recurso, hash do ZIP e posição lógica do registro. `_record_hash` identifica conteúdo, não a ocorrência. `_snapshot_version` é a versão lógica da captura; `_pipeline_run_id` identifica a execução de extração original.

| Posição | Nome técnico | Silver piloto |
|---:|---|---|
| 1 | agente_causador | STRING |
| 2 | data_acidente_01 | DATE, data_acidente |
| 3 | cbo_codigo | STRING |
| 4 | cbo_descricao | somente Bronze |
| 5 | cid10_codigo | STRING |
| 6 | cid10_descricao | somente Bronze |
| 7 | cnae_codigo | STRING, 4 dígitos |
| 8 | cnae_descricao | STRING |
| 9 | emitente_cat | somente Bronze |
| 10 | especie_beneficio | somente Bronze |
| 11 | filiacao_segurado | somente Bronze |
| 12 | indicador_obito | BOOLEAN, desconhecido NULL |
| 13 | municipio_empregador | STRING, prefixo candidato |
| 14 | natureza_lesao | STRING |
| 15 | origem_cadastramento | somente Bronze |
| 16 | parte_corpo_atingida | STRING |
| 17 | sexo | STRING |
| 18 | tipo_acidente | STRING |
| 19 | uf_acidente | somente Bronze |
| 20 | uf_empregador | STRING, código candidato |
| 21 | data_afastamento | DATE, inválida NULL |
| 22 | data_despacho_beneficio | DATE, inválida NULL |
| 23 | data_acidente_02 | DATE |
| 24 | data_nascimento | somente Bronze restrita |
| 25 | data_emissao_cat | DATE |
| 26 | tipo_empregador | somente Bronze |
| 27 | cnpj_cei_empregador | somente Bronze restrita |

A Silver piloto minimiza dados individuais; a Bronze é a fonte de valores originais e metadados. Datas não interpretáveis não são zero. O nome da tabela inclui a fatia para isolamento acadêmico; o contrato 0.1.0 descreve a arquitetura-alvo consolidada, não o nome físico do piloto.

## IBGE municípios
Grão: município por fatia, chave estável `municipio_id` (7 dígitos, STRING). `municipio_nome`, `uf_id`, `uf_sigla`, `regiao_id`, `regiao_nome` são STRING. `content_hash` e `snapshot_version` são metadados. Usar hierarquia imediata/intermediária com fallback da microrregião. A versão é data lógica da captura, não data de atualização do IBGE. A resposta original fica no volume. Bronze mantém payload JSON por registro.
