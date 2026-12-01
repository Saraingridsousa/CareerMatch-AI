import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs
from fastapi.testclient import TestClient
from api import app


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict('os.environ', {
            'GOOGLE_CLIENT_ID':'example.apps.googleusercontent.com','GOOGLE_CLIENT_SECRET':'test',
            'CAREERMATCH_AUTH_SECRET':'x'*40,'CAREERMATCH_BASE_URL':'http://localhost',
            'CAREERMATCH_DATABASE_URL':'sqlite:///'+str(Path(self.tmp.name)/'accounts.sqlite3')})
        self.env.start()
        self.client = TestClient(app, base_url='http://localhost')

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def login(self):
        start = self.client.get('/api/auth/google', follow_redirects=False)
        params = parse_qs(urlparse(start.headers['location']).query)
        self.assertEqual(params['code_challenge_method'], ['S256'])
        with patch('accounts.exchange', return_value={'sub':'google-user-1','email':'test@example.com',
                        'email_verified':True,'name':'Fictício','nonce':params['nonce'][0]}):
            result = self.client.get('/api/auth/callback', params={'code':'fake','state':params['state'][0]}, follow_redirects=False)
        self.assertEqual(result.headers['location'], 'http://localhost/')
        return self.client.get('/api/auth/me').json()['account']

    def test_login_reuses_account_and_logout(self):
        first = self.login()
        second = self.login()
        self.assertEqual(first['id'], second['id'])
        self.assertEqual(self.client.post('/api/auth/logout').status_code, 403)
        self.assertEqual(self.client.post('/api/auth/logout',headers={'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':second['id']}).status_code, 200)
        self.assertIsNone(self.client.get('/api/auth/me').json()['account'])

    @patch('accounts.exchange')
    def test_wrong_state(self, exchange):
        self.client.get('/api/auth/google', follow_redirects=False)
        result = self.client.get('/api/auth/callback?state=bad&code=fake', follow_redirects=False)
        self.assertIn('login=failed', result.headers['location'])
        exchange.assert_not_called()

    def test_delete(self):
        account = self.login()
        response = self.client.delete('/api/auth/account', headers={'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.client.get('/api/auth/me').json()['account'])

    @patch.dict('os.environ', {'GOOGLE_CLIENT_ID':''})
    def test_unconfigured(self):
        self.assertFalse(self.client.get('/api/auth/me').json()['configured'])
        self.assertEqual(self.client.get('/api/auth/google').status_code, 503)


    def test_tracker_isolation_and_conflict(self):
        account = self.login()
        headers = {'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        item = {'id':'one','title':'Dados Jr.','company':'Empresa fictícia','stage':'saved',
                'favorite':False,'createdAt':'2026-12-01','updatedAt':'2026-12-01'}
        payload = {'revision':0,'data':{'vacancies':[item],'history':[]}}
        self.assertEqual(self.client.put('/api/auth/tracker',json=payload,headers=headers).status_code, 200)
        self.assertEqual(self.client.put('/api/auth/tracker',json=payload,headers=headers).status_code, 409)
        self.assertEqual(self.client.get('/api/auth/tracker',headers=headers).json()['data']['vacancies'][0]['id'], 'one')
        other = TestClient(app, base_url='http://localhost')
        self.assertEqual(other.get('/api/auth/tracker').status_code, 401)
        start = other.get('/api/auth/google', follow_redirects=False)
        params = parse_qs(urlparse(start.headers['location']).query)
        with patch('accounts.exchange', return_value={'sub':'other','email':'other@example.com',
                        'email_verified':True,'nonce':params['nonce'][0]}):
            other.get('/api/auth/callback',params={'code':'fake','state':params['state'][0]},follow_redirects=False)
        self.assertEqual(other.get('/api/auth/tracker',headers=headers).status_code, 409)
        other_id = other.get('/api/auth/me').json()['account']['id']
        self.assertEqual(other.get('/api/auth/tracker',headers={'X-CareerMatch-Account':other_id}).json()['data']['vacancies'], [])
        self.assertEqual(self.client.delete('/api/auth/account',headers=headers).status_code, 200)
        self.assertEqual(self.client.get('/api/auth/tracker').status_code, 401)

    def test_account_mismatch_cannot_delete(self):
        account = self.login()
        self.assertEqual(self.client.delete('/api/auth/account',headers={'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':'wrong'}).status_code, 409)
        self.assertEqual(self.client.get('/api/auth/me').json()['account']['id'], account['id'])
