import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from elasticsearch import ApiError

from app import app


def empty_window(include_details=False):
    window = {
        "doc_count": 0,
        "transactions": {"doc_count": 0},
        "orders": {"doc_count": 0},
        "errors": {"doc_count": 0},
        "suspicious": {"doc_count": 0},
        "availability": {
            "doc_count": 0,
            "server_errors": {"doc_count": 0},
        },
        "processing_time": {"average": {"value": None}},
        "sessions": {"buckets": []},
    }
    if include_details:
        window.update({
            "levels": {"buckets": []},
            "services": {"buckets": []},
            "error_types": {"types": {"buckets": []}},
            "transactions_timeline": {
                "buckets": {"buckets": []},
            },
            "recent": {"hits": {"hits": []}},
        })
    return window


def empty_aggregation_response():
    return {
        "aggregations": {
            "current": empty_window(include_details=True),
            "previous": empty_window(),
        },
    }


class LogStatsApiTests(unittest.TestCase):
    def setUp(self):
        self.testing_patch = patch.dict(app.config, {"TESTING": True})
        self.testing_patch.start()
        self.addCleanup(self.testing_patch.stop)

        self.client = app.test_client()

    def test_stats_aggregate_generated_log_fields_and_comparison(self):
        result = empty_aggregation_response()
        current = result["aggregations"]["current"]
        previous = result["aggregations"]["previous"]
        current.update({
            "doc_count": 10,
            "transactions": {"doc_count": 2},
            "orders": {"doc_count": 2},
            "errors": {"doc_count": 1},
            "suspicious": {"doc_count": 1},
            "availability": {
                "doc_count": 10,
                "server_errors": {"doc_count": 1},
            },
            "processing_time": {"average": {"value": 1250}},
            "sessions": {
                "buckets": [
                    {
                        "key": "session-1",
                        "statuses": {
                            "buckets": [
                                {"key": "checkout_started"},
                                {"key": "order_completed"},
                                {"key": "add_to_cart"},
                            ],
                        },
                    },
                    {
                        "key": "session-2",
                        "statuses": {
                            "buckets": [
                                {"key": "checkout_started"},
                                {"key": "add_to_cart"},
                                {"key": "cart_abandoned"},
                            ],
                        },
                    },
                    {
                        "key": "session-3",
                        "statuses": {
                            "buckets": [
                                {"key": "add_to_cart"},
                                {"key": "cart_abandoned"},
                            ],
                        },
                    },
                ],
            },
            "levels": {
                "buckets": [
                    {"key": "INFO", "doc_count": 7},
                    {"key": "ERROR", "doc_count": 2},
                ],
            },
            "services": {
                "buckets": [
                    {"key": "payment-service", "doc_count": 5},
                ],
            },
            "error_types": {
                "types": {
                    "buckets": [
                        {"key": "payment", "doc_count": 1},
                    ],
                },
            },
            "transactions_timeline": {
                "buckets": {
                    "buckets": [
                        {
                            "key_as_string": "2026-12-08T00:00:00.000Z",
                            "doc_count": 2,
                        },
                    ],
                },
            },
            "recent": {
                "hits": {
                    "hits": [
                        {
                            "_id": "event-1",
                            "_index": "logs-ecom-2026.12.08",
                            "_source": {
                                "event_type": "payment",
                                "level": "ERROR",
                                "service": "payment-service",
                            },
                        },
                    ],
                },
            },
        })
        previous.update({
            "doc_count": 5,
            "transactions": {"doc_count": 1},
            "orders": {"doc_count": 1},
            "errors": {"doc_count": 2},
            "suspicious": {"doc_count": 1},
            "availability": {
                "doc_count": 5,
                "server_errors": {"doc_count": 1},
            },
            "processing_time": {"average": {"value": 2500}},
            "sessions": {
                "buckets": [
                    {
                        "key": "previous-session",
                        "statuses": {
                            "buckets": [
                                {"key": "checkout_started"},
                                {"key": "add_to_cart"},
                                {"key": "cart_abandoned"},
                            ],
                        },
                    },
                ],
            },
        })

        elasticsearch_client = MagicMock()
        elasticsearch_client.search.return_value = result
        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            response = self.client.get(
                "/api/v1/logs/stats",
                query_string={
                    "period": "custom",
                    "from": "2026-12-08T00:00:00Z",
                    "to": "2026-12-09T00:00:00Z",
                },
            )

        self.assertEqual(response.status_code, 200, response.get_json())
        payload = response.get_json()
        current_stats = payload["current"]
        self.assertEqual(payload["period"], "custom")
        self.assertEqual(payload["interval"], "hour")
        self.assertEqual(current_stats["total_logs"], 10)
        self.assertEqual(current_stats["transactions"], 2)
        self.assertEqual(current_stats["orders"], 2)
        self.assertEqual(current_stats["errors"], 1)
        self.assertEqual(current_stats["error_rate"], 10)
        self.assertEqual(current_stats["suspicious"], 1)
        self.assertEqual(current_stats["conversion_rate"], 50)
        self.assertEqual(current_stats["cart_abandonment_rate"], 66.67)
        self.assertEqual(current_stats["average_processing_time_ms"], 1250)
        self.assertEqual(current_stats["availability_rate"], 90)
        self.assertEqual(payload["comparison"]["total_logs_percent"], 100)
        self.assertEqual(payload["comparison"]["errors_percent"], -50)
        self.assertEqual(payload["comparison"]["availability_rate_points"], 10)
        self.assertEqual(payload["levels"][0], {"name": "INFO", "count": 7})
        self.assertEqual(payload["error_types"][0]["name"], "payment")
        self.assertEqual(payload["services"][0]["name"], "payment-service")
        self.assertEqual(payload["transactions_timeline"][0]["count"], 2)
        self.assertEqual(payload["recent"][0]["id"], "event-1")
        self.assertFalse(payload["partial"])

        arguments = elasticsearch_client.search.call_args.kwargs
        self.assertEqual(arguments["index"], "logs-ecom-v2-*")
        self.assertEqual(arguments["size"], 0)
        self.assertFalse(arguments["track_total_hits"])
        self.assertEqual(
            arguments["aggs"]["current"]["filter"]["range"]["@timestamp"]["gte"],
            "2026-12-08T00:00:00Z",
        )
        self.assertEqual(
            arguments["aggs"]["current"]["aggs"]["sessions"]["terms"]["size"],
            5000,
        )
        current_aggs = arguments["aggs"]["current"]["aggs"]
        self.assertEqual(
            current_aggs["transactions"]["filter"],
            {"term": {"event_type": "payment"}},
        )
        self.assertEqual(
            current_aggs["errors"]["filter"],
            {"term": {"level": "ERROR"}},
        )
        self.assertEqual(
            current_aggs["suspicious"]["filter"],
            {"term": {"is_suspicious": True}},
        )
        self.assertEqual(
            current_aggs["processing_time"]["aggs"]["average"]["avg"]["field"],
            "processing_time_ms",
        )

    def test_stats_without_matching_logs_returns_zero_counts(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.return_value = empty_aggregation_response()
        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            response = self.client.get(
                "/api/v1/logs/stats",
                query_string={
                    "period": "custom",
                    "from": "2026-12-08T00:00:00Z",
                    "to": "2026-12-09T00:00:00Z",
                },
            )

        self.assertEqual(response.status_code, 200, response.get_json())
        payload = response.get_json()
        self.assertEqual(payload["current"]["total_logs"], 0)
        self.assertEqual(payload["current"]["transactions"], 0)
        self.assertEqual(payload["current"]["error_rate"], 0)
        self.assertIsNone(payload["current"]["conversion_rate"])
        self.assertIsNone(payload["current"]["cart_abandonment_rate"])
        self.assertIsNone(payload["current"]["availability_rate"])
        self.assertIsNone(payload["current"]["average_processing_time_ms"])
        self.assertEqual(payload["transactions_timeline"], [])
        self.assertEqual(payload["recent"], [])

    def test_stats_accepts_all_preset_periods(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.return_value = empty_aggregation_response()
        expected_intervals = {
            "all": "year",
            "today": "hour",
            "7d": "day",
            "30d": "day",
        }

        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            for period, interval in expected_intervals.items():
                with self.subTest(period=period):
                    response = self.client.get(
                        "/api/v1/logs/stats",
                        query_string={"period": period},
                    )

                    self.assertEqual(response.status_code, 200, response.get_json())
                    self.assertEqual(response.get_json()["period"], period)
                    self.assertEqual(response.get_json()["interval"], interval)

    def test_stats_defaults_to_all_periods(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.return_value = empty_aggregation_response()

        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            response = self.client.get("/api/v1/logs/stats")

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["period"], "all")
        self.assertEqual(response.get_json()["interval"], "year")

    def test_stats_validates_periods_and_custom_dates(self):
        invalid_period = self.client.get(
            "/api/v1/logs/stats",
            query_string={"period": "24h"},
        )
        missing_bound = self.client.get(
            "/api/v1/logs/stats",
            query_string={"from": "2026-12-08T00:00:00Z"},
        )
        invalid_date = self.client.get(
            "/api/v1/logs/stats",
            query_string={
                "period": "custom",
                "from": "not-a-date",
                "to": "2026-12-09T00:00:00Z",
            },
        )
        reversed_range = self.client.get(
            "/api/v1/logs/stats",
            query_string={
                "period": "custom",
                "from": "2026-12-09T00:00:00Z",
                "to": "2026-12-08T00:00:00Z",
            },
        )

        self.assertEqual(invalid_period.status_code, 422)
        self.assertEqual(missing_bound.status_code, 400)
        self.assertEqual(invalid_date.status_code, 400)
        self.assertEqual(reversed_range.status_code, 400)

    def test_stats_reports_unavailable_elasticsearch(self):
        with patch("src.config.elasticsearch.elasticsearch_client", None):
            response = self.client.get("/api/v1/logs/stats")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.get_json()["error"],
            "Elasticsearch is not available",
        )

    def test_stats_reports_unexpected_elasticsearch_failure(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.side_effect = RuntimeError("unexpected failure")
        with (
            patch(
                "src.config.elasticsearch.elasticsearch_client",
                elasticsearch_client,
            ),
            self.assertLogs("src.controllers.LogStatsController", level="ERROR"),
        ):
            response = self.client.get("/api/v1/logs/stats")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.get_json()["error"],
            "Failed to calculate log statistics",
        )

    def test_stats_maps_elasticsearch_bad_request(self):
        elasticsearch_client = MagicMock()
        elasticsearch_client.search.side_effect = ApiError(
            "invalid range",
            meta=SimpleNamespace(status=400),
            body={},
        )
        with patch(
            "src.config.elasticsearch.elasticsearch_client",
            elasticsearch_client,
        ):
            response = self.client.get("/api/v1/logs/stats")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "Invalid stats date range",
        )

    def test_stats_route_is_documented(self):
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        operation = response.get_json()["paths"]["/api/v1/logs/stats"]["get"]
        parameter_names = {parameter["name"] for parameter in operation["parameters"]}
        self.assertTrue({"period", "from", "to"}.issubset(parameter_names))
        self.assertIn("200", operation["responses"])
        self.assertIn("503", operation["responses"])


if __name__ == "__main__":
    unittest.main()
