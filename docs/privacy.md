# Notas de privacidade — versão candidata

Documento técnico preliminar, não uma política de privacidade publicada nem declaração de conformidade legal. Antes de oferecer contas reais, o responsável pelo serviço deve definir identificação e contato do controlador, base legal, prazos de retenção, provedores, transferências internacionais, direitos e procedimento de atendimento.

## Dados e finalidades

- Visitante: IndexedDB mantém títulos de vagas, empresas, etapas, favoritas e resumos numéricos no navegador. O texto enviado para análise é processado no servidor, não automaticamente persistido.
- Conta: identificador Google, nome, e-mail verificado, hash de sessão e registros de carreira salvos explicitamente. Não há acesso ao Gmail, Drive ou senha.
- Biblioteca: análises contêm nomes de competências, estados e pesos; planos contêm atividades e progresso; entrevistas contêm apenas contagens; versões de currículo armazenam texto integral somente com ação explícita no modo completo. O banco não recebe descrições completas de vagas ou respostas de entrevista por esse mecanismo. Evite dados sensíveis nos títulos e textos.
- IA externa: desativada no modo público. No modo completo, o coach pode enviar competências/estados/tempo; a entrevista, pergunta e resposta selecionadas; a reescrita, trecho escolhido e competência. Cada ação exige consentimento específico e a saída não deve ser tratada como verdade verificada.

## Controle do usuário

Registros podem ser exportados ou removidos na interface. Excluir conta remove perfil, sessões, tracker e biblioteca do banco ativo. Backups e logs de infraestrutura dependem de configuração do provedor; definir retenção antes do lançamento. O aplicativo não implementa criptografia de conteúdo no banco. Ativar TLS, acesso mínimo, backups protegidos e monitoramento antes de aceitar currículos reais. IA externa autenticada conta tentativas em quotas SQL diárias por conta e globais; não guarda conteúdo nos contadores. Contadores antigos são removidos nas próximas reservas; exclusão da conta remove seu contador individual, e o contador global agregado permanece até a limpeza. Antes de habilitar IA em hospedagem de modo completo, valide quotas, custos e segurança no provedor. A demo deve utilizar dados fictícios.

Na demonstração pública, não importe dados corporativos ou pessoais reais. Os backups JSON do Kanban contêm títulos, empresas e resumos e não são criptografados pelo aplicativo; armazene-os em local apropriado. A importação valida campos e preserva registros com IDs existentes.

Contas HTTPS ficam desabilitadas por padrão. Um piloto opcional exige lista de e-mails verificados; a lista deve ficar nas variáveis privadas do servidor, nunca no código. Revise e autorize o tratamento de dados de identidade antes de habilitar qualquer conta real.

A exportação da conta reúne perfil, candidaturas, biblioteca e contagens de tentativas de IA em JSON. Não inclui credenciais, hashes de sessão nem identificadores internos do Google. No modo demonstração exclui textos de currículos armazenados. O arquivo pode conter dados pessoais e não é criptografado; não é um formato de importação automática da conta inteira.

Contas hospedadas exigem PostgreSQL e TLS explícito; prefira verificação completa do certificado do banco. O pool limita conexões e SQLAlchemy oculta parâmetros de consulta em erros. Isso não constitui criptografia de conteúdo em repouso nem comprovação de conformidade.

No piloto gratuito do Gemini, somente o complemento do coach pode ser habilitado para contas autorizadas. A revisão de entrevistas e a reescrita externas permanecem bloqueadas na demonstração. O plano gratuito do Google pode utilizar entradas e saídas para aprimorar produtos; utilizar apenas dados fictícios. Nenhum texto de currículo, vaga ou resposta de entrevista é enviado pelo coach.

A opção CAREERMATCH_PILOT_PDF=1 permite importação de PDF apenas no piloto autenticado: validação antes da leitura do corpo, limite de 5 MB e 30 páginas, extração em subprocesso com prazo de 10 segundos e um processamento por vez. No Linux, também há limites de CPU e memória. O arquivo não é armazenado permanentemente; o multipart pode utilizar arquivo temporário, fechado após a extração. Nenhum envio automático ao Gemini. A demonstração continua destinada a dados fictícios.

Na RC.11, as respostas Gemini para o coach são tratadas como JSON, validadas e apresentadas como texto nos cartões de estudo, sem HTML bruto. Os dados enviados continuam limitados às competências do catálogo, seus estados, prioridades e foco/carga de cada semana.
