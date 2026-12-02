from unittest.mock import patch
from test_accounts import AccountTests


class QuotaTests(AccountTests):
    @patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'0','CAREERMATCH_AI_ACCOUNT_DAILY':'2','CAREERMATCH_AI_GLOBAL_DAILY':'3'})
    @patch('api.configured',return_value=True)
    @patch('api.provider_budget.allow',return_value=True)
    @patch('api.build_plan',return_value={'mode':'gemini'})
    def test_daily_limits_and_unauthenticated_requests(self,plan,allow,configured):
        data={'cv':'Python','job':'SQL','use_ai':True,'consent':True}
        self.assertFalse(self.client.get('/api/ai/status').json()['configured'])
        self.assertEqual(self.client.post('/api/coach',json=data).status_code,401)
        first=self.login()
        headers={'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':first['id']}
        self.assertTrue(self.client.get('/api/ai/status').json()['configured'])
        self.assertEqual(self.client.post('/api/coach',json=data).status_code,409)
        self.assertEqual(self.client.post('/api/coach',json=data,headers=headers).status_code,200)
        self.assertEqual(self.client.post('/api/coach',json=data,headers=headers).status_code,200)
        self.assertEqual(self.client.post('/api/coach',json=data,headers=headers).status_code,429)
        # A second login for the same identity cannot reset the persistent quota.
        self.login()
        self.assertEqual(self.client.post('/api/coach',json=data,headers=headers).status_code,429)
        self.assertEqual(plan.call_count,2)
        self.assertEqual(self.client.post('/api/coach',json={**data,'use_ai':False}).status_code,200)

    @patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'0','CAREERMATCH_AI_ACCOUNT_DAILY':'5','CAREERMATCH_AI_GLOBAL_DAILY':'1'})
    @patch('api.configured',return_value=True)
    @patch('api.provider_budget.allow',return_value=True)
    @patch('api.build_plan',return_value={'mode':'gemini'})
    def test_global_limit(self,plan,allow,configured):
        account=self.login()
        headers={'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        data={'cv':'Python','job':'SQL','use_ai':True,'consent':True}
        self.assertEqual(self.client.post('/api/coach',json=data,headers=headers).status_code,200)
        self.assertEqual(self.client.post('/api/coach',json=data,headers=headers).status_code,429)
        self.assertEqual(plan.call_count,1)

    @patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'1','CAREERMATCH_ACCOUNT_MODE':'pilot','CAREERMATCH_PILOT_EMAILS':'test@example.com','CAREERMATCH_PILOT_AI':'1','CAREERMATCH_AI_ACCOUNT_DAILY':'2','CAREERMATCH_AI_GLOBAL_DAILY':'3'})
    @patch('api.configured',return_value=True)
    @patch('api.provider_budget.allow',return_value=True)
    @patch('coach.generate',return_value='{"weeks":[' + ','.join('{"week":%d,"tasks":["Estudo","Prática","Revisão"],"deliverable":"Entrega de teste"}'%i for i in range(1,5)) + ']}')
    def test_pilot_ai_only_sends_structured_coach_data(self,generate,allow,configured):
        data={'cv':'Python PRIVATE_RESUME','job':'SQL PRIVATE_JOB','use_ai':True,'consent':True}
        self.assertFalse(self.client.get('/api/ai/status').json()['configured'])
        self.assertEqual(self.client.post('/api/coach',json=data).status_code,401)
        account=self.login()
        headers={'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        status=self.client.get('/api/ai/status').json()
        self.assertEqual(status['features'],{'coach':True,'interview':False,'rewrite':False})
        self.assertEqual(status['usage']['remaining'],2)
        self.assertEqual(self.client.post('/api/coach',json={**data,'consent':False},headers=headers).status_code,422)
        self.assertEqual(self.client.post('/api/interview/feedback',json={'kind':'technical','skill':'SQL','answer':'PRIVATE','use_ai':True,'consent':True},headers=headers).status_code,403)
        self.assertEqual(self.client.post('/api/optimize/rewrite',json={'skill':'Python','excerpt':'PRIVATE','consent':True},headers=headers).status_code,403)
        result=self.client.post('/api/coach',json=data,headers=headers)
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json()['mode'],'gemini')
        self.assertNotIn('PRIVATE',generate.call_args.args[0])
        self.assertIn('SQL',generate.call_args.args[0])
        self.assertEqual(self.client.get('/api/ai/status').json()['usage']['remaining'],1)
        with patch.dict('os.environ',{'CAREERMATCH_ACCOUNT_MODE':'open'}):
            self.assertFalse(self.client.get('/api/ai/status').json()['configured'])
            self.assertEqual(self.client.post('/api/coach',json=data,headers=headers).status_code,403)
        with patch.dict('os.environ',{'CAREERMATCH_PILOT_AI':'0'}):
            self.assertEqual(self.client.post('/api/coach',json=data,headers=headers).status_code,403)
        self.assertEqual(generate.call_count,1)
