import unittest
from fastapi.testclient import TestClient
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.main import app
from app.services.parser import ExplainParserService

class TestPlanLensParser(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.parser = ExplainParserService()
        self.fixture = [
            {
                "Plan": {
                    "Node Type": "Seq Scan",
                    "Relation Name": "orders",
                    "Plan Rows": 10,
                    "Actual Rows": 25000,
                    "Actual Loops": 1,
                    "Filter": "(status = 'PENDING'::text)",
                    "Rows Removed by Filter": 5000
                },
                "Execution Time": 35.4
            }
        ]

    def test_health_endpoint(self):
        res = self.client.get("/api/v1/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "healthy")

    def test_parser_service(self):
        res = self.parser.parse(self.fixture, raw_sql="SELECT * FROM orders WHERE status = 'PENDING'")
        self.assertEqual(res.summary.total_nodes, 1)
        self.assertTrue(res.nodes[0].missing_index_candidate)
        self.assertEqual(res.nodes[0].suggested_index_sql, "CREATE INDEX idx_orders_auto ON orders (status);")

    def test_explain_endpoint(self):
        res = self.client.post("/api/v1/explain", json={
            "sql_query": "SELECT * FROM orders WHERE status = 'PENDING'",
            "explain_json": self.fixture
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data["nodes"]), 1)
        self.assertEqual(data["missing_index_recommendations"][0]["table"], "orders")

if __name__ == "__main__":
    unittest.main()
