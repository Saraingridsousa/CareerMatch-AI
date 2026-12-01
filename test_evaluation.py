import unittest
from evaluate import evaluate


class EvaluationTests(unittest.TestCase):
    def test_labelled_regression_cases(self):
        report = evaluate()
        self.assertEqual(report['failures'], [], report)
