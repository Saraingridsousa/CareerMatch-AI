import unittest
from analytics import compare_opportunities


class AnalyticsTests(unittest.TestCase):
    def test_weighted_groups_and_categories(self):
        item = compare_opportunities('Python', [{'title':'A','description':'Python\nSQL\nDiferencial: Excel'}])['opportunities'][0]
        self.assertEqual(item['score'], 40)
        self.assertEqual(item['required']['score'], 50)
        self.assertEqual(item['optional']['score'], 0)
        self.assertEqual(sum(c['total'] for c in item['categories']), 5)
        self.assertEqual(item['missing'], ['SQL','Excel'])

    def test_no_recognized_requirements(self):
        item = compare_opportunities('Python', [{'title':'A','description':'Vaga sem detalhes'}])['opportunities'][0]
        self.assertIsNone(item['score'])
        self.assertTrue(all(c['score'] is None for c in item['categories']))

    def test_input_order_preserved(self):
        data = compare_opportunities('Python', [{'title':'B','description':'SQL'},{'title':'A','description':'Python'}])
        self.assertEqual([j['title'] for j in data['opportunities']], ['B','A'])
