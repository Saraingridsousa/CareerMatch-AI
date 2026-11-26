import unittest
from engine import analyze
class EngineTests(unittest.TestCase):
    def test_weights(self):
        self.assertEqual(analyze('Python','Python\nSQL\nDiferencial: Excel')['score'],40)
    def test_no_skills(self):
        self.assertIsNone(analyze('Python','Vaga sem detalhes')['score'])
    def test_boundaries(self):
        self.assertFalse(analyze('JavaScript','Java')['rows'][0]['found'])
    def test_accents(self):
        self.assertEqual(analyze('Automação','Automacao')['score'],100)
if __name__=='__main__': unittest.main()
