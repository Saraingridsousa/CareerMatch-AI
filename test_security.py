import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
from security import ProviderBudget


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_validation_does_not_echo_input(self):
        result = self.client.post('/api/analyze', json={'cv': 'PRIVATE' * 5000, 'job': 'SQL'})
        self.assertEqual(result.status_code, 422)
        self.assertNotIn('PRIVATE', result.text)
        self.assertEqual(result.headers['cache-control'], 'no-store')

    def test_request_body_limit(self):
        result = self.client.post('/api/analyze', content=b'a' * 1_000_001)
        self.assertEqual(result.status_code, 413)

    def test_headers(self):
        result = self.client.get('/api/health')
        self.assertEqual(result.headers['x-content-type-options'], 'nosniff')
        self.assertEqual(result.headers['x-frame-options'], 'DENY')

    def test_budget_window(self):
        budget = ProviderBudget(2, 60)
        self.assertTrue(budget.allow(0))
        self.assertTrue(budget.allow(1))
        self.assertFalse(budget.allow(2))
        self.assertTrue(budget.allow(60))

    @patch('api.configured', return_value=True)
    @patch('api.provider_budget.allow', return_value=False)
    @patch('api.build_plan')
    def test_provider_budget(self, plan, allow, configured):
        response = self.client.post('/api/coach', json={
            'cv': 'Python', 'job': 'SQL', 'use_ai': True, 'consent': True})
        self.assertEqual(response.status_code, 429)
        plan.assert_not_called()

    @patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'1'})
    @patch('security.demo_budget.allow',return_value=False)
    def test_demo_budget_does_not_block_health_or_read_only_status(self,allow):
        result=self.client.post('/api/analyze',json={'cv':'Python','job':'SQL'})
        self.assertEqual(result.status_code,429)
        self.assertEqual(result.headers['retry-after'],'60')
        self.assertEqual(self.client.get('/api/health').status_code,200)
        self.assertEqual(self.client.get('/api/config').status_code,200)
        self.assertEqual(self.client.post('/api/semantic',json={'cv':'Python','job':'SQL'}).status_code,403)

    @patch.dict('os.environ',{'CAREERMATCH_PUBLIC_DEMO':'0'})
    @patch('security.BODY_DEADLINE',0)
    def test_total_body_deadline(self):
        self.assertEqual(self.client.post('/api/analyze',json={'cv':'Python','job':'SQL'}).status_code,408)
