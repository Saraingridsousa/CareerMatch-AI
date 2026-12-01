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
