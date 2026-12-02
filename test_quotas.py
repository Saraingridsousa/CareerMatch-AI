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
