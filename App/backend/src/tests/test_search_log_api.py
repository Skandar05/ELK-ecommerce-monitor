import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from elasticsearch import ApiError

from app import app


class SearchLogApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.history_patcher = patch(
            "src.controllers.SearchLogController.SearchHistoryService.record"
        )
        self.history_patcher.start()
        self.addCleanup(self.history_patcher.stop)

    def test_search_supports_text_filters_date_bounds_and_pagination(self):
        elasticsearch_client = MagicMock(return_value=None)
        elasticsearch_client.search.return_value = {
            "hits": {
                "total": {"value": 21, "relation": "eq"},
                "hits": [
                    {
                        "_id": "event-1",
                        "_index": "logs-ecom-2026.12.08",
                        "_source": {
                            "service": "payment-service",
                            "message": "payment failed",
                        },
                    }
                ],
            }
        }

        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            response = self.client.get(
                "/api/v1/logs/search",
                query_string={
                    "q": "payment timeout",
                    "service": "payment-service",
                    "message": "payment failed",
                    "level": "ERROR",
                    "http_status": "502",
                    "from": "2026-12-01T00:00:00Z",
                    "to": "2026-12-08T23:59:59Z",
                    "page": "2",
                    "size": "10",
                },
            )

        self.assertEqual(response.status_code, 200, response.get_json())
        payload = response.get_json()
        self.assertEqual(payload["total"], 21)
        self.assertEqual(payload["page"], 2)
        self.assertEqual(payload["size"], 10)
        self.assertEqual(payload["pages"], 3)
        self.assertEqual(payload["results"][0]["id"], "event-1")

        arguments = elasticsearch_client.search.call_args.kwargs
        self.assertEqual(arguments["index"], "logs-ecom-v2-*")
        self.assertEqual(arguments["from_"], 10)
        self.assertEqual(arguments["size"], 10)
        query = arguments["query"]["bool"]
        self.assertEqual(
            query["must"][0]["bool"]["should"][0]["multi_match"]["query"],
            "payment timeout",
        )
        self.assertIn(
            {"term": {"service": "payment-service"}},
            query["filter"],
        )
        self.assertIn(
            {"term": {"http_status": 502}},
            query["filter"],
        )
        self.assertIn(
            {"match_phrase": {"message": "payment failed"}},
            query["filter"],
        )
        self.assertIn(
            {"range": {"@timestamp": {
                "gte": "2026-12-01T00:00:00Z",
                "lte": "2026-12-08T23:59:59Z",
            }}},
            query["filter"],
        )

    def test_search_without_filters_uses_defaults_and_match_all(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.return_value = {
            "hits": {"total": {"value": 0, "relation": "eq"}, "hits": []}
        }

        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            response = self.client.get("/api/v1/logs/search")

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json(), {
            "total": 0,
            "page": 1,
            "size": 25,
            "pages": 0,
            "results": [],
        })
        self.assertEqual(
            elasticsearch_client.search.call_args.kwargs["query"],
            {"match_all": {}},
        )

    def test_search_q_tolerates_spelling_mistakes(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.return_value = {
            "hits": {"total": {"value": 0, "relation": "eq"}, "hits": []}
        }

        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            response = self.client.get(
                "/api/v1/logs/search",
                query_string={"q": "datavase"},
            )

        self.assertEqual(response.status_code, 200, response.get_json())
        query = elasticsearch_client.search.call_args.kwargs["query"]
        clauses = query["bool"]["must"][0]["bool"]["should"]
        self.assertEqual(len(clauses), 3)
        self.assertEqual(
            clauses[0]["multi_match"]["query"],
            "datavase",
        )
        self.assertEqual(clauses[0]["multi_match"]["fuzziness"], "AUTO")
        self.assertEqual(clauses[0]["multi_match"]["operator"], "and")
        self.assertEqual(
            clauses[0]["multi_match"]["fields"],
            ["search_all", "message^3"],
        )
        self.assertTrue(clauses[0]["multi_match"]["lenient"])
        self.assertEqual(
            clauses[1]["multi_match"]["fields"],
            ["search_all.partial"],
        )
        self.assertEqual(clauses[1]["multi_match"]["operator"], "and")
        self.assertEqual(clauses[2]["multi_match"]["type"], "phrase")
        self.assertEqual(
            query["bool"]["must"][0]["bool"]["minimum_should_match"],
            1,
        )

    def test_search_records_only_query_filters_and_total_logs(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.return_value = {
            "hits": {"total": {"value": 17, "relation": "eq"}, "hits": []}
        }

        with (
            patch(
                "src.config.elasticsearch.elasticsearch_client",
                elasticsearch_client,
            ),
            patch(
                "src.controllers.SearchLogController.SearchHistoryService.record"
            ) as record_search,
        ):
            response = self.client.get(
                "/api/v1/logs/search",
                query_string={
                    "q": "gateway",
                    "service": "api-gateway",
                    "page": "2",
                    "size": "25",
                },
            )

        self.assertEqual(response.status_code, 200)
        record_search.assert_called_once_with(
            query="gateway",
            filters={"service": "api-gateway"},
            total_logs=17,
        )

    def test_search_history_endpoint_returns_saved_metadata(self):
        history = [{
            "id": "history-1",
            "query": "gateway",
            "filters": {"service": "api-gateway"},
            "total_logs": 17,
            "performed_at": "2026-12-29T12:00:00+00:00",
        }]

        with patch(
            "src.controllers.SearchHistoryController.SearchHistoryService.search_history",
            return_value={
                "total": 1,
                "page": 1,
                "size": 25,
                "pages": 1,
                "results": history,
            },
        ):
            response = self.client.get(
                "/api/v1/logs/search/history",
                query_string={"q": "gateway"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["results"], history)

    def test_search_history_endpoint_deletes_one_entry(self):
        with patch(
            "src.controllers.SearchHistoryController.SearchHistoryService.delete"
        ) as delete_search:
            response = self.client.delete(
                "/api/v1/logs/search/history/history-1"
            )

        self.assertEqual(response.status_code, 200)
        delete_search.assert_called_once_with("history-1")

    def test_search_validates_page_size_and_result_window(self):
        invalid_size = self.client.get(
            "/api/v1/logs/search",
            query_string={"size": "101"},
        )
        self.assertEqual(invalid_size.status_code, 422)

        elasticsearch_client = MagicMock()
        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            out_of_window = self.client.get(
                "/api/v1/logs/search",
                query_string={"page": "101", "size": "100"},
            )

        self.assertEqual(out_of_window.status_code, 400)
        elasticsearch_client.search.assert_not_called()

    def test_search_reports_unavailable_elasticsearch(self):
        with patch("src.config.elasticsearch.elasticsearch_client", None):
            response = self.client.get("/api/v1/logs/search")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.get_json()["error"],
            "Elasticsearch is not available",
        )

    def test_search_reports_unexpected_elasticsearch_failure(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.side_effect = RuntimeError("unexpected failure")

        with (
            patch(
                "src.config.elasticsearch.elasticsearch_client",
                elasticsearch_client,
            ),
            self.assertLogs(
                "src.controllers.SearchLogController",
                level="ERROR",
            ),
        ):
            response = self.client.get("/api/v1/logs/search")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.get_json()["error"],
            "Failed to search logs",
        )

    def test_search_maps_invalid_elasticsearch_query_to_bad_request(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.side_effect = ApiError(
            "invalid date range",
            meta=SimpleNamespace(status=400),
            body={},
        )

        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            response = self.client.get(
                "/api/v1/logs/search",
                query_string={"from": "not-a-date"},
            )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "Invalid search filters or date range",
        )

    def test_search_route_is_documented(self):
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        spec = response.get_json()
        operation = spec["paths"]["/api/v1/logs/search"]["get"]
        parameter_names = {parameter["name"] for parameter in operation["parameters"]}
        self.assertTrue({"q", "service", "message", "from", "to", "page", "size"}
                        .issubset(parameter_names))
        self.assertIn("500", operation["responses"])


if __name__ == "__main__":
    unittest.main()
