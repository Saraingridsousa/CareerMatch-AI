import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
from coach import build_plan
from ai_service import AIUnavailable


class CoachTests(unittest.TestCase):
    def test_local_plan(self):
        plan = build_plan('Python', 'Python\nSQL\nDiferencial: Excel', 3)
        self.assertEqual(len(plan['weeks']), 4)
        self.assertEqual(plan['weeks'][0]['focus'], 'SQL')
        self.assertTrue(all(w['hours'] == 3 for w in plan['weeks']))
        self.assertEqual(plan['mode'], 'local')

    @patch('coach.generate', return_value='Plano de estudo')
    def test_ai_receives_only_catalog_data(self, generate):
        result = build_plan('Python\nEMAIL_PRIVADO', 'SQL\nVAGA_PRIVADA', 5, True)
        self.assertEqual(result['mode'], 'gemini')
        prompt = generate.call_args.args[0]
        self.assertIn('SQL', prompt)
        self.assertNotIn('EMAIL_PRIVADO', prompt)
        self.assertNotIn('VAGA_PRIVADA', prompt)

    @patch('coach.generate', side_effect=AIUnavailable('Indisponível'))
    def test_fallback(self, generate):
        result = build_plan('Python', 'SQL', 5, True)
        self.assertEqual(result['mode'], 'local')
        self.assertTrue(result['warning'])

    @patch('coach.generate')
    def test_consent_required(self, generate):
        result = TestClient(app).post('/api/coach', json={'cv':'Python','job':'SQL','use_ai':True})
        self.assertEqual(result.status_code, 422)
        generate.assert_not_called()

    def test_no_catalog(self):
        result = build_plan('Texto', 'Vaga sem detalhes', 2)
        self.assertEqual(result['skills'], [])
        self.assertEqual(len(result['weeks']), 4)
