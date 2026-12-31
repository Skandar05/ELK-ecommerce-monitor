import io
import json
import os
import re
import tempfile
import unittest
from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from bson import ObjectId

from app import app
from src.config import MongoDB


class MemoryCursor(list):
    def sort(self, key, direction):
        return MemoryCursor(sorted(
            self,
            key=lambda document: document.get(key, datetime.min.replace(tzinfo=timezone.utc)),
            reverse=direction < 0,
        ))

    def skip(self, count):
        return MemoryCursor(self[count:])

    def limit(self, count):
        return MemoryCursor(self[:count])


class MemoryCollection:
    def __init__(self):
        self.documents = {}

    def insert_one(self, document):
        object_id = ObjectId()
        stored = deepcopy(document)
        stored["_id"] = object_id
        self.documents[object_id] = stored
        return SimpleNamespace(inserted_id=object_id)

    @staticmethod
    def _matches(document, query):
        for key, expected in query.items():
            actual = document.get(key)
            if isinstance(expected, dict) and "$regex" in expected:
                flags = re.IGNORECASE if expected.get("$options") == "i" else 0
                if re.search(expected["$regex"], actual or "", flags) is None:
                    return False
            elif isinstance(expected, dict):
                if "$gte" in expected and actual < expected["$gte"]:
                    return False
                if "$lte" in expected and actual > expected["$lte"]:
                    return False
            elif actual != expected:
                return False
        return True

    def find(self, query=None):
        query = query or {}
        documents = [
            document
            for document in deepcopy(list(self.documents.values()))
            if self._matches(document, query)
        ]
        return MemoryCursor(documents)

    def count_documents(self, query):
        return sum(
            self._matches(document, query)
            for document in self.documents.values()
        )

    def find_one(self, query):
        document = self.documents.get(query["_id"])
        return deepcopy(document) if document else None

    def update_one(self, query, update):
        document = self.documents.get(query["_id"])
        if document is None:
            return SimpleNamespace(matched_count=0)
        document.update(deepcopy(update["$set"]))
        return SimpleNamespace(matched_count=1)

    def delete_one(self, query):
        deleted = self.documents.pop(query["_id"], None)
        return SimpleNamespace(deleted_count=1 if deleted else 0)


class MemoryDatabase:
    def __init__(self):
        self.collection = MemoryCollection()

    def __getitem__(self, name):
        if name != "files":
            raise AssertionError(f"Unexpected collection: {name}")
        return self.collection


class FileApiTests(unittest.TestCase):
    def test_root_route(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["name"], "ELK ecommerce monitor API")

    def setUp(self):
        self.testing_patch = patch.dict(app.config, {"TESTING": True})
        self.testing_patch.start()
        self.addCleanup(self.testing_patch.stop)

        self.database = MemoryDatabase()
        self.database_patch = patch.object(MongoDB, "db", self.database)
        self.database_patch.start()
        self.addCleanup(self.database_patch.stop)

        temporary_directory = tempfile.TemporaryDirectory()
        self.upload_directory = temporary_directory.name
        self.addCleanup(temporary_directory.cleanup)
        self.upload_config_patch = patch.dict(
            app.config,
            {"UPLOAD_FOLDER": self.upload_directory},
        )
        self.upload_config_patch.start()
        self.addCleanup(self.upload_config_patch.stop)

        self.client = app.test_client()

    def upload(self, path="/api/v1/files/", filename="orders.json", content=b'{"id": 1}'):
        return self.client.post(
            path,
            data={"file": (io.BytesIO(content), filename)},
            content_type="multipart/form-data",
        )

    def create_file(self, path="/api/v1/files/", filename="orders.json", content=b'{"id": 1}'):
        response = self.upload(path=path, filename=filename, content=content)
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()["id"]

    def test_rest_upload_list_get_update_delete_flow(self):
        response = self.upload()
        self.assertEqual(response.status_code, 201, response.get_json())
        uploaded = response.get_json()
        file_id = uploaded["id"]
        self.assertEqual(uploaded["file"]["NbLog"], 1)
        self.assertEqual(uploaded["file"]["status"], "waiting")
        self.assertEqual(uploaded["file"]["filename"], "orders.json")
        self.assertEqual(uploaded["file"]["format"], "json")
        self.assertEqual(uploaded["file"]["taille"], len(b'{"id": 1}'))
        self.assertTrue(uploaded["file"]["importDate"].endswith("+00:00"))

        stored_document = self.database.collection.find_one({"_id": ObjectId(file_id)})
        stored_path = os.path.join(self.upload_directory, stored_document["storageName"])
        self.assertTrue(os.path.isfile(stored_path))

        listed = self.client.get("/api/v1/files/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.get_json()), 1)

        retrieved = self.client.get(f"/api/v1/files/{file_id}")
        self.assertEqual(retrieved.status_code, 200)
        self.assertEqual(retrieved.get_json()["status"], "waiting")

        updated = self.client.patch(
            f"/api/v1/files/{file_id}",
            json={"status": "processing"},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["file"]["status"], "processing")

        put_response = self.client.put(
            f"/api/v1/files/{file_id}",
            json={"status": "completed"},
        )
        self.assertEqual(put_response.status_code, 200)
        self.assertEqual(put_response.get_json()["file"]["status"], "completed")

        deleted = self.client.delete(f"/api/v1/files/{file_id}")
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(os.path.exists(stored_path))
        self.assertEqual(self.client.get(f"/api/v1/files/{file_id}").status_code, 404)

    def test_file_history_search_filters_and_paginates(self):
        first_id = self.create_file(filename="orders-a.json")
        second_id = self.create_file(filename="orders-b.json")
        self.create_file(filename="payments.csv", content=b"id\n1\n")
        self.database.collection.documents[ObjectId(first_id)]["importDate"] = (
            datetime(2026, 12, 1, tzinfo=timezone.utc)
        )
        self.database.collection.documents[ObjectId(second_id)]["importDate"] = (
            datetime(2026, 12, 2, tzinfo=timezone.utc)
        )

        response = self.client.get(
            "/api/v1/files/history",
            query_string={
                "q": "ORDERS",
                "format": "json",
                "status": "waiting",
                "from": "2026-12-01T00:00:00Z",
                "to": "2026-12-02T00:00:00Z",
                "page": "1",
                "size": "1",
            },
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        payload = response.get_json()
        self.assertEqual(payload["total"], 2)
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["size"], 1)
        self.assertEqual(payload["pages"], 2)
        self.assertEqual(payload["results"][0]["id"], second_id)

    def test_file_history_search_validates_date_range_and_pagination(self):
        invalid_date = self.client.get(
            "/api/v1/files/history",
            query_string={"from": "not-a-date"},
        )
        self.assertEqual(invalid_date.status_code, 400)

        reversed_range = self.client.get(
            "/api/v1/files/history",
            query_string={
                "from": "2026-12-02T00:00:00Z",
                "to": "2026-12-01T00:00:00Z",
            },
        )
        self.assertEqual(reversed_range.status_code, 400)

        invalid_size = self.client.get(
            "/api/v1/files/history",
            query_string={"size": "101"},
        )
        self.assertEqual(invalid_size.status_code, 422)

        out_of_window = self.client.get(
            "/api/v1/files/history",
            query_string={"page": "101", "size": "100"},
        )
        self.assertEqual(out_of_window.status_code, 400)

    def test_preview_returns_first_ten_records_for_supported_formats(self):
        cases = [
            (
                "events.json",
                json.dumps([{"event_id": f"event-{index}"} for index in range(12)]).encode(),
                lambda line: line["event_id"],
            ),
            (
                "events.csv",
                (
                    "event_id\n"
                    + "".join(f"event-{index}\n" for index in range(12))
                ).encode(),
                lambda line: line["event_id"],
            ),
            (
                "events.txt",
                "".join(f"line-{index}\n" for index in range(12)).encode(),
                lambda line: line["message"],
            ),
        ]

        for filename, content, get_value in cases:
            with self.subTest(filename=filename):
                file_id = self.create_file(filename=filename, content=content)
                response = self.client.get(
                    f"/api/v1/files/{file_id}/preview",
                )

                self.assertEqual(response.status_code, 200, response.get_json())
                payload = response.get_json()
                self.assertEqual(payload["total_logs"], 12)
                self.assertEqual(payload["preview_count"], 10)
                self.assertTrue(payload["has_more"])
                self.assertEqual(
                    [get_value(line) for line in payload["lines"]],
                    [f"line-{index}" if filename.endswith(".txt")
                     else f"event-{index}" for index in range(10)],
                )

    def test_preview_handles_short_missing_and_deleted_files(self):
        file_id = self.create_file()
        response = self.client.get(f"/api/v1/files/{file_id}/preview")
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["preview_count"], 1)
        self.assertFalse(response.get_json()["has_more"])

        missing = self.client.get(
            f"/api/v1/files/{ObjectId()}/preview",
        )
        self.assertEqual(missing.status_code, 404)

        stored_document = self.database.collection.find_one(
            {"_id": ObjectId(file_id)},
        )
        os.unlink(os.path.join(self.upload_directory, stored_document["storageName"]))
        deleted_content = self.client.get(
            f"/api/v1/files/{file_id}/preview",
        )
        self.assertEqual(deleted_content.status_code, 404)
        self.assertEqual(
            deleted_content.get_json()["error"],
            "Stored upload file not found",
        )

    def test_legacy_routes_are_not_exposed(self):
        file_id = self.create_file()
        self.assertEqual(self.client.post("/api/v1/files/Add", data={}).status_code, 405)
        self.assertEqual(self.client.get("/api/v1/files/GetAll").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/files/get/{file_id}").status_code, 404)
        self.assertEqual(
            self.client.delete(f"/api/v1/files/delete/{file_id}").status_code,
            404,
        )

    def test_streams_json_lines_to_logstash_and_completes_file(self):
        content = b'{"event_id":"event-1"}\n{"event_id":"event-2"}\n'
        file_id = self.create_file(filename="events.json", content=content)
        connection = MagicMock()
        connection.__enter__.return_value = connection

        with (
            patch("src.controllers.log_stream_controller.socket.create_connection",
                  return_value=connection) as connect,
            patch.dict(os.environ, {"LOGSTASH_HOST": "logstash", "LOGSTASH_PORT": "5000"}),
        ):
            response = self.client.post(f"/api/v1/files/{file_id}/stream")

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["streamed"], 2)
        connect.assert_called_once_with(("logstash", 5000), timeout=10)
        events = [
            json.loads(call.args[0])
            for call in connection.sendall.call_args_list
        ]
        self.assertEqual([event["event_id"] for event in events], ["event-1", "event-2"])
        self.assertTrue(all(event["source_format"] == "json" for event in events))
        self.assertTrue(all(event["source_file"] == "events.json" for event in events))
        self.assertEqual(
            self.client.get(f"/api/v1/files/{file_id}").get_json()["status"],
            "completed",
        )

    def test_streams_json_arrays_as_individual_records(self):
        file_id = self.create_file(
            filename="events.json",
            content=b'[{"event_id":"event-1"}, {"event_id":"event-2"}]',
        )
        connection = MagicMock()
        connection.__enter__.return_value = connection

        with patch(
            "src.controllers.log_stream_controller.socket.create_connection",
            return_value=connection,
        ):
            response = self.client.post(f"/api/v1/files/{file_id}/stream")

        self.assertEqual(response.status_code, 200, response.get_json())
        events = [
            json.loads(call.args[0])
            for call in connection.sendall.call_args_list
        ]
        self.assertEqual([event["event_id"] for event in events], ["event-1", "event-2"])

    def test_streams_csv_and_text_records_as_json_lines(self):
        cases = [
            (
                "orders.csv",
                b"event_id,amount,is_bot,tags,extra_data\n"
                b",,,,\n"
                b'event-1,12.5,False,one,"{""page"":""home""}"\n',
                "csv",
            ),
            ("events.txt", b"first event\n\nsecond event\n", "txt"),
        ]

        for filename, content, expected_format in cases:
            with self.subTest(filename=filename):
                file_id = self.create_file(filename=filename, content=content)
                connection = MagicMock()
                connection.__enter__.return_value = connection
                with patch(
                    "src.controllers.log_stream_controller.socket.create_connection",
                    return_value=connection,
                ):
                    response = self.client.post(f"/api/v1/files/{file_id}/stream")

                self.assertEqual(response.status_code, 200, response.get_json())
                events = [
                    json.loads(call.args[0])
                    for call in connection.sendall.call_args_list
                ]
                self.assertEqual(
                    response.get_json()["streamed"],
                    1 if expected_format == "csv" else 2,
                )
                self.assertTrue(all(
                    event["source_format"] == expected_format for event in events
                ))
                if expected_format == "csv":
                    self.assertEqual(events[0]["amount"], 12.5)
                    self.assertIs(events[0]["is_bot"], False)
                    self.assertEqual(events[0]["tags"], ["one"])
                    self.assertEqual(events[0]["extra_data"], {"page": "home"})
                else:
                    self.assertEqual(
                        [event["message"] for event in events],
                        ["first event", "second event"],
                    )

    def test_logstash_connection_failure_marks_file_failed(self):
        file_id = self.create_file()
        with (
            patch(
                "src.controllers.log_stream_controller.socket.create_connection",
                side_effect=OSError("connection refused"),
            ),
            self.assertLogs("src.controllers.log_stream_controller", level="ERROR"),
        ):
            response = self.client.post(f"/api/v1/files/{file_id}/stream")

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            self.client.get(f"/api/v1/files/{file_id}").get_json()["status"],
            "failed",
        )

    def test_json_csv_and_txt_record_counts(self):
        cases = [
            ("array.json", b'[{"id": 1}, {"id": 2}]', 2),
            ("lines.json", b'{"id": 1}\n{"id": 2}\n', 2),
            ("orders.csv", b"id,event\n1,created\n2,paid\n", 2),
            ("orders.txt", b"first log\n\n second log \n", 2),
        ]
        for filename, content, expected_count in cases:
            with self.subTest(filename=filename):
                response = self.upload(filename=filename, content=content)
                self.assertEqual(response.status_code, 201, response.get_json())
                self.assertEqual(response.get_json()["file"]["NbLog"], expected_count)
                self.assertEqual(
                    response.get_json()["file"]["format"],
                    filename.rsplit(".", 1)[1],
                )

    def test_invalid_uploads_and_size_limit(self):
        invalid_uploads = [
            ("unsupported.pdf", b"not supported"),
            ("invalid.json", b"{bad json"),
            ("scalar-records.json", b'[{"id": 1}, "not a record"]'),
            ("invalid-type.json", b'{"http_status":"not-an-integer"}'),
            ("invalid-number.json", b'{"amount":1e10000}'),
            ("invalid-time.json", b'{"@timestamp":"not-a-time"}'),
            ("empty-array.json", b"[]"),
            ("malformed.csv", b"a,b\n,,extra\n"),
            ("invalid-type.csv", b"http_status\nnot-an-integer\n"),
            ("empty.csv", b"event_id,message\n"),
            ("empty.txt", b" \n\t\n"),
            ("invalid.txt", b"\xff"),
        ]
        for filename, content in invalid_uploads:
            with self.subTest(filename=filename):
                response = self.upload(filename=filename, content=content)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())

        with patch("src.services.FileService.MAX_UPLOAD_BYTES", 3):
            oversized = self.upload(filename="large.txt", content=b"four")
        self.assertEqual(oversized.status_code, 413)

    def test_missing_upload_is_documented_validation_error(self):
        response = self.client.post("/api/v1/files/", data={})
        self.assertEqual(response.status_code, 422)

    def test_missing_and_invalid_ids_return_not_found(self):
        for path in (
            "/api/v1/files/not-an-object-id",
            f"/api/v1/files/{ObjectId()}",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)
                self.assertEqual(self.client.delete(path).status_code, 404)
                self.assertEqual(
                    self.client.patch(path, json={"status": "failed"}).status_code,
                    404,
                )

    def test_update_only_allows_valid_status_values(self):
        file_id = self.create_file()
        for payload in ({}, {"status": "unknown"}, {"NbLog": 15}):
            with self.subTest(payload=payload):
                response = self.client.patch(f"/api/v1/files/{file_id}", json=payload)
                self.assertIn(response.status_code, (400, 422))

    def test_openapi_documents_upload_and_file_routes(self):
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        spec = response.get_json()
        self.assertIn("/api/v1/files/", spec["paths"])
        upload_operation = spec["paths"]["/api/v1/files/"]["post"]
        self.assertIn("multipart/form-data", upload_operation["requestBody"]["content"])
        upload_schema = upload_operation["requestBody"]["content"]["multipart/form-data"]["schema"]
        if "$ref" in upload_schema:
            schema_name = upload_schema["$ref"].rsplit("/", 1)[-1]
            upload_schema = spec["components"]["schemas"][schema_name]
        self.assertEqual(upload_schema["properties"]["file"]["format"], "binary")
        self.assertIn("/api/v1/files/{file_id}", spec["paths"])
        self.assertIn("/api/v1/files/history", spec["paths"])
        self.assertIn("/api/v1/files/{file_id}/preview", spec["paths"])
        self.assertIn(
            "get",
            spec["paths"]["/api/v1/files/{file_id}/preview"],
        )
        self.assertIn("/api/health", spec["paths"])
        self.assertTrue({"get", "put", "patch", "delete"}.issubset(
            spec["paths"]["/api/v1/files/{file_id}"]
        ))
        self.assertIn("/api/v1/files/{file_id}/stream", spec["paths"])
        self.assertNotIn("/api/v1/files/Add", spec["paths"])
        self.assertNotIn("/api/v1/files/GetAll", spec["paths"])
        self.assertEqual(self.client.get("/docs").status_code, 200)

    def test_health_route_reports_dependencies(self):
        mongo_client = SimpleNamespace(
            admin=SimpleNamespace(command=lambda command: {"ok": 1})
        )
        with (
            patch("src.routes.healthRoute.MongoDB.mongo_client", mongo_client),
            patch("src.routes.healthRoute.elasticsearch.elasticsearch_client",
                  SimpleNamespace(ping=lambda: True)),
            patch("src.routes.healthRoute.redis.redis_client",
                  SimpleNamespace(ping=lambda: True)),
        ):
            response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {
            "mongo": "healthy",
            "elasticsearch": "healthy",
            "redis": "healthy",
        })

    def test_health_route_reports_dependency_failure(self):
        with patch("src.routes.healthRoute.MongoDB.mongo_client", None):
            response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json()["status"], "unhealthy")

    def test_database_errors_return_json_server_errors_and_cleanup_upload(self):
        class BrokenDatabase:
            def __getitem__(self, name):
                raise RuntimeError("database unavailable")

        file_id = self.create_file()
        with patch.object(MongoDB, "db", BrokenDatabase()):
            with self.assertLogs("src.controllers.file_controller", level="ERROR") as logs:
                responses = [
                    self.upload(filename="another.txt", content=b"log"),
                    self.client.get("/api/v1/files/"),
                    self.client.get(f"/api/v1/files/{file_id}"),
                    self.client.get(f"/api/v1/files/{file_id}/preview"),
                    self.client.patch(
                        f"/api/v1/files/{file_id}",
                        json={"status": "failed"},
                    ),
                    self.client.delete(f"/api/v1/files/{file_id}"),
                ]
        self.assertEqual(len(logs.records), 6)
        self.assertEqual(len(os.listdir(self.upload_directory)), 1)
        for response in responses:
            with self.subTest(response=response.get_json()):
                self.assertEqual(response.status_code, 500)
                self.assertIn("error", response.get_json())


if __name__ == "__main__":
    unittest.main()
