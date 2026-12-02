# Checklist de publicação — v1.0

## Preparação
- [x] Fluxo local: análise, revisão, comparação, coach, entrevistas e tracker.
- [x] Blueprint Docker para demonstração pública com recursos de risco desativados.
- [x] Documentação da arquitetura, limites e privacidade.
- [x] Testes de regressão e configuração de testes Chromium.
- [x] Validar CI e geração de screenshots da rc.5.
- [x] Navegação agrupada, tema persistente, dashboard com gráficos de dados salvos e feedback de ações (rc.6).
- [x] Implementar quotas SQL diárias por conta e globais, além do limite por processo.
- [x] Validar CI e geração de capturas da rc.6.
- [x] Validar CI da rc.7 (Python, PostgreSQL 16 e navegador).
- [ ] Inspecionar visualmente capturas; validar CI da rc.8.
- [x] Implementar autenticação Google opcional e tracker sincronizado.
- [x] Dashboard pessoal, biblioteca opt-in, planos persistentes e importação de visitante.
- [x] Reescrita assistida de trecho autorizado e perguntas técnicas específicas.
- [ ] Revisar política de privacidade de produção, controles de acesso ao banco, retenção, backups e quotas individuais de IA no PostgreSQL real.
- [ ] Configurar credenciais OAuth e banco SQL persistente; validar Google real, revogação e sincronização em dois dispositivos.
- [x] Criar serviço Render Free e confirmar status Live da rc.6: https://careermatch-ai-1osl.onrender.com/.
- [x] Confirmar deploy Live da rc.7 no Render Free.
- [ ] Confirmar atualização da rc.8, HTTPS e limites de recursos.
- [x] Implementar proteção de requisições públicas e prazo total de upload.
- [x] Validar job PostgreSQL 16 descartável da rc.7.
- [x] Implementar piloto de contas restrito, exportação da conta e prévia fictícia do dashboard.
- [x] Adicionar busca, edição de candidaturas e importação validada de backup.
- [ ] Testar URL pública com o exemplo fictício e conferir bloqueio dos endpoints restritos.
- [ ] Inspecionar screenshots desktop/mobile e revisar acessibilidade.
- [ ] Validar integração real Gemini e embeddings no modo local (opcional, separado da demo).
- [x] Adicionar endereço da demonstração ao README.
- [ ] Adicionar screenshots ao README; criar tag e release v1.0.

## Smoke test após publicação

Abra a URL fornecida pelo host e confirme:
1. `/api/health` retorna status ok e `/api/config` informa public_demo true.
2. A demonstração fictícia gera 67% de cobertura textual.
3. O editor, comparação, coach local e simulador funcionam sem credenciais.
4. O upload de PDF e a busca semântica aparecem indisponíveis.
5. O Kanban persiste após recarregar; exclusão remove registros.
6. A interface apresenta aviso de uso de dados fictícios e não oferece Gemini no modo público.

Não publique segredos. Não use dados reais para os testes.
