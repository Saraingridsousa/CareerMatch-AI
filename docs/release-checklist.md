# Checklist de publicação — v1.0

## Preparação
- [x] Fluxo local: análise, revisão, comparação, coach, entrevistas e tracker.
- [x] Blueprint Docker para demonstração pública com recursos de risco desativados.
- [x] Documentação da arquitetura, limites e privacidade.
- [x] Testes de regressão e configuração de testes Chromium.
- [ ] Validar CI do candidato a release e screenshots gerados.
- [x] Implementar autenticação Google opcional e tracker sincronizado.
- [x] Dashboard pessoal, biblioteca opt-in, planos persistentes e importação de visitante.
- [x] Reescrita assistida de trecho autorizado e perguntas técnicas específicas.
- [ ] Revisar política de privacidade de produção, controles de acesso ao banco, retenção, backups e quotas individuais de IA.
- [ ] Configurar credenciais OAuth e banco SQL persistente; validar Google real, revogação e sincronização em dois dispositivos.
- [ ] Criar serviço Render e conferir plano, HTTPS e limites de recursos.
- [ ] Testar URL pública com o exemplo fictício e conferir bloqueio dos endpoints restritos.
- [ ] Inspecionar screenshots desktop/mobile e revisar acessibilidade.
- [ ] Validar integração real Gemini e embeddings no modo local (opcional, separado da demo).
- [ ] Adicionar URL confirmada e screenshots ao README; criar tag e release v1.0.

## Smoke test após publicação

Abra a URL fornecida pelo host e confirme:
1. `/api/health` retorna status ok e `/api/config` informa public_demo true.
2. A demonstração fictícia gera 67% de cobertura textual.
3. O editor, comparação, coach local e simulador funcionam sem credenciais.
4. O upload de PDF e a busca semântica aparecem indisponíveis.
5. O Kanban persiste após recarregar; exclusão remove registros.
6. A interface apresenta aviso de uso de dados fictícios e não oferece Gemini no modo público.

Não publique segredos. Não use dados reais para os testes.
