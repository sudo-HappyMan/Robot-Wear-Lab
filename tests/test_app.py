import unittest
from app import app

# I check the dashboard's API with the test client before I blame the browser.
# The browser has plenty of other ways to ruin my afternoon.
class AppTests(unittest.TestCase):
    def setUp(self):self.client=app.test_client()
    def test_home_and_status(self):
        with self.client.get('/') as response:self.assertEqual(response.status_code,200)
        self.assertIn('download',self.client.get('/api/status').get_json())
    def test_export_allowlist(self):self.assertEqual(self.client.get('/api/export/secret').status_code,404)
    def test_invalid_operation(self):self.assertEqual(self.client.get('/api/cycle/9999/0').status_code,404)
    def test_foreign_origin_rejected(self):
        r=self.client.post('/api/run',json={'action':'all'},headers={'Origin':'https://example.com'})
        self.assertEqual(r.status_code,403)
    def test_invalid_actions_and_budgets(self):
        self.assertEqual(self.client.post('/api/run',json={'action':'delete'}).status_code,400)
        self.assertEqual(self.client.post('/api/run',json={'alpha':.01}).status_code,400)

if __name__=='__main__':unittest.main()
