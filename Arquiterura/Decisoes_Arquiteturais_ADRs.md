# Decisões Arquiteturais

Apresentam-se a seguir as principais decisões arquiteturais adotadas para a Plataforma Web para Gestão de Atividades Complementares no IFBA, registradas no formato *Architecture Decision Records* (ADR). Cada ADR descreve o contexto, a decisão tomada e suas consequências (positivas e negativas).

---

## ADR-01: Adoção do estilo arquitetural N-Camadas

**Requisitos relacionados:** RNF21 (Modularidade), RNF22 (Cobertura de testes), RNF15 (Escalabilidade), RNF23 (Pilha tecnológica).

### Contexto
A plataforma é um sistema web tradicional, monolítico em termos de implantação inicial, com fluxos de uso bem definidos e domínios de negócio acoplados por regras institucionais (atividades, baremas, validações). A pilha tecnológica adotada (RNF23) é o ecossistema Spring, fortemente alinhado a uma organização em camadas. O RNF21 demanda separação clara de responsabilidades, e o RNF22 exige cobertura de testes automatizados de unidades de negócio e de integração.

### Decisão
Adotar o estilo arquitetural **N-Camadas**, organizando o sistema em quatro camadas principais (Apresentação, Controle, Serviço/Negócio e Persistência), complementadas por uma camada transversal de Infraestrutura para integrações externas. As dependências fluem estritamente de cima para baixo, e cada camada expõe interfaces que podem ser substituídas por objetos *mock* para fins de teste.

### Consequências

**Positivas:**
- Separação clara de responsabilidades, favorecendo a manutenibilidade e a evolução do código.
- Alta testabilidade da lógica de negócio, isolada das camadas de apresentação e persistência.
- Alinhamento natural com o ecossistema Spring, reduzindo a curva de aprendizagem e o esforço de configuração.
- Baixa complexidade operacional, adequada ao escopo e ao público-alvo iniciais.

**Negativas:**
- Maior verbosidade do código, com necessidade de definir DTOs e interfaces entre camadas, ainda que para operações simples.
- Risco de *anemia* do modelo de domínio, caso a lógica de negócio migre para a camada de serviço sem critério.
- *Overhead* de chamadas entre camadas, que, embora marginal nas cargas previstas, deve ser monitorado em operações sensíveis ao tempo de resposta (RNF12).

---

## ADR-02: Adoção do Spring Boot como *framework* de back-end

**Requisitos relacionados:** RNF23 (Pilha tecnológica), RNF21 (Modularidade), RNF22 (Cobertura de testes), e suporte a todos os RFs.

### Contexto
O RNF23 do documento de requisitos estabelece, como restrição tecnológica, a adoção do *framework* Spring Boot. Adicionalmente, o ecossistema Spring oferece módulos prontos para autenticação (Spring Security), persistência (Spring Data), tarefas agendadas (Spring Scheduler) e renderização de páginas (integração com Thymeleaf), todos relevantes para outros requisitos do sistema.

### Decisão
Adotar o **Spring Boot** como *framework* principal do *back-end*, com APIs internas seguindo o estilo arquitetural REST nas comunicações entre camadas e organização do código por convenção (*starters*, autoconfiguração e injeção de dependência).

### Consequências

**Positivas:**
- Acesso a um ecossistema maduro, com suporte nativo a injeção de dependência, configuração externalizada e autoconfiguração de componentes, o que acelera o desenvolvimento.
- Integração simplificada com Spring Security, Spring Data JPA, Thymeleaf e Spring Scheduler, reduzindo o esforço de *glue code*.
- Ampla documentação e comunidade ativa, mitigando riscos no *onboarding* e na resolução de problemas.

**Negativas:**
- Consumo de memória e de CPU mais elevado em relação a soluções mais enxutas, em razão da JVM e da inicialização do contexto Spring.
- Curva de aprendizagem inicial não trivial para configurações específicas, sobretudo de Spring Security.
- Risco de *lock-in* ao ecossistema Spring, dificultando eventual migração futura para outras tecnologias.

---

## ADR-03: Renderização *server-side* com Thymeleaf

**Requisitos relacionados:** RF09 (Painel de progresso), RNF17 (Responsividade), RNF12 (Tempo de resposta), RNF21 (Modularidade), RNF23 (Pilha tecnológica).

### Contexto
A plataforma destina-se a um público acadêmico interno e oferece, em sua maior parte, fluxos formulário-orientados (cadastros, submissões, validações), além de um painel de progresso (RF09) com indicadores agregados. Não há, no escopo atual, demanda por uma experiência *single-page application* (SPA) com interatividade rica em tempo real. A escolha de uma SPA introduziria a necessidade de manter, em paralelo, um *back-end* de APIs e um *front-end* cliente, ampliando a complexidade.

### Decisão
Adotar **Thymeleaf** como motor de *templates*, com renderização das páginas HTML no servidor, integrando-se naturalmente com Spring MVC e Spring Security. Eventuais elementos de interatividade no cliente (filtragens, gráficos do painel) serão implementados de forma localizada com JavaScript progressivo, sem comprometer o estilo de renderização *server-side*.

### Consequências

**Positivas:**
- Redução significativa da complexidade do projeto em relação a uma arquitetura SPA + API, com um único *deploy*.
- Integração simplificada com Spring Security (proteção contra CSRF, controle de acesso a páginas).
- Melhor previsibilidade do tempo de resposta inicial das páginas, pois não há *bootstrap* de *framework front-end* no cliente.

**Negativas:**
- Experiência de uso menos fluida em interações que exigiriam atualizações parciais frequentes da tela.
- Recargas completas de página podem ser percebidas como custosas em conexões lentas.
- Equipe precisa, ainda assim, lidar com JavaScript pontualmente, sem o ferramental moderno típico de uma SPA.

---

## ADR-04: PostgreSQL como sistema de gerenciamento de banco de dados relacional

**Requisitos relacionados:** RNF19 (Integridade ACID), RNF20 (*Backup* e recuperação), RF11 (Cadastro de baremas), RF12 (Edição com versionamento), RF15 (Validação de atividades), RNF23 (Pilha tecnológica).

### Contexto
O domínio do sistema é fortemente relacional: discentes, baremas (com categorias, subcategorias e limites), atividades, comprovantes e registros de validação possuem relacionamentos bem definidos e exigem integridade referencial. Operações como a validação em lote de atividades (RF15) e o versionamento de baremas (RF12) demandam transações com garantias ACID (RNF19). O RNF20 estabelece a necessidade de rotinas robustas de *backup* e recuperação.

### Decisão
Adotar o **PostgreSQL** como sistema de gerenciamento de banco de dados relacional. O acesso será mediado pelo Spring Data JPA, com mapeamento objeto-relacional via Hibernate. As migrações de *schema* serão controladas por uma ferramenta dedicada (por exemplo, Flyway) para fins de rastreabilidade.

### Consequências

**Positivas:**
- Garantia das propriedades ACID em todas as operações transacionais, atendendo ao RNF19.
- Alta confiabilidade e maturidade do PostgreSQL, com farto ferramental para *backup* e recuperação (RNF20).
- Recursos avançados (controle de concorrência multiversão, suporte a JSON/JSONB e *full-text search*) que conferem flexibilidade para evoluções futuras.

**Negativas:**
- Escalabilidade horizontal mais complexa que em bancos NoSQL, podendo exigir estratégias específicas (réplicas de leitura, particionamento) caso o volume de dados cresça expressivamente em decorrência do RNF15.
- A curva de *tuning* de desempenho e a administração operacional do SGBD demandam expertise.
- Rigidez de *schema* pode tornar mais custosas algumas mudanças no modelo de dados.

---

## ADR-05: Spring Security para autenticação e controle de acesso por perfil

**Requisitos relacionados:** RF03 (Autenticação), RF04 (Recuperação de senha), RNF01 (Autenticação segura), RNF02 (Controle de acesso por perfil), RNF03 (*Hash* de senhas), RNF05 (Proteção contra ataques comuns).

### Contexto
O sistema possui dois perfis principais com prerrogativas distintas (discente e coordenador) e um terceiro perfil de administrador para gestão de convites e configurações. O RNF02 exige que discentes não possam acessar funcionalidades de coordenadores e vice-versa. O RNF03 exige armazenamento de senhas em formato cifrado (*hash* com sal). O RNF05 exige proteção contra SQL Injection, XSS e CSRF. O RF04 prevê recuperação de senha por meio de *link* único e temporário enviado por e-mail.

### Decisão
Adotar o módulo **Spring Security** como base para autenticação, autorização baseada em perfis (*role-based access control*) e proteção contra os ataques comuns acima descritos. O armazenamento de senhas adotará algoritmo **BCrypt** com sal por usuário. Os *tokens* de recuperação de senha terão validade limitada e uso único, sendo invalidados após a redefinição.

### Consequências

**Positivas:**
- Cobertura ampla e padronizada das preocupações de segurança, com mecanismos prontos contra CSRF, fixação de sessão e cabeçalhos HTTP de segurança.
- Integração natural com Spring MVC e Thymeleaf, simplificando a aplicação de regras de autorização nas camadas de controle e apresentação.
- Uso de algoritmo de *hash* adequado (BCrypt), atendendo ao RNF03 sem reinventar mecanismos criptográficos.

**Negativas:**
- A configuração inicial do Spring Security é reconhecidamente complexa, com curva de aprendizagem expressiva para cenários menos triviais.
- Mudanças posteriores de política (por exemplo, adoção de SSO institucional) podem exigir refatorações relevantes.
- Em ambientes de testes, a presença ativa do Spring Security demanda configurações específicas para não interferir nos testes de integração.

---

## ADR-06: Armazenamento de comprovantes em repositório de arquivos dedicado, fora do banco de dados

**Requisitos relacionados:** RF05 (Cadastro de atividade com comprovante), RF16 (Visualização e *download* de comprovantes), RNF04 (Armazenamento seguro de documentos), RNF10 (*Upload* de até 10 MB), RNF13 (Desempenho).

### Contexto
Cada atividade complementar é acompanhada de um comprovante anexado pelo discente (RF05), com tamanho máximo de 10 MB (RNF10). Esses arquivos devem ser armazenados de forma segura e acessível somente a usuários autorizados (RNF04). Considera-se que armazenar tais arquivos diretamente no banco de dados relacional (em colunas *BLOB*) levaria a problemas de desempenho, ampliação significativa do tamanho dos *backups* (RNF20) e ineficiência na recuperação dos arquivos (RNF13).

### Decisão
Armazenar os comprovantes em um **repositório de arquivos dedicado**, externo ao banco de dados, mantendo no banco apenas os metadados (caminho lógico/identificador, *hash* de integridade, *content-type*, tamanho, data de *upload*, vínculo com a atividade). O acesso aos arquivos será mediado pela aplicação, que verificará as permissões do usuário antes de servir o arquivo, e os caminhos de armazenamento utilizarão identificadores não previsíveis para mitigar enumeração. A solução inicial poderá ser baseada em sistema de arquivos local controlado pela aplicação, com possibilidade de evolução para *object storage* (*S3-compatible*) sem alteração do contrato da camada de serviço.

### Consequências

**Positivas:**
- Melhor desempenho de leitura e escrita de arquivos em comparação à persistência em colunas *BLOB*.
- *Backups* do banco mais leves e ágeis (RNF20).
- Separação clara entre dados estruturados e binários, favorecendo a substituição futura da solução de armazenamento (por exemplo, migração para *object storage* em nuvem) sem impacto na lógica de negócio.
- Controle de autorização preservado, atendendo ao RNF04.

**Negativas:**
- Necessidade de coordenar dois mecanismos de *backup* e recuperação (banco e arquivos), o que aumenta a complexidade operacional.
- Risco de inconsistência entre metadados no banco e arquivos no repositório, exigindo rotinas de reconciliação.
- Restrição do tamanho máximo (RNF10) precisa ser validada em múltiplos pontos (cliente, controlador e infraestrutura subjacente), elevando o custo de implementação.

---

## ADR-07: Geração assíncrona de relatórios extensos

**Requisitos relacionados:** RF17 (Geração de relatórios), RNF12 (Tempo de resposta), RNF13 (Desempenho).

### Contexto
O RF17 prevê a geração de relatórios consolidados por discente, turma, categoria de atividade ou barema, exportáveis em PDF e/ou planilha. Em cenários institucionais, esses relatórios podem agregar grandes volumes de dados, com tempo de processamento incompatível com o tempo de resposta esperado em uma requisição HTTP síncrona (RNF12). O processamento síncrono levaria a riscos de *timeout* e a uma percepção pobre de desempenho (RNF13).

### Decisão
Realizar a **geração de relatórios extensos de forma assíncrona**, utilizando o agendador (Spring Scheduler) e/ou um mecanismo de fila de tarefas. A solicitação do coordenador retorna imediatamente, com identificador de execução, e o relatório torna-se disponível para *download* ao término do processamento, com notificação do usuário (vide ADR-08). Relatórios de pequeno volume continuarão sendo gerados de forma síncrona, conforme política de segmentação por estimativa de custo.

### Consequências

**Positivas:**
- Preservação do tempo de resposta da interface (RNF12), evitando bloqueios percebidos pelo usuário.
- Eliminação de *timeouts* de requisição em relatórios extensos, com maior confiabilidade do recurso (RNF13).
- Possibilidade de paralelizar a execução de relatórios e de aplicar políticas de prioridade.

**Negativas:**
- Aumento da complexidade arquitetural com a introdução de processamento assíncrono e do estado das tarefas (*pending*, *running*, *done*, *failed*).
- Necessidade de mecanismos de persistência de status e de retentativa em caso de falha.
- Experiência de uso descontínua, na medida em que o resultado não é imediato e demanda fluxo posterior de notificação e *download*.

---

## ADR-08: Sistema de notificações multi-canal com envio assíncrono

**Requisitos relacionados:** RF18 (Notificar usuário), RF10 (Submissão de atividades), RF15 (Validação de atividades), RNF12 (Tempo de resposta).

### Contexto
Diversos eventos do sistema (submissão de atividades pelo discente, conclusão de validação, devolução para correção, atualização de barema) demandam notificação dos usuários envolvidos. As notificações devem ocorrer por canais variados (notificações internas e e-mail, com possibilidade futura de *push* móvel). O envio síncrono no contexto da requisição original prejudicaria o tempo de resposta (RNF12) e tornaria a operação principal vulnerável a falhas no canal de envio.

### Decisão
Implementar um **módulo de notificações desacoplado**, exposto à camada de serviço por meio de uma interface única (*NotificationService*), e operado por *worker* interno que consome os eventos de notificação a partir de uma fila lógica em banco e os envia pelos canais apropriados (interno e SMTP). A composição da mensagem é feita por *templates* parametrizáveis e a entrega é registrada em histórico, com tratamento de falhas e *retries* configuráveis.

### Consequências

**Positivas:**
- A operação principal (por exemplo, validar atividade) é concluída sem aguardar a entrega da notificação, preservando o tempo de resposta (RNF12).
- O sistema tolera falhas transitórias do servidor SMTP, com *retries*.
- A interface única permite incorporar futuramente novos canais (*push*, SMS) sem reescrever os pontos de consumo.

**Negativas:**
- Aumento da complexidade do sistema com mais um módulo desacoplado e estado próprio (fila e histórico).
- Risco de duplicidade de envios em cenários de falha parcial seguida de *retry*, exigindo mecanismos de idempotência.
- Dependência operacional de um servidor SMTP externo, cuja indisponibilidade prolongada degrada o canal de e-mail (mitigada, em parte, pela notificação interna no próprio sistema).
