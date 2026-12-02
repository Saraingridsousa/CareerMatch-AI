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

    @patch('coach.generate', return_value='{"weeks":[' + ','.join('{"week":%d,"tasks":["Estudo","Prática","Revisão"],"deliverable":"Entrega de teste"}'%i for i in range(1,5)) + ']}')
    def test_ai_receives_only_catalog_data(self, generate):
        result = build_plan('Python\nEMAIL_PRIVADO', 'SQL\nVAGA_PRIVADA', 5, True)
        self.assertEqual(result['mode'], 'gemini')
        prompt = generate.call_args.args[0]
        self.assertIn('SQL', prompt)
        self.assertTrue(generate.call_args.kwargs['json_output'])
        self.assertEqual(result['weeks'][0]['focus'],'SQL')
        self.assertEqual(result['weeks'][0]['tasks'],['Estudo','Prática','Revisão'])
        self.assertIsNone(result['ai_advice'])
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

    @patch('coach.generate',return_value='### Resposta fora do formato')
    def test_invalid_ai_keeps_local(self,generate):
        plan = build_plan('Python','SQL',5,True)
        self.assertEqual(plan['mode'],'local')
        self.assertEqual(plan['weeks'],build_plan('Python','SQL',5)['weeks'])
        self.assertTrue(plan['warning'])

    def test_specific_practice(self):
        plan = build_plan('Python','Comunicação\nTestes\nInglês\nLinux')
        self.assertTrue(any('pytest' in task for week in plan['weeks'] for task in week['tasks']))
        self.assertTrue(any('três minutos' in task for week in plan['weeks'] for task in week['tasks']))

    @patch('coach.generate',return_value='{"weeks":[{"week":1,"tasks":["a","b","c"],"deliverable":"d"}]}')
    def test_partial_ai_rejected(self,generate):
        self.assertEqual(build_plan('Python','SQL',5,True)['mode'],'local')

    def test_duplicate_weeks_rejected(self):
        import json
        from coach import integrate_ai
        weeks=build_plan('Python','SQL')['weeks']
        raw=json.dumps({'weeks':[{'week':1,'tasks':['a','b','c'],'deliverable':'d'} for _ in range(4)]})
        with self.assertRaises(ValueError):
            integrate_ai(raw,weeks)
