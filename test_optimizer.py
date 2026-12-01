import unittest
from optimizer import review_resume


class OptimizerTests(unittest.TestCase):
    def test_sections_and_preservation(self):
        cv = 'Experiência profissional\nDesenvolvi um projeto Python.\nFormação acadêmica\nUFJF'
        report = review_resume(cv, 'Python\nDocker')
        self.assertEqual(report['draft'], cv)
        checks = {c['id']: c['detected'] for c in report['checks']}
        self.assertTrue(checks['experience'])
        self.assertTrue(checks['education'])
        self.assertFalse(checks['skills'])
        self.assertEqual(report['score'], 50)

    def test_no_invented_claims(self):
        cv = 'Sem experiência em Python\nEstudando SQL'
        result = review_resume(cv, 'Python\nSQL\nExcel')
        suggestions = {s['skill']: s for s in result['suggestions']}
        self.assertEqual(result['draft'], cv)
        self.assertEqual(suggestions['Python']['status'], 'negative')
        self.assertEqual(suggestions['SQL']['status'], 'learning')
        self.assertEqual(suggestions['Excel']['evidence'], [])

    def test_english_sections(self):
        checks = review_resume('Work experience\nProjects\nEducation', 'Python')['checks']
        self.assertEqual(sum(c['detected'] for c in checks), 4)
