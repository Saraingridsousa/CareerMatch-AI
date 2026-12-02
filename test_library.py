import unittest
from unittest.mock import patch
from test_accounts import AccountTests


class LibraryTests(AccountTests):
    def test_library_explicit_save_and_delete(self):
        account = self.login()
        headers = {'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        path = '/api/auth/library'
        self.assertEqual(self.client.get(path,headers=headers).json()['records'], [])
        payload = {'title':'Teste','payload':{'kind':'resume','text':'Python'}}
        self.assertEqual(self.client.post(path,json=payload,headers=headers).status_code,422)
        payload['payload']['consent'] = True
        with patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'1'}):
            self.assertEqual(self.client.post(path,json=payload,headers=headers).status_code,403)
        with patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'0'}):
            result = self.client.post(path,json=payload,headers=headers)
            self.assertEqual(result.status_code,201)
            self.assertEqual(self.client.get(path,headers=headers).json()['records'][0]['payload']['text'],'Python')
            rid = result.json()['id']
            self.assertEqual(self.client.delete(path+'/'+rid,headers=headers).status_code,200)
        self.assertEqual(self.client.get(path,headers=headers).json()['records'], [])

    def test_analysis_score_and_account_binding(self):
        account = self.login()
        headers = {'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        payload = {'title':'Análise','payload':{'kind':'analysis','skills':[{'skill':'Python','status':'mentioned','weight':2},{'skill':'SQL','status':'missing','weight':1}]}}
        result = self.client.post('/api/auth/library',json=payload,headers=headers)
        self.assertEqual(result.status_code,201)
        self.assertEqual(result.json()['payload']['score'],67)
        self.assertEqual(self.client.get('/api/auth/library',headers={'X-CareerMatch-Account':'wrong'}).status_code,409)
        self.assertEqual(self.client.delete('/api/auth/account',headers=headers).status_code,200)
        self.assertEqual(self.client.get('/api/auth/library',headers=headers).status_code,401)


    def test_plan_progress_and_resume_filter(self):
        account = self.login()
        headers = {'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        path = '/api/auth/library'
        weeks = [{'week':i,'focus':'SQL','hours':5,'tasks':['Estudar','Praticar'],'deliverable':'Projeto'} for i in range(1,5)]
        data = self.client.post(path,json={'title':'Plano','payload':{'kind':'plan','weeks':weeks,'completed':[]}},headers=headers).json()
        progress = path+'/'+data['id']+'/progress'
        self.assertEqual(self.client.patch(progress,json={'task':'1-0','checked':True},headers=headers).status_code,200)
        result = self.client.patch(progress,json={'task':'2-1','checked':True},headers=headers)
        self.assertEqual(result.json()['payload']['completed'],['1-0','2-1'])
        self.assertEqual(self.client.patch(progress,json={'task':'5-0','checked':True},headers=headers).status_code,422)
        with patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'0'}):
            self.assertEqual(self.client.post(path,json={'title':'CV','payload':{'kind':'resume','text':'FICTICIO','consent':True}},headers=headers).status_code,201)
            result = self.client.get(path+'?include_resumes=false',headers=headers)
            self.assertNotIn('FICTICIO',result.text)
            self.assertEqual(len(result.json()['records']),1)

    def test_account_export_is_scoped_and_demo_excludes_resume_text(self):
        account = self.login()
        headers = {'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        path = '/api/auth/export'
        self.assertEqual(self.client.get(path).status_code,409)
        with patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'0'}):
            self.assertEqual(self.client.post('/api/auth/library',json={'title':'CV','payload':{'kind':'resume','text':'FICTICIO_PRIVADO','consent':True}},headers=headers).status_code,201)
            response = self.client.get(path,headers=headers)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()['profile'],account)
            self.assertIn('FICTICIO_PRIVADO',response.text)
            self.assertNotIn('token_hash',response.text)
            self.assertNotIn('google_sub',response.text)
            self.assertEqual(response.headers['cache-control'],'no-store')
        with patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'1'}):
            result=self.client.get(path,headers=headers)
            self.assertNotIn('FICTICIO_PRIVADO',result.text)
            self.assertTrue(result.json()['resumeTextExcluded'])
        self.assertEqual(self.client.get(path,headers={'X-CareerMatch-Account':'other'}).status_code,409)
        self.assertEqual(self.client.post('/api/auth/logout',headers=headers).status_code,200)
        self.assertEqual(self.client.get(path,headers=headers).status_code,401)
