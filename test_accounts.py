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
        self.assertEqual(self.client.post('/api/auth/logout',headers={'Origin':'http://localhost','X-CareerMatch-Action':'1'}).status_code, 200)
        self.assertIsNone(self.client.get('/api/auth/me').json()['account'])

    @patch('accounts.exchange')
    def test_wrong_state(self, exchange):
        self.client.get('/api/auth/google', follow_redirects=False)
        result = self.client.get('/api/auth/callback?state=bad&code=fake', follow_redirects=False)
        self.assertIn('login=failed', result.headers['location'])
        exchange.assert_not_called()

    def test_delete(self):
        self.login()
        response = self.client.delete('/api/auth/account', headers={'Origin':'http://localhost','X-CareerMatch-Action':'1'})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.client.get('/api/auth/me').json()['account'])

    @patch.dict('os.environ', {'GOOGLE_CLIENT_ID':''})
    def test_unconfigured(self):
        self.assertFalse(self.client.get('/api/auth/me').json()['configured'])
        self.assertEqual(self.client.get('/api/auth/google').status_code, 503)
