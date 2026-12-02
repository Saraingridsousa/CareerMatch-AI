import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app


class PublicDemoTests(unittest.TestCase):
    @patch.dict('os.environ', {'CAREERMATCH_PUBLIC_DEMO': '1'})
    def test_demo_restrictions(self):
        client = TestClient(app)
        self.assertTrue(client.get('/api/config').json()['public_demo'])
        self.assertFalse(client.get('/api/ai/status').json()['configured'])
        self.assertEqual(client.post('/api/pdf', files={'file':('test.pdf',b'%PDF-','application/pdf')}).status_code, 403)
        self.assertEqual(client.post('/api/semantic', json={'cv':'Python','job':'SQL'}).status_code, 403)
        self.assertEqual(client.post('/api/coach', json={'cv':'Python','job':'SQL','use_ai':True,'consent':True}).status_code, 403)
        self.assertEqual(client.post('/api/interview/feedback', json={'kind':'technical','skill':'SQL','answer':'Resposta','use_ai':True,'consent':True}).status_code, 403)
        self.assertEqual(client.post('/api/analyze', json={'cv':'Python','job':'SQL'}).status_code, 200)
        self.assertEqual(client.post('/api/coach', json={'cv':'Python','job':'SQL'}).status_code, 200)

    @patch.dict('os.environ', {'CAREERMATCH_PUBLIC_DEMO': '0'})
    def test_local_mode(self):
        client = TestClient(app)
        self.assertFalse(client.get('/api/config').json()['public_demo'])
        self.assertEqual(client.post('/api/pdf', files={'file':('test.pdf',b'bad','application/pdf')}).status_code, 422)

    def test_release_version_matches_frontend(self):
        import json
        from pathlib import Path
        expected=json.loads((Path(__file__).parent/'frontend'/'package.json').read_text(encoding='utf-8'))['version']
        response=TestClient(app).get('/api/version')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json(),{'version':expected})
        self.assertEqual(response.headers['cache-control'],'no-store')
