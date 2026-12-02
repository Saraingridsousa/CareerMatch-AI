from unittest.mock import patch
from test_accounts import AccountTests

class RetiredInterviewTests(AccountTests):
    def test_retired_endpoints(self):
        self.assertEqual(self.client.post('/api/interview',json={'cv':'Python','job':'SQL'}).status_code,404)
        self.assertEqual(self.client.post('/api/interview/feedback',json={'kind':'technical','skill':'SQL','answer':'Teste'}).status_code,404)

    def test_cannot_create_new_interview_record(self):
        account=self.login()
        headers={'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        response=self.client.post('/api/auth/library',headers=headers,json={'title':'Prática','payload':{'kind':'interview','questions':6,'answered':2,'reviewed':1}})
        self.assertEqual(response.status_code,410)
        self.assertEqual(self.client.get('/api/auth/library',headers=headers).json()['records'],[])
