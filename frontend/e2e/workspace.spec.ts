import {test,expect} from '@playwright/test';

test('demo analysis, resume review and local coach',async({page})=>{
 await page.goto('/');
 await page.getByRole('button',{name:'Explorar demonstração'}).click();
 await expect(page.getByRole('button',{name:'Usar exemplo',exact:true})).toHaveCount(0);
 await page.getByRole('button',{name:'Analisar compatibilidade'}).click();
 await expect(page.getByText('67%',{exact:true})).toBeVisible();
 await page.locator('.sidebar').getByRole('button',{name:'Otimizar currículo'}).click();
 await page.getByRole('button',{name:'Revisar currículo'}).click();
 await expect(page.getByRole('heading',{name:'Checklist de estrutura'})).toBeVisible();
 await page.locator('.sidebar').getByRole('button',{name:'Coach de carreira'}).click();
 await page.getByRole('button',{name:'Gerar plano local'}).click();
 await expect(page.getByRole('heading',{name:'Seu plano de quatro semanas'})).toBeVisible();
 await expect(page.getByText('0 de 12 atividades concluídas')).toBeVisible();
});

test('tracker persists across reload and supports stage changes',async({page})=>{
 await page.goto('/');
 await page.locator('.sidebar').getByRole('button',{name:'Minhas candidaturas'}).click();
 await page.getByLabel('Cargo / título').fill('Analista de Dados');
 await page.getByLabel('Empresa (opcional)').fill('Empresa fictícia');
 await page.getByRole('button',{name:'Adicionar vaga'}).click();
 const card=page.locator('.tracker-card').filter({hasText:'Analista de Dados'});
 await expect(card).toBeVisible();
 await card.getByLabel('Etapa').selectOption('interview');
 await expect(page.locator('.tracker-column').filter({has:page.getByText('Entrevistas',{exact:true})}).getByText('Analista de Dados')).toBeVisible();
 await page.reload();
 await page.locator('.sidebar').getByRole('button',{name:'Minhas candidaturas'}).click();
 await expect(page.locator('.tracker-card').getByText('Analista de Dados')).toBeVisible();
 await expect(page.locator('.tracker-card').getByLabel('Etapa')).toHaveValue('interview');
 await page.locator('.tracker-card').getByRole('button',{name:'Marcar favorita'}).click();
 await expect(page.locator('.tracker-card').getByRole('button',{name:'Remover favorita'})).toBeVisible();
 page.once('dialog',dialog=>dialog.accept());
 await page.getByRole('button',{name:'Apagar dados locais'}).click();
 await expect(page.locator('.tracker-card')).toHaveCount(0);
});

test('mobile navigation and match without interview simulator',async({page})=>{
 await page.setViewportSize({width:390,height:844});
 await page.goto('/');
 await page.getByRole('button',{name:'Explorar demonstração'}).click();
 await page.getByRole('button',{name:'Menu',exact:true}).click();
 await expect(page.locator('.sidebar').getByRole('button',{name:'Simular entrevista'})).toHaveCount(0);
 await page.locator('.sidebar').getByRole('button',{name:'Analisar oportunidade'}).click();
 await page.getByRole('button',{name:'Analisar compatibilidade'}).click();
 await expect(page.getByText('67%',{exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Simular entrevista'})).toHaveCount(0);
});

test('portfolio screenshots for desktop and mobile',async({page})=>{
 await page.setViewportSize({width:1440,height:1000});
 await page.goto('/');
 await page.screenshot({path:'test-results/portfolio-home.png',fullPage:true});
 await page.getByRole('button',{name:'Explorar demonstração'}).click();
 await page.getByRole('button',{name:'Analisar compatibilidade'}).click();
 await expect(page.getByText('67%',{exact:true})).toBeVisible();
 await page.screenshot({path:'test-results/portfolio-match.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});
 await page.screenshot({path:'test-results/portfolio-mobile.png',fullPage:true});
});

test('visitor can explore without Google credentials',async({page})=>{
 await page.route('**/api/auth/me',route=>route.fulfill({json:{configured:false,account:null}}));
 await page.goto('/');
 await page.locator('.sidebar').getByRole('button',{name:'Minha conta'}).click();
 await expect(page.getByRole('button',{name:'Continuar com Google'})).toBeDisabled();
 await page.getByRole('button',{name:'Continuar como visitante'}).click();
 await expect(page.getByRole('button',{name:'Explorar demonstração'})).toBeVisible();
});

test('authenticated tracker uses the account API rather than guest storage',async({page})=>{
 const account={id:'fictitious-id',email:'example@example.com',name:'Pessoa fictícia'};
 let saved={revision:0,data:{vacancies:[],history:[]}};
 await page.route('**/api/auth/me',route=>route.fulfill({json:{configured:true,account}}));
 await page.route('**/api/auth/tracker',async route=>{
  expect(route.request().headers()['x-careermatch-account']).toBe(account.id);
  if(route.request().method()==='PUT'){
   const input=route.request().postDataJSON();
   expect(input.revision).toBe(saved.revision);
   saved={revision:saved.revision+1,data:input.data};
  }
  await route.fulfill({json:saved});
 });
 await page.goto('/');
 await page.locator('.sidebar').getByRole('button',{name:'Minha conta'}).click();
 await expect(page.getByRole('heading',{name:'Pessoa fictícia'})).toBeVisible();
 await page.locator('.sidebar').getByRole('button',{name:'Minhas candidaturas'}).click();
 await page.getByLabel('Cargo / título').fill('Vaga sincronizada');
 await page.getByRole('button',{name:'Adicionar vaga'}).click();
 await expect(page.locator('.tracker-card').getByText('Vaga sincronizada')).toBeVisible();
 await page.reload();
 await page.locator('.sidebar').getByRole('button',{name:'Minhas candidaturas'}).click();
 await expect(page.locator('.tracker-card').getByText('Vaga sincronizada')).toBeVisible();
});

test('personal dashboard uses saved records and library supports filtering',async({page})=>{
 const account={id:'dashboard-user',email:'ficticio@example.com',name:'Ana Fictícia'};
 const records=[{id:'a1',title:'Dados Jr.',createdAt:1785500000,payload:{kind:'analysis',score:67,skills:[{skill:'Python',status:'mentioned',weight:2},{skill:'SQL',status:'missing',weight:1}]}},{id:'i1',title:'Prática SQL',createdAt:1785500000,payload:{kind:'interview',questions:6,answered:4,reviewed:3}}];
 await page.route('**/api/auth/me',route=>route.fulfill({json:{configured:true,account}}));
 await page.route('**/api/auth/tracker',route=>route.fulfill({json:{revision:0,data:{vacancies:[],history:[]}}}));
 await page.route('**/api/auth/library*',route=>route.fulfill({json:{records}}));
 await page.goto('/');
 await expect(page.getByRole('heading',{name:'Olá, Ana!'})).toBeVisible();
 await expect(page.locator('.dashboard-stat').filter({hasText:'Cobertura média registrada'}).getByText('67%')).toBeVisible();
 await expect(page.getByRole('heading',{name:'Cobertura por oportunidade'})).toBeVisible();
 await expect(page.getByLabel('Cobertura de Dados Jr.')).toHaveAttribute('value','67');
 await expect(page.getByLabel('Análises com lacuna em SQL')).toHaveAttribute('value','1');
 await page.setViewportSize({width:1440,height:1000});
 await page.screenshot({path:'test-results/portfolio-personal-dashboard.png',fullPage:true});
 await page.getByRole('button',{name:'Abrir minha biblioteca'}).click();
 await expect(page.getByRole('heading',{name:'Dados Jr.'})).toBeVisible();
 await page.getByRole('button',{name:'Arquivo de prática (legado)',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Prática SQL'})).toBeVisible();
 await expect(page.getByRole('heading',{name:'Dados Jr.'})).toHaveCount(0);
});

test('mobile navigation closes with Escape and theme persists',async({page})=>{
 await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});
 await page.setViewportSize({width:390,height:844});
 await page.goto('/');
 await expect(page.getByRole('button',{name:'Entrar',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Menu',exact:true}).click();
 await expect(page.getByRole('navigation',{name:'Navegação principal'})).toBeVisible();
 await page.keyboard.press('Escape');
 await expect(page.getByRole('button',{name:'Menu',exact:true})).toHaveAttribute('aria-expanded','false');
 await page.getByRole('button',{name:'Modo escuro'}).click();
 await expect(page.locator('.app')).toHaveClass(/dark/);
 await page.reload();
 await expect(page.locator('.app')).toHaveClass(/dark/);
 await page.getByRole('button',{name:'Entrar',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Sua conta CareerMatch.'})).toBeVisible();
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
 await page.screenshot({path:'test-results/portfolio-account-mobile.png',fullPage:true});
});

test('tracker imports a backup without duplicating IDs and supports editing and search',async({page})=>{
 await page.route('**/api/auth/me',route=>route.fulfill({json:{configured:false,account:null}}));
 await page.goto('/');
 await page.locator('.sidebar').getByRole('button',{name:'Minhas candidaturas'}).click();
 await expect(page.getByRole('button',{name:'Importar backup'})).toBeVisible();
 const data={vacancies:[{id:'backup-one',title:'Analista de Dados',company:'Empresa fictícia',stage:'saved',favorite:false,createdAt:'2026-01-01T10:00:00Z',updatedAt:'2026-01-01T10:00:00Z'}],history:[]};
 for(let i=0;i<2;i++){
  page.once('dialog',dialog=>dialog.accept());
  await page.getByLabel('Arquivo de backup').setInputFiles({name:'backup.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(data))});
  await expect(page.locator('.tracker-card')).toHaveCount(1);
  await expect(page.getByText('Alterações salvas.',{exact:true})).toBeVisible();
 }
 await page.locator('.tracker-card').getByRole('button',{name:'Editar vaga'}).click();
 await page.getByLabel('Editar cargo').fill('Analista de Automação');
 await page.getByRole('button',{name:'Salvar edição'}).click();
 await expect(page.locator('.tracker-card').getByText('Analista de Automação')).toBeVisible();
 await page.getByLabel('Buscar oportunidade').fill('automacao');
 await expect(page.locator('.tracker-card')).toHaveCount(1);
 await page.getByLabel('Buscar oportunidade').fill('inexistente');
 await expect(page.locator('.tracker-card')).toHaveCount(0);
});

test('account export uses current identity and explicit confirmation',async({page})=>{
 const account={id:'export-user',name:'Pessoa Fictícia',email:'example@example.com'};
 await page.route('**/api/auth/me',route=>route.fulfill({json:{configured:true,account,pilot:true}}));
 await page.route('**/api/auth/export',route=>{
  expect(route.request().headers()['x-careermatch-account']).toBe(account.id);
  return route.fulfill({json:{schemaVersion:1,profile:account,tracker:{vacancies:[],history:[]},library:[],aiUsage:[],resumeTextExcluded:true}});
 });
 await page.goto('/');
 await page.locator('.sidebar').getByRole('button',{name:'Minha conta'}).click();
 await expect(page.getByRole('button',{name:'Exportar dados da conta'})).toBeVisible();
 page.once('dialog',dialog=>dialog.accept());
 const download=page.waitForEvent('download');
 await page.getByRole('button',{name:'Exportar dados da conta'}).click();
 expect((await download).suggestedFilename()).toBe('careermatch-conta.json');
 await expect(page.getByText('Arquivo de dados da conta gerado.')).toBeVisible();
});

test('visitor dashboard preview is fictitious and does not load private account data',async({page})=>{
 await page.route('**/api/auth/me',route=>route.fulfill({json:{configured:false,account:null}}));
 let privateRequests=0;
 await page.route('**/api/auth/library*',route=>{privateRequests++;return route.abort()});
 await page.route('**/api/auth/tracker',route=>{privateRequests++;return route.abort()});
 await page.goto('/');
 await page.getByRole('button',{name:'Explorar dashboard'}).click();
 await expect(page.getByRole('heading',{name:'Seu futuro dashboard'})).toBeVisible();
 await expect(page.getByText('Dados inteiramente fictícios, apenas para visualização.',{exact:false})).toBeVisible();
 await expect(page.getByRole('heading',{name:'Cobertura por oportunidade'})).toBeVisible();
 await expect(page.getByLabel('Cobertura de Dados Jr.')).toHaveAttribute('value','67');
 await page.screenshot({path:'test-results/portfolio-dashboard-preview.png',fullPage:true});
 expect(privateRequests).toBe(0);
 await page.getByRole('button',{name:'Voltar ao início'}).click();
 await expect(page.getByRole('button',{name:'Explorar demonstração'})).toBeVisible();
});

test('Gemini tasks are rendered in the single interactive study plan',async({page})=>{
 await page.route('**/api/ai/status',route=>route.fulfill({json:{configured:true,features:{coach:true},usage:{remaining:3}}}));
 await page.route('**/api/coach',route=>route.fulfill({json:{mode:'gemini',weeks:[1,2,3,4].map(week=>({week,focus:'SQL',hours:5,tasks:['Consulta de treino '+week,'Validar dados '+week,'Registrar resultados '+week],deliverable:'Entrega '+week})),skills:[],ai_advice:null,warning:null,note:'Plano fictício'}}));
 await page.goto('/');
 await page.getByRole('button',{name:'Explorar demonstração'}).click();
 await page.locator('.sidebar').getByRole('button',{name:'Coach de carreira'}).click();
 await page.getByLabel(/Autorizo enviar nomes de competências/).check();
 await page.getByRole('button',{name:'Personalizar com Gemini'}).click();
 await expect(page.getByText('Atividades personalizadas pelo Gemini',{exact:false})).toBeVisible();
 await page.getByLabel('Consulta de treino 1').check();
 await expect(page.getByText('1 de 12 atividades concluídas')).toBeVisible();
 await expect(page.getByRole('heading',{name:'Complemento gerado pelo Gemini'})).toHaveCount(0);
});

test('analysis filters preserve the score and guide the user',async({page})=>{
 await page.goto('/');
 await page.getByRole('button',{name:'Explorar demonstração'}).click();
 await page.getByRole('button',{name:'Analisar compatibilidade'}).click();
 await expect(page.getByText('67%',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'A desenvolver (2)',exact:true}).click();
 await expect(page.locator('.evidence-panel details')).toHaveCount(2);
 await page.getByRole('textbox',{name:'Buscar competência'}).fill('sql');
 await expect(page.locator('.evidence-panel details')).toHaveCount(1);
 await expect(page.getByText('67%',{exact:true})).toBeVisible();
 await page.getByRole('textbox',{name:'Buscar competência'}).fill('inexistente');
 await expect(page.getByText('Nenhuma competência corresponde ao filtro.')).toBeVisible();
});

test('register application from match and persist without duplicate on repeat',async({page})=>{
 await page.route('**/api/auth/me',r=>r.fulfill({json:{configured:false,account:null}}));
 await page.goto('/');
 await page.getByRole('button',{name:'Explorar demonstração'}).click();
 await page.getByRole('button',{name:'Analisar compatibilidade'}).click();
 await expect(page.getByText('67%',{exact:true})).toBeVisible();
 async function register(){
  await page.getByRole('button',{name:'Já me candidatei'}).click();
  await page.getByLabel('Cargo da vaga').fill('Analista de Dados Jr.');
  await page.getByLabel('Empresa (opcional)').fill('Empresa fictícia');
  await page.getByRole('button',{name:'Registrar e abrir candidaturas'}).click();
  await expect(page.getByText('Candidatura registrada!',{exact:false})).toBeVisible();
  const card=page.locator('.tracker-card').filter({hasText:'Analista de Dados Jr.'});
  await expect(card).toHaveCount(1);
  await expect(card.getByLabel('Etapa')).toHaveValue('applied');
  await expect(card.getByText('67% de cobertura')).toBeVisible();
 }
 await register();
 await page.locator('.sidebar').getByRole('button',{name:'Analisar oportunidade'}).click();
 await register();
 await page.reload();
 await page.locator('.sidebar').getByRole('button',{name:'Minhas candidaturas'}).click();
 await expect(page.locator('.tracker-card')).toHaveCount(1);
 await expect(page.locator('.tracker-history .panel')).toHaveCount(1);
});

test('application is written to account tracker with the analysis in one update',async({page})=>{
 const account={id:'apply-test',name:'Pessoa fictícia',email:'test@example.com'};
 let data={vacancies:[] as any[],history:[] as any[]},revision=0,writes=0;
 await page.route('**/api/auth/me',r=>r.fulfill({json:{configured:true,account}}));
 await page.route('**/api/auth/library*',r=>r.fulfill({json:{records:[]}}));
 await page.route('**/api/auth/tracker',async r=>{
  expect(r.request().headers()['x-careermatch-account']).toBe(account.id);
  if(r.request().method()==='PUT'){
   const body=r.request().postDataJSON();
   expect(body.revision).toBe(revision);
   data=body.data;revision++;writes++;
  }
  await r.fulfill({json:{revision,data}});
 });
 await page.goto('/');
 await page.locator('.sidebar').getByRole('button',{name:'Analisar oportunidade'}).click();
 await expect(page.getByRole('button',{name:'Usar exemplo',exact:true})).toHaveCount(0);
 await page.locator('#cv').fill('Desenvolvedora júnior. Projetos com Python, Pandas, Excel, Git e automação de processos.');
 await page.locator('#job').fill('Analista de Dados Jr.\nRequisitos: Python, SQL, Pandas, Excel.\nDiferencial: Power BI.');
 await page.getByRole('button',{name:'Analisar compatibilidade'}).click();
 await page.getByRole('button',{name:'Já me candidatei'}).click();
 await page.getByLabel('Cargo da vaga').fill('Estágio em Dados');
 await page.getByRole('button',{name:'Registrar e abrir candidaturas'}).click();
 await expect(page.getByText('Candidatura registrada!',{exact:false})).toBeVisible();
 expect(writes).toBe(1);
 expect(data.vacancies[0].stage).toBe('applied');
 expect(data.history[0].score).toBe(67);
 expect(data.history[0].id).toBe(data.vacancies[0].id);
 expect(JSON.stringify(data)).not.toContain('Desenvolvedora júnior');
});
