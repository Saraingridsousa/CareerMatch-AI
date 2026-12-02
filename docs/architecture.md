# Arquitetura — CareerMatch AI

## Componentes

```mermaid
flowchart LR
    User["Candidato"] --> UI["React + TypeScript"]
    UI --> DB["IndexedDB (visitante)"]
    API --> Accounts["Contas e sessões SQL"]
    API --> Quotas["Quotas SQL de IA autenticada"]
    Accounts --> Google["Google OpenID Connect"]
    UI --> API["FastAPI"]
    API --> Engine["Motor lexical contextual"]
    API --> Review["Revisão de currículo"]
    API --> Analytics["Comparação de vagas"]
    API --> Coach["Plano e entrevistas locais"]
    API -. "Modo completo" .-> PDF["pypdf"]
    API -. "Opcional, local" .-> Embed["Sentence Transformers"]
    API -. "Consentimento + modo completo" .-> Gemini["Gemini"]
```

- **Interface:** Vite, componentes React, CSS responsivo. O visitante não requer cadastro; conta Google é opcional.
- **API:** recebe texto limitado, responde JSON, não persiste entradas automaticamente; a biblioteca salva currículos somente por ação explícita no modo completo.
- **Motor:** pesos 2 para requisitos e 1 para diferenciais, com evidência textual e estados de cautela.
- **Embeddings:** similaridade de cosseno opcional; sugestões não alteram o índice. Não há validação de qualidade em dados reais.
- **IA generativa:** opcional, consentimento por ação, chaves no ambiente do servidor. O plano local permanece disponível.
- **Persistência:** IndexedDB no perfil do navegador para visitantes; banco SQL isolado por conta autenticada para sincronizar títulos, empresas, etapas, favoritas e resumos numéricos salvos explicitamente; biblioteca SQL de versões opt-in, análise de competências, planos e resumos de entrevistas.
- **Implantação:** Docker multi-stage, usuário não root, API e interface na mesma origem. Blueprint Render ativa modo demonstração.

## Fluxos e endpoints

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | /api/health | Health check |
| GET | /api/config | Modo de demonstração |
| GET | /api/ai/status | Disponibilidade do provedor |
| POST | /api/analyze | Índice e evidências |
| POST | /api/optimize | Revisão textual |
| POST | /api/compare | Até três oportunidades |
| POST | /api/coach | Plano de quatro semanas |
| POST | /api/interview | Perguntas de prática |
| POST | /api/interview/feedback | Feedback local ou opcional Gemini |
| POST | /api/pdf | Extração de PDF digital (modo completo) |
| POST | /api/semantic | Busca semântica (modo completo) |
| POST | /api/optimize/rewrite | Sugestão Gemini para trecho autorizado |
| GET/POST | /api/auth/library | Listar/criar registros privados |
| PATCH | /api/auth/library/{id}/progress | Atualizar atividade do plano |
| DELETE | /api/auth/library/{id} | Excluir registro privado |

## Limites de segurança

O modo público bloqueia PDF, embeddings e IA externa no servidor. A autenticação Google é opcional, desativada por padrão. Sessões revogáveis e alterações vinculadas à identidade da conta; o modo visitante é independente. Recomenda-se exclusivamente dados fictícios. O texto enviado para análises é processado no servidor, não exclusivamente no navegador. Respostas da API não devem ser armazenadas em cache; logs de infraestrutura devem ser revisados. Proteções de proxy, isolamento e limites de recursos ainda devem ser configurados no provedor. Não é um sistema de recrutamento ou certificação ATS.
