import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
class APITests(unittest.TestCase):
    def setUp(self): self.client=TestClient(app)
    def test_health(self): self.assertEqual(self.client.get('/api/health').json(),{'status':'ok'})
    def test_match(self):
        response=self.client.post('/api/analyze',json={'cv':'Python','job':'Python\nSQL'})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['score'],50)
    def test_blank(self): self.assertEqual(self.client.post('/api/analyze',json={'cv':' ','job':'SQL'}).status_code,422)
    def test_invalid_pdf(self): self.assertEqual(self.client.post('/api/pdf',files={'file':('bad.pdf',b'bad','application/pdf')}).status_code,422)

    @patch.dict('os.environ', {'CAREERMATCH_EMBEDDING_MODEL': ''})
    def test_semantic_unconfigured(self):
        response = self.client.post('/api/semantic', json={'cv':'Python','job':'SQL'})
        self.assertEqual(response.status_code, 503)

    def test_contextual_match(self):
        response = self.client.post('/api/analyze', json={'cv':'Não tenho experiência com Python','job':'Python'})
        self.assertEqual(response.json()['score'], 0)
        self.assertEqual(response.json()['rows'][0]['status'], 'negative')

    def test_optimizer_preserves_original(self):
        cv = 'Experiência\nProjeto Python\nEstudando SQL'
        response = self.client.post('/api/optimize', json={'cv':cv,'job':'Python\nSQL\nDocker'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['draft'], cv)
        self.assertEqual(response.json()['score'], 33)

    def test_optimizer_blank(self):
        self.assertEqual(self.client.post('/api/optimize', json={'cv':' ','job':'Python'}).status_code, 422)

    def test_compare(self):
        response = self.client.post('/api/compare', json={'cv':'Python','jobs':[{'title':'A','description':'Python'},{'title':'B','description':'SQL'}]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([j['score'] for j in response.json()['opportunities']], [100,0])

    def test_compare_limits(self):
        response = self.client.post('/api/compare', json={'cv':'Python','jobs':[{'title':'A','description':'SQL'}]*4})
        self.assertEqual(response.status_code, 422)
