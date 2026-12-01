import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
from optimizer import rewrite_excerpt
from interview import question_for


class RewriteTests(unittest.TestCase):
    @patch('optimizer.generate',return_value='Sugestão')
    def test_selected_excerpt_only(self, generate):
        self.assertEqual(rewrite_excerpt('Projeto com Python', 'Python'),'Sugestão')
        self.assertIn('Projeto com Python',generate.call_args.args[0])
        with self.assertRaises(ValueError):
            rewrite_excerpt('Projeto','invalid')

    @patch('api.rewrite_excerpt')
    def test_requires_consent_and_public_demo_disabled(self,rewrite):
        client=TestClient(app)
        data={'excerpt':'Projeto Python','skill':'Python'}
        self.assertEqual(client.post('/api/optimize/rewrite',json=data).status_code,422)
        with patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'1'}):
            self.assertEqual(client.post('/api/optimize/rewrite',json={**data,'consent':True}).status_code,403)
        rewrite.assert_not_called()

    def test_technical_question_specific(self):
        self.assertIn('JOIN',question_for('technical','SQL'))
        self.assertIn('duplicados',question_for('technical','Pandas'))
