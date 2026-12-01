import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
from interview import questions, feedback
from ai_service import AIUnavailable


class InterviewTests(unittest.TestCase):
    def test_questions_prioritize_gaps(self):
        items = questions('Python', 'Python\nSQL\nDiferencial: Excel')['questions']
        self.assertEqual(items[0]['skill'], 'SQL')
        self.assertEqual(len(items), 5)
        self.assertEqual(items[-1]['kind'], 'learning')

    def test_generic_questions(self):
        self.assertEqual(len(questions('Python', 'Vaga sem detalhes')['questions']), 2)

    def test_local_feedback(self):
        result = feedback('technical', 'Python', 'Eu escreveria um script.')
        self.assertEqual(result['mode'], 'local')
        self.assertTrue(result['rubric'])
        self.assertTrue(result['tips'])

    @patch('interview.generate')
    def test_consent_required(self, generate):
        response = TestClient(app).post('/api/interview/feedback', json={
            'kind':'technical','skill':'SQL','answer':'Minha resposta','use_ai':True})
        self.assertEqual(response.status_code, 422)
        generate.assert_not_called()

    @patch('interview.generate', return_value='Feedback de prática')
    def test_ai_feedback(self, generate):
        result = feedback('technical', 'SQL', 'Usaria JOIN.', True)
        self.assertEqual(result['mode'], 'gemini')
        self.assertIn('Usaria JOIN.', generate.call_args.args[0])

    @patch('interview.generate', side_effect=AIUnavailable('Indisponível'))
    def test_fallback(self, generate):
        result = feedback('challenge', None, 'Meu projeto.', True)
        self.assertEqual(result['mode'], 'local')
        self.assertTrue(result['warning'])

    def test_invalid_skill(self):
        response = TestClient(app).post('/api/interview/feedback', json={
            'kind':'technical','skill':'unknown','answer':'Resposta'})
        self.assertEqual(response.status_code, 422)
