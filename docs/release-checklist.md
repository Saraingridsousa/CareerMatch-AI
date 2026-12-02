# Checklist de publicação — v1.0

## Preparação
- [x] Fluxo local: análise, revisão, comparação, coach e tracker.
- [x] Blueprint Docker para demonstração pública com recursos de risco desativados.
- [x] Documentação da arquitetura, limites e privacidade.
- [x] Testes de regressão e configuração de testes Chromium.
- [x] Validar CI e geração de screenshots da rc.5.
- [x] Navegação agrupada, tema persistente, dashboard com gráficos de dados salvos e feedback de ações (rc.6).
- [x] Implementar quotas SQL diárias por conta e globais, além do limite por processo.
- [x] Validar CI e geração de capturas da rc.6.
- [x] Validar CI da rc.7 (Python, PostgreSQL 16 e navegador).
- [x] Validar CI da rc.8 (Python, PostgreSQL e navegador).
- [ ] Inspecionar visualmente capturas.
- [x] Implementar autenticação Google opcional e tracker sincronizado.
- [x] Dashboard pessoal, biblioteca opt-in, planos persistentes e importação de visitante.
- [x] Reescrita assistida de trecho autorizado.
- [ ] Revisar política de privacidade de produção, controles de acesso ao banco, retenção, backups e quotas individuais de IA no PostgreSQL real.
- [x] Provisionar Neon PostgreSQL 16 Free e credencial de aplicação read/write.
- [x] Configurar URL do Neon no ambiente privado do Render.
- [x] Confirmar conexão real pelo log do startup check: OK (Render → Neon).
- [x] Validar CI do commit de verificação de conexão.
- [x] Configurar credenciais OAuth; confirmar primeiro login real e registro de sessão no Neon.
- [ ] Validar logout, sincronização entre dois dispositivos e recuperação de registros reais de teste.
- [x] Implementar mensagem específica para conta não autorizada no piloto.
- [x] Preparar Gemini restrito ao coach do piloto com quotas visíveis e consentimento.
- [x] Configurar chave Gemini Free e confirmar resposta real no piloto.
- [ ] Validar novo cronograma integrado com dados fictícios.
- [x] Retirar simulador de entrevistas sem excluir histórico de contas.
- [ ] Validar cadastro com uma segunda conta Google real.
- [x] Criar serviço Render Free e confirmar status Live da rc.6: https://careermatch-ai-1osl.onrender.com/.
- [x] Confirmar deploy Live da rc.7 no Render Free.
- [x] Confirmar status Live da rc.8 no Render Free.
- [x] Exigir PostgreSQL com TLS para contas hospedadas e limitar pool.
- [x] Adicionar endpoint de versão e ampliar smoke test manual.
- [ ] Executar smoke test HTTP na versão mais recente.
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
3. O editor, comparação, coach local funciona sem credenciais.
4. O upload de PDF é restrito ao piloto autorizado e a busca semântica permanece indisponível.
5. O Kanban persiste após recarregar; exclusão remove registros.
6. A interface apresenta aviso de uso de dados fictícios e não oferece Gemini no modo público.

Não publique segredos. Não use dados reais para os testes.
