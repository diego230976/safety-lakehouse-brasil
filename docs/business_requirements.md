# Safety Lakehouse Brasil — Requisitos de negócio e de entrega

- Versão: 0.1.0
- Data: 10/12/2026
- Status: proposta para implementação e validação
- Escopo-alvo: Brasil, 2024–2026
- Prazo acadêmico indicado no material da aula 4: 11/12/2026

## 1. Objetivo e pergunta de negócio

Construir um Lakehouse nacional de Segurança e Saúde do Trabalho (SST), no Databricks Free Edition, que transforme dados públicos em informações rastreáveis para apoiar a prevenção de acidentes e, futuramente, a gestão de custos.

**Pergunta principal:** quais atividades econômicas, localidades e tipos de ocorrência concentram os registros CAT disponíveis, e quais padrões podem orientar prioridades preventivas de uma empresa?

**Pergunta de apoio, respondível diretamente pela API JSON do IBGE:** como os municípios brasileiros se distribuem por UF e região, e como estruturar uma referência territorial consistente para integrar registros de SST?

O produto não pretende medir causalidade, prever acidentes individuais ou provar redução de custos apenas com dados públicos.

## 2. Usuários e decisões apoiadas

| Público | Decisão apoiada |
|---|---|
| SST / SESMT | Priorizar investigação, treinamentos e controles por perfil de ocorrência |
| Gestores operacionais | Investigar concentrações de registros por atividade e território |
| Diretoria | Acompanhar tendências, cobertura e qualidade das informações |
| Finanças | Avaliar custos e oportunidades preventivas quando houver dados internos |
| Engenharia de dados | Operar, reprocessar e auditar o pipeline |
| Avaliador acadêmico | Verificar a execução, os contratos e as decisões de engenharia |

## 3. Escopo e fontes

| Fonte | Papel | Evidência do Discovery |
|---|---|---|
| INSS / CKAN CAT | Registros publicados de comunicações de acidentes | 34 arquivos, 1.939.739 linhas |
| IBGE / Estados | Referência de UFs e regiões | 27 registros |
| IBGE / Municípios | Referência territorial | 5.571 registros |
| IBGE / CNAE subclasses | Referência de atividades econômicas | 1.332 registros |

As quantidades são observações de dezembro de 2026, não limites nem metas fixas de ingestão. O escopo de arquivos CAT é 2024–2026; o escopo de ocorrência será aplicado separadamente na Silver/Gold. Novembro e dezembro de 2026 não estavam localizados no inventário usado. A ONU fica fora do MVP por falta de registros brasileiros no período consultado.

Referências técnicas: `config/sources.yml`, `config/data_contracts.yml` e `docs/data_discovery.md`.

## 4. Entrega acadêmica: requisitos e critérios de aceitação

Base: página `docs/projeto-final.html` do repositório Lakehouse Sísmico fornecido nas aulas, seção 03, e transcrição da quarta aula (02/12/2026). A página escrita é adotada como referência mais conservadora quando a fala permite alternativas. Os itens abaixo ainda precisam de evidências de execução.

| ID | Requisito | Critério de aceitação |
|---|---|---|
| AC-01 | API pública JSON, pergunta de negócio, fatia natural e ID estável | Documentar API e pergunta; executar uma fatia JSON com chave estável e versão definida |
| AC-02 | Unity Catalog próprio | Catálogo `sst`, schemas Bronze/Silver/Gold e volume Landing acessíveis |
| AC-03 | Extração e conferência | Arquivos organizados em volumes; contagem de resposta/recurso reconciliada com Landing e Bronze |
| AC-04 | Bronze parametrizada | Um notebook reutilizável por widget; caminho e tabela determinados por parâmetros validados, com checkpoint isolado |
| AC-05 | Silver com contrato | CREATE TABLE explícito, comentários nas colunas, tipos, grão, escopo com contagens e MERGE condicionado à versão |
| AC-06 | Idempotência | Repetir o MERGE com a mesma entrada e demonstrar zero linhas inseridas/atualizadas/removidas |
| AC-07 | Qualidade na Silver | No mínimo três regras justificadas pelo Discovery, contagem de violações e tratamento documentado |
| AC-08 | Gold SQL | Pelo menos duas tabelas respondendo perguntas; CREATE OR REPLACE, COMMENT e reconciliação com Silver |
| AC-09 | GitHub e versionamento | Repositório público com notebooks, YAML do bundle, commits incrementais e código final na main via PR |
| AC-10 | Job no bundle | Parâmetros no Job e nas tasks, depends_on, deploy e execução completa com todas as tasks verdes |
| AC-11 | README reproduzível | API, perguntas, arquitetura, grão, chave, versão, escopo e instruções de execução |
| AC-12 | Proteção de credenciais | Nenhuma chave/token no código ou histórico; usar secrets quando necessário |
| AC-13 | Evidências da entrega | Link, API/pergunta, reconciliações, segundo MERGE sem alterações, DQ, print do Job e relato de bloqueios |

O material escrito exige MERGE condicionado à versão, embora a fala da aula 4 mencione liberdade de método de gravação. Adotaremos o requisito escrito para reduzir risco de avaliação. O material escrito exige resposta JSON e recomenda milhares de registros em vez de milhões para caber na cota do Free Edition.

## 5. Estratégia de implementação prioritária (proposta)

A CAT usa API CKAN para metadados, com registros distribuídos em ZIP. Seu JSON interno contém chaves repetidas e não é uma resposta direta de registros JSON da API. Não há garantia de que esse caminho isolado cumpra o requisito acadêmico AC-01.

- Primeiro, provar uma trilha completa com API REST JSON do IBGE (municípios por UF como fatia proposta), usando o ID municipal oficial como chave. Validar a consulta por UF e sua contagem antes da implementação; a consulta nacional já foi testada no Discovery.
- Usar a data/versão estável do snapshot lógico e hash de conteúdo para o controle de versão, sem gerar uma nova versão ao reprocessar bytes idênticos. Se não houver atualização fornecida pela API, documentar o critério adotado e impedir que versões antigas sobrescrevam novas.
- Construir duas tabelas Gold da trilha de referência territorial: municípios por UF e municípios por região. São indicadores de cobertura territorial, não de risco ou de acidentes.
- Em paralelo conceitual, manter CAT como fonte central do produto de SST: começar com uma competência piloto parametrizada, expandir em lotes até o escopo 2024–2026 após medir a cota. A ingestão de CNAE e os cruzamentos seguem o mesmo contrato de qualidade.
- Só declarar o MVP integrado de SST entregue quando a CAT estiver efetivamente processada até a Gold e reconciliada. A trilha IBGE isolada é uma entrega técnica parcial em relação ao objetivo principal de SST.

Essa priorização não altera o escopo-alvo nacional, nem pressupõe que o professor aceite a CAT como única API do projeto. Confirmar eventuais orientações posteriores à aula 4 na plataforma, inclusive prazo e aceitação da combinação de fontes.

## 6. Requisitos funcionais de SST

| ID | Requisito | Aceitação |
|---|---|---|
| RF-01 | Ingestão CAT por competência | Descoberta CKAN, ZIP original, SHA-256, preparação CSV com 27 campos preservados e número lógico de linha |
| RF-02 | Ingestão das referências IBGE | Resposta JSON original, chave estável, snapshot versionado, dimensões tipadas |
| RF-03 | Controle de publicações | Competência ausente não vira zero; versão revisada não é somada à anterior; manifesto e trilha de auditoria |
| RF-04 | Tipagem de datas e códigos | Datas dd/MM/yyyy interpretadas com validação; códigos STRING; valores brutos preservados |
| RF-05 | Integração econômica | CNAE CAT de quatro dígitos mapeado para classe IBGE validada, sem multiplicar linhas |
| RF-06 | Integração territorial | Código municipal CAT de seis dígitos mapeado para referência IBGE validada, com conferência de UF e sem multiplicar linhas |
| RF-07 | Integridade dos registros | Chave técnica determinística por recurso, versão e posição; não excluir repetições de conteúdo sem regra comprovada |
| RF-08 | Análise temporal | Separar ocorrência, emissão, competência e ingestão; comparar períodos equivalentes e explicitar cobertura |
| RF-09 | Indicadores de SST | Gold agregada por ocorrência, tipo, território e atividade, com totais reconciliados e unidades explícitas |
| RF-10 | Governança | Dados individuais restritos; somente código e resultados agregados seguros/sintéticos no GitHub |

## 7. Indicadores Gold de SST propostos

Todos os indicadores desta etapa contam registros CAT publicados na versão ativa, não acidentes distintos comprovados. A possível sobreposição entre competências deve ser medida e divulgada; até resolvê-la, não interpretar volumes como incidência real.

| Tabela Gold proposta | Pergunta | Métrica e dimensões |
|---|---|---|
| `cat_por_mes_tipo` | Como se distribuem os registros ao longo do tempo? | COUNT por mês da ocorrência e tipo; cobertura e registros sem data em controle separado |
| `cat_por_classe_cnae` | Quais classes concentram registros? | COUNT por classe e período; manter categoria sem correspondência |
| `cat_por_uf_empregador` | Onde se concentram os registros por local do empregador? | COUNT por UF e período; não confundir com local do acidente |
| `cat_perfil_preventivo` | Quais agentes, lesões e partes do corpo aparecem mais? | COUNT e participação percentual por categorias selecionadas |
| `cat_indicacao_obito` | Qual a proporção de registros com indicação de óbito? | COUNT de Sim / COUNT de Sim e Não; divulgar denominador e desconhecidos |

Para cada tabela, definir grão, filtro, denominador quando aplicável e consulta de reconciliação. Não afirmar maior risco de um setor apenas pelo maior volume de CAT: falta a população exposta.

## 8. Evolução corporativa e financeira

| Indicador futuro | Fórmula conceitual | Fonte complementar necessária |
|---|---|---|
| Frequência de acidentes | Eventos elegíveis × fator / HHT | Eventos internos únicos e horas-homem trabalhadas |
| Incidência | Eventos elegíveis × fator / trabalhadores expostos | População exposta compatível com período e segmento |
| Gravidade | Dias perdidos/debitados conforme metodologia × fator / HHT | Afastamentos, dias e HHT |
| Custo médio | Custos atribuíveis / acidentes elegíveis | Custos internos e identificação dos eventos |
| Economia estimada | Custo contrafactual estimado − custo observado | Baseline comparável, exposição e método de avaliação |
| ROI preventivo | (Benefício atribuível − investimento) / investimento | Custos de ações, benefícios atribuíveis e avaliação |

Os fatores e critérios de inclusão serão definidos em contrato de métricas futuro. Os dados públicos atuais não sustentam essas taxas nem estimativas financeiras isoladamente. Integrar futuramente dados de RH, SST, folha, afastamentos, treinamento, exposição e custos com autorização e controle de acesso. Uma redução de gastos não é garantida pelo Lakehouse.

## 9. Requisitos não funcionais

| ID | Requisito | Aceitação |
|---|---|---|
| RNF-01 | Reprodutibilidade | Código versionado, parâmetros declarados, dependências e passos documentados |
| RNF-02 | Rastreabilidade | Recurso, arquivo, hash, linha, execução e versão recuperáveis |
| RNF-03 | Idempotência | Reprocessamento de mesma versão não duplica registros ou altera Silver |
| RNF-04 | Segurança | TLS habilitado, segredos fora do Git, acesso restrito a dados individuais |
| RNF-05 | Eficiência | Processamento em lotes, limites de download, checkpoint por fonte/fatia e respeito à cota |
| RNF-06 | Observabilidade | Contagens por camada, erros, regras DQ, status de execução e registros rejeitados |
| RNF-07 | Isolamento | Catálogo `sst` separado de `sismos`; deploy no target `dev` antes de outros ambientes |
| RNF-08 | Transparência | Cobertura, limitações, dados ausentes e resultados não comprovados explicitados |

## 10. Critérios iniciais de qualidade

- CAT: 27 campos por linha e cabeçalho esperado (falhar/quarentenar arquivo divergente); duas datas de acidente iguais (sinalizar divergência); data de ocorrência interpretável e domínio do tipo de acidente (sinalizar e excluir de agregações incompatíveis, com reconciliação); versão ativa e chave técnica únicas (falhar em duplicação técnica).
- IBGE: chave municipal não nula e única por snapshot ativo; código com formato esperado após validação da fonte; associação de UF válida e coerente com a fatia; registros inválidos ficam sinalizados ou em quarentena com contagem explícita.
- Integrações: validar unicidade da dimensão e cardinalidade many-to-one antes de JOIN; manter não correspondentes e registrar cobertura; conferir total antes/depois.
- Não classificar data posterior à competência como erro por si só: essa condição ocorreu nos arquivos observados. Investigar datas sentinela, sobreposição e descrições possivelmente truncadas.

As regras serão detalhadas em `docs/data_quality.md` e implementadas/testadas antes da aprovação. Não há validações automatizadas em produção neste momento.

## 11. Definição de pronto e sequência de trabalho

1. Revisar configurações e contratos, acrescentar especificação IBGE e documentar arquitetura mínima.
2. Criar infraestrutura Unity Catalog e executar uma fatia JSON pequena da fonte IBGE.
3. Implementar Landing, Bronze parametrizada, Silver e duas tabelas Gold; testar reconciliações e segundo MERGE.
4. Implementar e testar Job do bundle; documentar README; versionar em commits pequenos; abrir PR para main.
5. Integrar CAT piloto até Gold e expandir a cobertura por lotes conforme recursos disponíveis.
6. Entregar evidências reais, declarando o que não estiver concluído; evoluir para benchmarking e inteligência financeira.

A aprovação acadêmica depende dos critérios AC e das orientações do curso. Não confundir arquivos de configuração existentes com pipeline executado. Não publicar microdados, identificadores de empregadores, datas de nascimento ou segredos.

## 12. Referências e decisões pendentes

- Material didático: `lakehouse-sismico-main.zip`, `docs/projeto-final.html`, seções 01–05, versão disponibilizada em 02/12/2026; transcrição `Aulas ao Vivo Turma 1 - Pleno_Aulas 1+2+3+4.txt`, aula 4.
- Evidências próprias: `docs/data_discovery.md`; notebook exploratório privado `00_data_discovery`.
- INSS: https://dadosabertos.inss.gov.br/
- IBGE: https://servicodados.ibge.gov.br/

Pendências: verificar orientações da aula de dúvidas de 09/12, consultar/fatiar municípios por UF, formalizar contratos IBGE, confirmar chaves e versões, validar integração geográfica e econômica, investigar sobreposição CAT, medir capacidade Free Edition e concluir pipeline. As metas, fórmulas e tabelas propostas não são resultados já entregues.
