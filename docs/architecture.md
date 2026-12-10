# Arquitetura do MVP acadêmico

API REST JSON IBGE / API CKAN + ZIP CAT -> Landing raw e prepared JSONL -> Auto Loader + Delta Bronze -> Silver SQL MERGE e PySpark -> Gold SQL. Dois Jobs parametrizados usam os mesmos cinco notebooks, com dependências sequenciais. Databricks Bundle target dev; Git develop -> PR -> main.

Catálogo `sst`; schemas landing, control, bronze, silver, gold; volumes gerenciados landing.raw_files, landing.prepared_files e landing.checkpoints. Caminhos separados por fonte/fatia/snapshot; checkpoint por fonte/fatia. A Landing guarda resposta original e manifesto com contagem/hash. O manifesto concluído torna a captura imutável. Não apagar checkpoints para corrigir falhas sem analisar estado de Bronze.

Bronze e Silver isoladas por fatia (ex.: ibge_municipios_raw_br e cat_raw_2024_01). Bronze é append-only; Silver MERGE por chave com versão crescente. Gold filtra o snapshot lógico exato. Registros removidos de um snapshot posterior não são contados na Gold dessa versão. Reexecutar uma versão antiga após nova versão Silver é bloqueado. A CAT mantém histórico técnico e não presume unicidade de acidentes.

A execução nacional IBGE é a trilha acadêmica de API JSON; parâmetro alternativo UF (ex.: 35) fornece fatia natural. CAT piloto de janeiro de 2024 usa a fonte já validada. A integração territorial candidata é executada quando a Silver nacional IBGE existe. Expansão para CNAE, snapshots de estados, manifesto Delta central, 34 competências e custos é posterior. Acesso aos microdados precisa ser restrito antes de uso corporativo. Não publicar dados ou credenciais.
