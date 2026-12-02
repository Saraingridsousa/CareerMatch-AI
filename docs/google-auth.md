# Login Google e persistência de contas

A autenticação é opcional. Sem configuração completa, a aplicação permite o modo visitante e o botão Google fica desativado. Para contas reais, use HTTPS e um banco persistente.

## 1. Google Cloud

Crie um projeto ou use um projeto próprio no [Google Cloud Console](https://console.cloud.google.com/auth/overview). Configure a tela de consentimento/branding e a audiência. Crie um cliente OAuth do tipo **Web application**. Cadastre exatamente a URI de redirecionamento:

- Desenvolvimento: `http://localhost:8000/api/auth/callback`
- Hospedagem: `https://careermatch-ai-1osl.onrender.com/api/auth/callback` (demonstração atual; não habilite contas reais sem revisar os controles e a política de privacidade)

Durante testes, adicione as contas de teste autorizadas conforme a audiência configurada. Revise a política de privacidade e os requisitos do Google antes de tornar o app disponível a todos.

## 2. Variáveis do servidor

```dotenv
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
CAREERMATCH_AUTH_SECRET=
CAREERMATCH_BASE_URL=http://localhost:8000
CAREERMATCH_DATABASE_URL=sqlite:///./careermatch.sqlite3
```

Gere o segredo de sessão com `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Não comite segredos. O exemplo SQLite é apenas para desenvolvimento local. Configure as variáveis no ambiente ou use `uvicorn api:app --env-file .env` com as dependências de dotenv instaladas. Para testar o fluxo local, execute o build React e acesse a mesma origem do back-end em http://localhost:8000.

## 3. Hospedagem

No Render, configure a URL HTTPS exata e as credenciais nas variáveis de ambiente. Para persistência de contas entre reinícios, use PostgreSQL durável, por exemplo uma URL no formato `postgresql+psycopg://...` com TLS conforme o provedor. Não publique a URL de conexão. O Render gratuito possui disco efêmero; o banco SQLite do contêiner não é apropriado. O Blueprint padrão não cria banco nem habilita login. Nenhum recurso pago é provisionado automaticamente.

## 4. Fluxo e privacidade

- OpenID Connect: escopos openid, email, profile. Não solicitamos Gmail/Drive.
- Código de autorização com state, nonce e PKCE; o servidor valida ID token com a biblioteca Google.
- Conta identificada pelo sub do Google, não pelo e-mail. Sessões de sete dias, tokens opacos em cookies HttpOnly, Secure em HTTPS, armazenamento de hash, revogação no logout.
- O tracker mantém registros separados por conta e usa revisão otimista para evitar sobrescrever alterações concorrentes.
- A conta armazena identificador Google, nome, e-mail e os registros que o usuário salva. A biblioteca sincroniza texto de currículo somente por ação explícita com consentimento no modo completo; não sincroniza descrição completa da vaga. Os dados do visitante ficam separados no navegador.
- A exclusão de conta remove perfil, sessões, tracker e biblioteca. Não exclui a conta Google. Backups do provedor seguem sua política de retenção.

## 5. Antes de lançar

Valide login/cancelamento/logout/exclusão, sessão expirada, dois usuários e dois dispositivos com credenciais reais e PostgreSQL. Verifique logs do proxy (não registrar query de callback), limites de requisições, política de privacidade e backups. Os testes automatizados simulam o Google e usam SQLite temporário; não substituem a validação externa.

## 6. Quotas de IA (modo completo)

Com a autenticação configurada, o Gemini exige conta válida, origem da aplicação e identidade da sessão. O banco registra tentativas diárias por conta e globalmente (padrões 10 e 100, dia UTC), sem armazenar o prompt. Configure `CAREERMATCH_REQUIRE_AI_ACCOUNT=1` em um serviço hospedado de modo completo; isso bloqueia chamadas de IA caso a configuração de login esteja incompleta. `CAREERMATCH_PUBLIC_DEMO=1` bloqueia Gemini independentemente da conta. O modo de desenvolvimento sem login usa apenas a proteção por processo. Validar PostgreSQL e o orçamento do provedor antes da publicação.

### Validação sem custos de hospedagem de banco

O job PostgreSQL do GitHub Actions usa um contêiner descartável, credenciais fictícias e schemas exclusivos por teste. Ele testa o SQL da biblioteca, sessões e quotas, não o Google real nem backups e TLS de produção. Não use um PostgreSQL de produção para `CAREERMATCH_TEST_POSTGRES_URL`: os testes criam e removem schemas próprios. O serviço Render Free continua sem banco de produção.

## 7. Piloto restrito de contas

Em uma origem HTTPS, credenciais por si só não habilitam contas: o padrão é `disabled`. Para um piloto autorizado, configure `CAREERMATCH_ACCOUNT_MODE=pilot` e `CAREERMATCH_PILOT_EMAILS` com uma lista de e-mails verificados separados por vírgula, diretamente no ambiente do servidor (não no repositório). A lista vazia desativa o login; remover um e-mail invalida o acesso às sessões existentes enquanto ele estiver fora da lista. Não use e-mails corporativos sem autorização. O modo `open` permite cadastro amplo somente quando configurado explicitamente em HTTPS; não o habilite antes da revisão de produção. Em localhost, o padrão com credenciais completas continua `open` para testes. Não foi ativado o piloto no Render. A demonstração continua bloqueando Gemini, PDF e embeddings.

## 8. Banco gerenciado externo (piloto)

O PostgreSQL Free do Render expira após 30 dias; não é adequado para guardar registros permanentes. Um PostgreSQL gerenciado gratuito, como Neon, pode ser conectado ao mesmo serviço Render. Crie um projeto dedicado no plano Free e mantenha as credenciais apenas nas variáveis de ambiente do Render. Para HTTPS, a aplicação agora rejeita SQLite e URLs PostgreSQL sem `sslmode=require`, `verify-ca` ou `verify-full`; prefira `verify-full` com validação de certificado conforme o provedor. `require` exige transporte criptografado, mas não equivale à verificação completa da identidade do servidor. O pool do PostgreSQL é limitado a 3 conexões persistentes e 2 adicionais por processo; conexão e espera do pool têm limites de 8 segundos. Não habilite o modo piloto antes de testar a conexão, revisar a política de privacidade e configurar credenciais OAuth. Nenhum banco externo foi criado nesta etapa.

### Privilégios mínimos no Neon

O projeto dedicado CareerMatch AI usa PostgreSQL 16 e um usuário de aplicação read/write, sem associação a neon_superuser. O esquema é provisionado separadamente pelo proprietário. Configure CAREERMATCH_DB_INITIALIZE=0 para verificar as cinco tabelas existentes sem executar DDL. Alterações futuras de esquema devem ser aplicadas pelo proprietário antes do deploy. Não use a credencial administrativa na aplicação. A configuração do banco não ativa login: mantenha CAREERMATCH_ACCOUNT_MODE=disabled até a autorização e validação do piloto.

### Verificar Render → Neon

Com o banco previamente criado e `CAREERMATCH_DB_INITIALIZE=0`, ative `CAREERMATCH_DB_CHECK_ON_START=1`. O servidor consulta as cinco tabelas sem ler registros ou executar DDL. Os logs de inicialização mostram somente `CareerMatch database startup check: OK` ou `FAILED`. A demonstração permanece disponível mesmo se a conexão falhar. O check não é um keep-alive periódico e não prova o fluxo OAuth.

### Limites e segurança do fluxo OAuth

O início e callback do Google compartilham um limite de 60 solicitações por minuto por processo, separado da demonstração; não é proteção distribuída nem por usuário. O callback rejeita parâmetros excessivos e a busca de certificados tem timeout. O login rotaciona a sessão e revoga a sessão anterior na mesma transação. A validação de nonce, e-mail verificado, cookie HTTPS, revogação e limites tem testes automatizados. O Render → Neon já retornou startup check OK; Google real ainda depende das credenciais e do piloto.

## 9. Piloto Gemini no plano gratuito

O modo demonstração bloqueia embeddings e reescrita com IA; upload de PDF exige autorização na lista piloto. A opção `CAREERMATCH_PILOT_AI=1` permite somente o complemento do coach, exclusivamente com sessão de conta na lista CAREERMATCH_PILOT_EMAILS, chave e modelo configurados e consentimento explícito. Sem essas condições, a API bloqueia a chamada. O visitante não tem acesso ao Gemini. Apenas competências do catálogo, estados, pesos e horas são enviados. No plano gratuito, o provedor pode usar entradas e saídas para melhorar seus produtos; use apenas dados fictícios. Consulte https://ai.google.dev/gemini-api/docs/pricing e confirme Free no AI Studio. Configure `CAREERMATCH_AI_ACCOUNT_DAILY=3` e `CAREERMATCH_AI_GLOBAL_DAILY=5` como limites iniciais de tentativas UTC. Não ative faturamento; limites da aplicação não são uma garantia financeira do provedor. O modelo sugerido é gemini-3.1-flash-lite, sujeito à disponibilidade da conta. O teste real depende de chave criada no AI Studio, inserida diretamente no ambiente do Render. Não envie a chave pelo chat nem ao GitHub.

## Cadastro aberto na RC.12

CAREERMATCH_ACCOUNT_MODE=open libera cadastro com identidade verificada pelo Google, sem exigir inclusão na lista piloto. Mantenha CAREERMATCH_PILOT_EMAILS para controlar PDF e coach Gemini; não é uma lista de acesso ao login no modo open. No Google Auth Platform, confirme público externo e status Em produção. O Google pode exigir etapas adicionais de verificação. Use apenas dados fictícios nesta demonstração.
