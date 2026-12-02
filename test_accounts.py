import tempfile
import os
import uuid
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from accounts import database
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs
from fastapi.testclient import TestClient
from api import app


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db_url = 'sqlite:///'+str(Path(self.tmp.name)/'accounts.sqlite3')
        test_pg = os.getenv('CAREERMATCH_TEST_POSTGRES_URL')
        if test_pg:
            # Only use the dedicated disposable database passed to the test job.
            self.schema = 'cm_test_'+uuid.uuid4().hex
            self.pg = create_engine(test_pg)
            with self.pg.begin() as db:
                db.execute(text('CREATE SCHEMA '+self.schema))
            db_url = make_url(test_pg).update_query_dict({'options':'-csearch_path='+self.schema}).render_as_string(hide_password=False)
        self.env = patch.dict('os.environ', {
            'GOOGLE_CLIENT_ID':'example.apps.googleusercontent.com','GOOGLE_CLIENT_SECRET':'test',
            'CAREERMATCH_AUTH_SECRET':'x'*40,'CAREERMATCH_BASE_URL':'http://localhost',
            'CAREERMATCH_DATABASE_URL':db_url})
        self.env.start()
        self.auth_budget = patch('security.auth_budget.allow',return_value=True)
        self.auth_budget.start()
        self.client = TestClient(app, base_url='http://localhost')

    def tearDown(self):
        from accounts import db_for, settings
        config = settings()
        if config:
            db_for(config).dispose()
        database.cache_clear()
        self.auth_budget.stop()
        self.env.stop()
        if hasattr(self,'pg'):
            with self.pg.begin() as db:
                db.execute(text('DROP SCHEMA '+self.schema+' CASCADE'))
            self.pg.dispose()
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

    @patch.dict('os.environ',{'CAREERMATCH_BASE_URL':'https://example.test','CAREERMATCH_ACCOUNT_MODE':'disabled'})
    def test_hosted_accounts_disabled_by_default(self):
        from accounts import settings
        os.environ.pop('CAREERMATCH_ACCOUNT_MODE',None)
        self.assertIsNone(settings())
        self.assertFalse(self.client.get('/api/auth/me').json()['configured'])

    @patch.dict('os.environ',{'CAREERMATCH_ACCOUNT_MODE':'pilot','CAREERMATCH_PILOT_EMAILS':''})
    def test_empty_pilot_is_disabled(self):
        self.assertFalse(self.client.get('/api/auth/me').json()['configured'])

    @patch.dict('os.environ',{'CAREERMATCH_ACCOUNT_MODE':'pilot','CAREERMATCH_PILOT_EMAILS':' TEST@example.com '})
    def test_pilot_restricts_login_and_existing_sessions(self):
        account = self.login()
        self.assertTrue(self.client.get('/api/auth/me').json()['pilot'])
        start=self.client.get('/api/auth/google',follow_redirects=False)
        params=parse_qs(urlparse(start.headers['location']).query)
        with patch('accounts.exchange',return_value={'sub':'unapproved','email':'other@example.com','email_verified':True,'nonce':params['nonce'][0]}):
            response=self.client.get('/api/auth/callback',params={'code':'fake','state':params['state'][0]},follow_redirects=False)
        self.assertIn('login=restricted',response.headers['location'])
        with patch.dict('os.environ',{'CAREERMATCH_PILOT_EMAILS':'another@example.com'}):
            self.assertIsNone(self.client.get('/api/auth/me').json()['account'])
            self.assertEqual(self.client.get('/api/auth/tracker',headers={'X-CareerMatch-Account':account['id']}).status_code,401)

    @patch.dict('os.environ',{'CAREERMATCH_BASE_URL':'https://example.test','CAREERMATCH_ACCOUNT_MODE':'pilot','CAREERMATCH_PILOT_EMAILS':'test@example.com'})
    def test_hosted_database_requires_postgres_and_tls(self):
        from accounts import settings
        for invalid in ('sqlite:///local.db','postgresql://test:test@localhost/db','postgresql://test:test@localhost/db?sslmode=disable','invalid'):
            with self.subTest(url=invalid), patch.dict('os.environ',{'CAREERMATCH_DATABASE_URL':invalid}):
                self.assertIsNone(settings())
        for mode in ('require','verify-full'):
            with patch.dict('os.environ',{'CAREERMATCH_DATABASE_URL':'postgresql://test:test@db.example/db?sslmode='+mode}):
                self.assertIsNotNone(settings())

    def test_database_error_does_not_expose_connection_string(self):
        from sqlalchemy.exc import OperationalError
        self.login()
        with patch('accounts.current_account',side_effect=OperationalError('private database URL',None,Exception('private secret'))):
            result=self.client.get('/api/auth/me')
            self.assertEqual(result.status_code,503)
            self.assertNotIn('private secret',result.text)

    def test_preprovisioned_schema_without_ddl(self):
        from accounts import db_for, settings
        db_for(settings())
        with patch.dict('os.environ',{'CAREERMATCH_DB_INITIALIZE':'0'}):
            account=self.login()
            self.assertIsNotNone(account)

    def test_preprovisioned_database_startup_probe(self):
        from accounts import db_for, settings, verify_preprovisioned_database
        db_for(settings())
        with patch.dict('os.environ',{'CAREERMATCH_DB_INITIALIZE':'0','CAREERMATCH_DB_CHECK_ON_START':'1'}):
            verify_preprovisioned_database()
            with self.assertLogs('uvicorn.error',level='INFO') as logs:
                with TestClient(app) as client:
                    self.assertEqual(client.get('/api/health').status_code,200)
            self.assertIn('CareerMatch database startup check: OK',' '.join(logs.output))

    def test_startup_probe_failure_is_safe_for_demo(self):
        with patch.dict('os.environ',{'CAREERMATCH_DB_CHECK_ON_START':'1'}), patch('accounts.verify_preprovisioned_database',side_effect=RuntimeError('secret connection details')):
            with self.assertLogs('uvicorn.error',level='WARNING') as logs:
                with TestClient(app) as client:
                    self.assertEqual(client.get('/api/health').status_code,200)
            self.assertIn('CareerMatch database startup check: FAILED',' '.join(logs.output))
            self.assertNotIn('secret connection details',' '.join(logs.output))

    def test_nonce_and_unverified_email_rejected(self):
        for valid_nonce,verified in ((False,True),(True,False)):
            start=self.client.get('/api/auth/google',follow_redirects=False)
            params=parse_qs(urlparse(start.headers['location']).query)
            with patch('accounts.exchange',return_value={'sub':'unverified','email':'fake@example.com','email_verified':verified,'nonce':params['nonce'][0] if valid_nonce else 'invalid'}):
                result=self.client.get('/api/auth/callback',params={'code':'fake','state':params['state'][0]},follow_redirects=False)
            self.assertIn('login=failed',result.headers['location'])
            self.assertIsNone(self.client.get('/api/auth/me').json()['account'])

    def test_secure_cookie_and_session_rotation(self):
        from accounts import SESSION_COOKIE
        self.login()
        old=self.client.cookies.get(SESSION_COOKIE)
        self.login()
        self.assertNotEqual(old,self.client.cookies.get(SESSION_COOKIE))
        stale=TestClient(app,base_url='http://localhost')
        stale.cookies.set(SESSION_COOKIE,old)
        self.assertIsNone(stale.get('/api/auth/me').json()['account'])
        with patch.dict('os.environ',{'CAREERMATCH_BASE_URL':'https://example.test','CAREERMATCH_ACCOUNT_MODE':'pilot','CAREERMATCH_PILOT_EMAILS':'test@example.com','CAREERMATCH_DATABASE_URL':'postgresql://test:test@db.example/db?sslmode=require'}):
            client=TestClient(app,base_url='https://example.test')
            result=client.get('/api/auth/google',follow_redirects=False)
            cookie=result.headers['set-cookie'].lower()
            self.assertIn('httponly',cookie)
            self.assertIn('secure',cookie)
            self.assertIn('samesite=lax',cookie)
            self.assertEqual(parse_qs(urlparse(result.headers['location']).query)['redirect_uri'],['https://example.test/api/auth/callback'])

    def test_oauth_budget_and_callback_limits(self):
        with patch('security.auth_budget.allow',return_value=False):
            self.assertEqual(self.client.get('/api/auth/google').status_code,429)
            self.assertEqual(self.client.get('/api/health').status_code,200)
        with patch('accounts.exchange') as exchange:
            result=self.client.get('/api/auth/callback',params={'code':'x'*4097,'state':'x'},follow_redirects=False)
            self.assertIn('login=failed',result.headers['location'])
            exchange.assert_not_called()

    @patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'1','CAREERMATCH_ACCOUNT_MODE':'pilot','CAREERMATCH_PILOT_EMAILS':'test@example.com','CAREERMATCH_PILOT_PDF':'1'})
    def test_pdf_pilot_upload(self):
        from io import BytesIO
        from pypdf import PdfWriter
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        writer = PdfWriter()
        page = writer.add_blank_page(width=300,height=200)
        font = DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
        stream = DecodedStreamObject()
        stream.set_data(b'BT /F1 12 Tf 20 100 Td (Python SQL) Tj ET')
        page[NameObject('/Contents')] = writer._add_object(stream)
        buffer = BytesIO()
        writer.write(buffer)
        files = {'file':('ficticio.pdf',buffer.getvalue(),'application/pdf')}
        self.assertEqual(self.client.post('/api/pdf',files=files).status_code,403)
        account=self.login()
        headers={'Origin':'http://localhost','X-CareerMatch-Action':'1','X-CareerMatch-Account':account['id']}
        self.assertEqual(self.client.post('/api/pdf',files=files).status_code,409)
        response=self.client.post('/api/pdf',files=files,headers=headers)
        self.assertEqual(response.status_code,200,response.text)
        self.assertIn('Python SQL',response.json()['text'])
        self.assertEqual(response.headers['cache-control'],'no-store')
        self.assertEqual(self.client.post('/api/pdf',files={'file':('bad.pdf',b'bad','application/pdf')},headers=headers).status_code,422)
        self.assertEqual(self.client.post('/api/pdf',files={'file':('big.pdf',b'%PDF-'+b'x'*5000000,'application/pdf')},headers=headers).status_code,413)
        with patch.dict('os.environ',{'CAREERMATCH_PILOT_PDF':'0'}):
            self.assertEqual(self.client.post('/api/pdf',files=files,headers=headers).status_code,403)
        with patch.dict('os.environ',{'CAREERMATCH_ACCOUNT_MODE':'open'}):
            self.assertEqual(self.client.post('/api/pdf',files=files,headers=headers).status_code,200)
            with patch.dict('os.environ',{'CAREERMATCH_PILOT_EMAILS':'other@example.com'}):
                self.assertEqual(self.client.post('/api/pdf',files=files,headers=headers).status_code,403)

    @patch.dict('os.environ',{'CAREERMATCH_ACCOUNT_MODE':'open','CAREERMATCH_PILOT_EMAILS':'other@example.com'})
    def test_open_registration_without_pilot_features(self):
        account=self.login()
        status=self.client.get('/api/auth/me').json()
        self.assertEqual(status['account']['id'],account['id'])
        self.assertFalse(status['pilot'])
        self.assertFalse(status['pilot_features'])
        with patch.dict('os.environ',{'CAREERMATCH_PILOT_EMAILS':'test@example.com'}):
            self.assertTrue(self.client.get('/api/auth/me').json()['pilot_features'])
