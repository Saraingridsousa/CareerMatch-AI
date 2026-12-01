import unittest
from unittest.mock import patch
from semantic import suggestions, analyze_semantic, SemanticUnavailable
from engine import analyze


class FakeEncoder:
    def encode(self, texts, **kwargs):
        # Deterministic fixture, not an evaluation of real model accuracy.
        return [[1., 0.] for _ in texts]


class SemanticTests(unittest.TestCase):
    def test_semantic_does_not_change_lexical_score(self):
        cv = 'Construí painéis interativos para a equipe.'
        job = 'Power BI'
        self.assertEqual(analyze(cv, job)['score'], 0)
        result = suggestions(cv, job, FakeEncoder())
        self.assertEqual(result[0]['skill'], 'Power BI')
        self.assertEqual(result[0]['evidence'], cv)
        self.assertEqual(analyze(cv, job)['score'], 0)

    def test_negative_and_learning_not_suggested(self):
        self.assertEqual(suggestions('Sem experiência com Python', 'SQL', FakeEncoder()), [])
        self.assertEqual(suggestions('Estudando Python', 'SQL', FakeEncoder()), [])

    def test_existing_coverage_not_suggested(self):
        self.assertEqual(suggestions('Python', 'Python', FakeEncoder()), [])

    @patch.dict('os.environ', {'CAREERMATCH_EMBEDDING_MODEL': ''})
    def test_unconfigured(self):
        with self.assertRaises(SemanticUnavailable):
            analyze_semantic('Python', 'SQL')
