# CareerMatch AI

> Seu próximo passo começa aqui.

**Assistente de desenvolvimento de carreira centrado no candidato.** Versão candidata 1.0 (rc.8), em português.

[![CareerMatch CI](https://github.com/Saraingridsousa/CareerMatch-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Saraingridsousa/CareerMatch-AI/actions/workflows/ci.yml)

## Visão do produto

CareerMatch AI ajuda a interpretar requisitos de vagas, reconhecer evidências em currículos e planejar o desenvolvimento de competências. O projeto combina Python, processamento de linguagem natural, FastAPI, React e TypeScript; os modelos de IA são opcionais.

**[Demonstração pública](https://careermatch-ai-1osl.onrender.com/)** — Render Free, modo demonstração. O serviço pode entrar em repouso por inatividade. Use apenas dados fictícios. Use o botão *Explorar demonstração* para carregar o currículo e a vaga fictícios. O fluxo de exemplo produz índice ponderado de 67%, que não é uma probabilidade de contratação.

[Arquitetura e endpoints](docs/architecture.md) · [Checklist de release](docs/release-checklist.md) · [Histórico de CI e screenshots](https://github.com/Saraingridsousa/CareerMatch-AI/actions/workflows/ci.yml)

## Funcionalidades
- Importação de currículo PDF digital ou texto.
- Comparação contextual com descrição de vaga: requisitos, diferenciais, negações, aprendizado e evidências contraditórias.
- Busca semântica opcional com embeddings multilíngues locais, sem alteração automática do índice.
- Índice ponderado, exportação JSON e comparação de até três oportunidades por categoria.
- Revisão de currículo baseada em evidências, com identificação de títulos de seção e recomendações que preservam fatos.
- Exemplo fictício e coach de carreira com plano local de quatro semanas e complemento Gemini opcional.
- Simulador de entrevistas técnicas e comportamentais, com checklist local e feedback Gemini opcional.
- Kanban de candidaturas, favoritas e histórico de resumos em IndexedDB para visitantes.
- Login Google opcional com perfil e sincronização de registros em banco SQL; sem acesso à senha, Gmail ou Drive.
- Dashboard personalizado com métricas de registros reais, biblioteca de versões de currículo opt-in, análises detalhadas, planos e resumos de prática.
- Reescrita assistida por Gemini mediante autorização do trecho selecionado; perguntas técnicas contextualizadas.
- Navegação agrupada, preferência de tema persistente, gráficos reais da conta e notificações de ações.
- Quotas diárias persistentes por conta e globais para IA autenticada.

## Executar a interface Streamlit (alternativa)
Python 3.10+.

```bash
python -m venv .venv
# Ative o ambiente virtual antes de instalar:
pip install -r requirements.txt
streamlit run app.py
```

## IA opcional
Defina GEMINI_API_KEY e GEMINI_MODEL no ambiente do servidor. Nunca publique a chave. Com autenticação configurada, IA externa exige sessão válida e usa quotas SQL de tentativas (padrão: 10 por conta e 100 globais por dia UTC). Configure `CAREERMATCH_AI_ACCOUNT_DAILY` e `CAREERMATCH_AI_GLOBAL_DAILY`. O limite de curto prazo por processo continua ativo. O modo local sem autenticação mantém somente o limite por processo; não o exponha publicamente. Em hospedagem de modo completo, configure `CAREERMATCH_REQUIRE_AI_ACCOUNT=1` para bloquear IA se a autenticação estiver ausente. A demonstração pública sempre bloqueia IA externa. O coach envia somente nomes de competências do catálogo, status, pesos e horas de estudo, mediante consentimento. O simulador, mediante consentimento separado, envia a pergunta e a resposta escrita ao Gemini.

## Método e limites
Reconhecimento lexical com aliases, regras heurísticas de contexto e índice ponderado transparente. Negações, aprendizado e contradições reconhecidas não pontuam. As regras são conservadoras e podem produzir falsos positivos ou negativos; não identificam proficiência nem todos os requisitos. Embeddings locais são opcionais e sugerem evidências sem alterar o índice; o limiar ainda não foi calibrado com dados reais. PDF digital somente, sem OCR. Não é ferramenta de triagem de candidatos. O tracker usa IndexedDB no navegador para visitantes ou banco SQL por conta autenticada para dados de candidaturas e resumos salvos explicitamente; descrições completas e respostas não são armazenadas intencionalmente. O texto integral de currículos só é salvo com confirmação explícita em uma conta no modo completo (não na demonstração pública). O texto não é criptografado pela aplicação; configure proteção do banco e backups antes de permitir uso real. A API limita corpos de requisição, evita eco de entradas em erros de validação, aplica cabeçalhos de segurança e limita chamadas Gemini por processo e, no modo autenticado, por conta e orçamento global diário persistentes. O Docker executa como usuário não root. Para implantação pública, ainda são necessários HTTPS, limites de conexão e CPU/memória no proxy, isolamento do parser PDF, monitoramento sem conteúdo sensível e, para IA externa, validar autenticação, orçamento persistente e limites do provedor em produção.

## Testes
`python -m unittest -v`

Execute `python evaluate.py` para avaliar o motor contra 10 exemplos sintéticos anotados em português e inglês. O relatório mede a correspondência de rótulos/pesos e pontuações esperadas. São casos de regressão, não uma estimativa de precisão no mundo real; a avaliação com currículos reais anonimizados e a calibração dos embeddings continuam no roadmap.

## Roadmap
Calibração dos embeddings multilíngues e avaliação com dados anotados; extração estruturada de requisitos; refinamento do otimizador; avaliação técnica das entrevistas, validação real de autenticação Google e preparação de publicação.

## Interface React + FastAPI (v1.0.0-rc.8)

Em dois terminais, na raiz do projeto:

```bash
pip install -r requirements-api.txt
uvicorn api:app --reload
```

```bash
cd frontend
npm install
npm run dev
````

Abra http://localhost:5173. A API é encaminhada pelo proxy Vite. A interface inclui modo claro/escuro, dashboard, upload, evidências, exemplo fictício, exportação JSON e plano baseado em regras. O coach de carreira está disponível também na interface React.

## Career Tracker

Abra **Minhas candidaturas** para cadastrar vagas, favoritar e mover cartões entre etapas por arraste ou seletor. Salve explicitamente um resumo numérico da análise atual. IndexedDB mantém os registros de visitantes no perfil do navegador. Com login Google configurado, os registros da conta são sincronizados em banco SQL; os dados do visitante não são migrados automaticamente; não guarda textos de currículos, descrições nem respostas. Até 200 vagas e 200 resumos. Busque por cargo/empresa, edite os títulos e empresas, exporte JSON ou importe um backup validado (até 500 KB). A importação preserva registros existentes com o mesmo ID; não restaura currículos, planos ou respostas. Apague os registros pela interface. Não use títulos com informações sensíveis; dados locais não são criptografados pela aplicação.

## Conta Google (opcional)

Acesse **Minha conta** para entrar com Google. Na primeira autenticação, o perfil é criado a partir da identidade verificada. Candidaturas e resumos da conta são sincronizados separadamente dos registros de visitante. Sair revoga a sessão; excluir conta remove o perfil, sessões, tracker e biblioteca sincronizados. A configuração fica desativada por padrão. Consulte [Configuração de autenticação e banco](docs/google-auth.md). Não use um arquivo SQLite no sistema efêmero do host gratuito para contas reais.

## Biblioteca pessoal e dashboard

A pessoa autenticada vê indicadores calculados dos registros salvos, e pode importar vagas/resumos de visitante manualmente sem apagar o original. A biblioteca armazena até 10 versões de currículo (modo completo com consentimento), 30 análises detalhadas (competências, estados e pesos, sem texto), 30 planos de estudo com progresso e 30 resumos de entrevistas (contagens, sem respostas). Cada salvamento cria um registro; é possível carregar versões de currículo, concluir tarefas, excluir e exportar. O modo público não salva nem disponibiliza textos de currículo. A média de cobertura não mede evolução de proficiência. Consulte [notas de privacidade](docs/privacy.md).

## Coach de carreira

Abra **Coach de carreira** depois de informar o currículo e a vaga. Selecione de 1 a 20 horas semanais, gere um plano local de quatro semanas, marque atividades e exporte o plano em JSON. O progresso é mantido na página até ser salvo explicitamente na biblioteca da conta; o usuário pode continuar marcando atividades na biblioteca. Opcionalmente, configure `GEMINI_API_KEY` e `GEMINI_MODEL` no servidor, reinicie e autorize o envio dos nomes de competências, estados, pesos e orçamento de tempo. O currículo e a vaga completos não são enviados ao Gemini. Se o provedor falhar, o plano local permanece disponível. A configuração do Gemini não deve ser exposta em um serviço público sem proteção contra abuso e controle de custos.

## Simulador de entrevistas

Em **Simular entrevista**, gere até quatro perguntas técnicas baseadas nas competências reconhecidas da vaga e duas comportamentais. Responda, revise com o checklist local ou solicite feedback Gemini mediante consentimento individual. O Gemini recebe apenas a pergunta e a resposta; não inclua dados pessoais. O checklist local verifica aspectos superficiais de estrutura, não correção técnica. A IA pode errar e não atribui nota de seleção. Exporte a sessão em JSON antes de sair da página. A conta pode salvar um resumo com contagens de perguntas respondidas/revisadas, mas não os textos das respostas.

## Otimizador de currículo

Na interface React, informe currículo e vaga, abra **Otimizar currículo** e revise o texto em um editor separado. A revisão verifica títulos de seção reconhecíveis e recomendações por competência. O texto inicial é preservado. A reescrita opcional via Gemini envia apenas o trecho escolhido de até 1000 caracteres e a competência, mediante consentimento; a sugestão deve ser revisada e copiada manualmente, pois IA pode inventar informações. Exporte TXT ou utilize a impressão do navegador para salvar PDF. A revisão não certifica compatibilidade com ATS nem inspeciona o layout do PDF original.

## Comparação de oportunidades

Em **Comparar vagas**, use o currículo já importado e informe até três oportunidades. O dashboard apresenta a cobertura ponderada geral, requisitos e diferenciais, grupos de competências, distribuição de estados e lacunas. Grupos sem requisitos reconhecidos exibem N/A. É possível exportar o resultado em JSON. Os dados permanecem na memória da sessão e são descartados ao sair da página; o índice não é uma probabilidade de contratação.

## Busca semântica local (opcional)

O fluxo básico não precisa de um modelo de IA, chave externa ou conexão com serviços de terceiros. Para experimentar embeddings no back-end local:

1. Instale `pip install -r requirements-semantic.txt`.
2. Obtenha e revise um modelo Sentence Transformers multilíngue, por exemplo [paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2), em uma pasta local.
3. Defina `CAREERMATCH_EMBEDDING_MODEL` com o caminho da pasta. Reinicie o servidor.
4. Após uma análise, clique em **Buscar evidências relacionadas**.

O modelo é carregado apenas de arquivos locais, com código remoto desativado. Nenhum currículo é enviado a uma API de embeddings. A busca considera até 48 trechos do currículo e 30 competências sem evidência lexical, com similaridade de cosseno e limiar experimental de 0,55. Isso não prova a competência, não mede probabilidade e não modifica a pontuação. Sem modelo, a API retorna 503 e a análise básica continua disponível. O Docker padrão não inclui as dependências nem os pesos opcionais.

## Docker
`docker build -t careermatch .` e `docker run --rm -p 8000:8000 careermatch`. Abra http://localhost:8000.

## Publicação e operação

A imagem Docker inclui a interface React e a API no mesmo serviço. Use uma plataforma de contêineres com HTTPS, porta definida em `PORT`, limites de recursos, proxy com limite de requisições e verificação de `/api/health`. Para demo pública, mantenha Gemini e embeddings desconfigurados. Antes de expor modo completo, valide autenticação, quotas compartilhadas, isolamento de PDF e proteção do banco. O Kanban funciona localmente por navegador, sem cadastro, ou em banco SQL se o login Google estiver configurado. O serviço de demonstração foi criado no Render com deploy automático da branch main; GitHub Actions valida o código, não hospeda a API. Confira o status no Render após um push. O `render.yaml` oferece um Blueprint de serviço Docker no plano gratuito. No Render, conecte o repositório, escolha New > Blueprint e confirme o plano e os recursos antes de criar o serviço. O endereço será fornecido após a implantação. O plano gratuito pode suspender o serviço por inatividade.

O Blueprint ativa `CAREERMATCH_PUBLIC_DEMO=1`: PDF, embeddings e Gemini são bloqueados no servidor, independentemente das chaves configuradas. A interface orienta o uso de dados fictícios. Análise textual, revisão, comparação, plano local, entrevista local e tracker continuam disponíveis. Para testar localmente este modo, execute `docker run --rm -p 8000:8000 -e CAREERMATCH_PUBLIC_DEMO=1 careermatch`. O modo completo permanece disponível localmente sem essa variável. Na demo, o servidor limita a 120 requisições de processamento por minuto por processo e aplica um prazo total de 25 segundos de recebimento do corpo. Não é uma proteção completa contra abuso distribuído.

## CI
GitHub Actions executa testes Python, build TypeScript/Vite e testes de navegador Chromium via Playwright. Os testes de conta simulam a identidade Google e usam SQLite temporário. Um job adicional executa os testes de conta, biblioteca e quotas contra um PostgreSQL 16 descartável no CI; não é o banco de produção.  o teste de interface sincronizada simula a API. As capturas de tela desktop e mobile do exemplo fictício são exportadas como artefato `portfolio-screenshots` nas execuções do workflow. Para rodar os testes de navegador, instale as dependências Python, execute `npm install`, `npm run build` e `npx playwright install chromium` em `frontend`, depois `npm run test:e2e`. O Playwright inicia a API local com o build React. Para executar testes API localmente, instale também httpx.

## Smoke test da demonstração publicada

Em GitHub Actions, selecione **Smoke test public demo** e execute manualmente (`Run workflow`). O teste utiliza dados fictícios, verifica HTTPS, HTML, saúde, configuração, índice de 67% e bloqueio de PDF/embeddings/Gemini. Não modifica contas, banco, configuração ou faturamento. Não é executado periodicamente.

### Prévia do dashboard e piloto de contas (rc.8)

A página inicial inclui **Explorar dashboard**, uma prévia explicitamente fictícia, sem login, sem acesso a registros privados e sem persistência. O painel da conta real permanece separado. Contas HTTPS exigem ativação explícita (`CAREERMATCH_ACCOUNT_MODE=pilot` com lista de e-mails autorizados, ou `open` após revisão). A página Minha conta permite exportar perfil, tracker, biblioteca e contagens de IA, com confirmação. O modo demonstração exclui textos de currículo do export. O primeiro login real do piloto foi validado em dezembro de 2026.

### Conferir a versão publicada

Após o próximo deploy, consulte [API version](https://careermatch-ai-1osl.onrender.com/api/version) para identificar a versão em execução. O workflow manual **Smoke test public demo** aceita a versão esperada e testa saúde, análise, comparação, revisão, plano e entrevista local, além dos bloqueios de recursos. Execute somente após a atualização Live. O smoke test aceita 401 para exportação anônima quando a autenticação está habilitada e 503 quando desabilitada.

### Estado do piloto hospedado

Google OAuth e Neon PostgreSQL estão integrados; o primeiro acesso real foi confirmado. O piloto é restrito à lista de e-mails autorizados. A integração Gemini opcional está preparada para complementar planos com dados estruturados de competências, condicionada a chave configurada, autorização, quotas e consentimento. Na demonstração, entrevistas e reescrita com IA externa permanecem bloqueadas; PDF é permitido no piloto autenticado e embeddings continuam desativados. Use dados fictícios.

### RC.11 — qualidade do diagnóstico e do coach

O coach Gemini retorna JSON validado, com as três atividades e a entrega de cada uma das quatro semanas incorporadas diretamente aos cartões interativos. Foco e carga horária são definidos localmente; resposta inválida mantém o plano local. O catálogo textual foi ampliado com variantes reconhecíveis, sem inferir ferramentas por atividades relacionadas. A extração do PDF preserva seções e normaliza quebras simples de prosa; layouts em múltiplas colunas ainda exigem revisão. O piloto continua restrito; embeddings locais ainda não estão habilitados no Render. O envio de texto privado ao provedor continua bloqueado na demonstração.
