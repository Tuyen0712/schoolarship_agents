import os
import unittest
from unittest.mock import patch

import httpx
from openai import APIConnectionError, APITimeoutError, InternalServerError

from scholarship_extractor.llm import describe_api_error


class ApiErrorReportingTests(unittest.TestCase):
    def error(self, body, request_id="request-123"):
        response = httpx.Response(500, request=httpx.Request("POST", "https://example.test/chat/completions"), headers={"x-request-id": request_id})
        return InternalServerError("Server failed", response=response, body=body)

    def test_google_error_details_and_request_id_visible(self):
        error = self.error({"error": {"code": 500, "status": "INTERNAL", "message": "An internal error has occurred."}})
        text = describe_api_error(error, provider="gemini", model="gemini-3.5-flash-lite")
        self.assertIn("HTTP 500", text)
        self.assertIn("status=INTERNAL", text)
        self.assertIn("An internal error has occurred.", text)
        self.assertIn("request_id=request-123", text)

    def test_credentials_are_redacted_from_server_messages(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-secret-value"}):
            error = self.error({"message": "key test-secret-value other explicit-secret Authorization Bearer hidden-token https://example.test/?key=query-secret"})
            text = describe_api_error(error, provider="gemini", model="model", api_key="explicit-secret")
        for secret in ("test-secret-value", "explicit-secret", "hidden-token", "query-secret"):
            self.assertNotIn(secret, text)
        self.assertIn("[REDACTED]", text)

    def test_error_body_is_not_dumped(self):
        error = self.error({"message": "Server error", "request_body": "PRIVATE_DOCUMENT", "headers": {"Authorization": "PRIVATE_KEY"}})
        text = describe_api_error(error, provider="gemini", model="model")
        self.assertNotIn("PRIVATE_DOCUMENT", text)
        self.assertNotIn("PRIVATE_KEY", text)

    def test_non_json_server_error_has_http_status(self):
        text = describe_api_error(self.error("<html>upstream error</html>"), provider="gemini", model="model")
        self.assertIn("HTTP 500", text)
        self.assertNotIn("<html>", text)

    def test_timeout_and_connection_errors_have_different_hints(self):
        request = httpx.Request("POST", "https://example.test")
        timeout = describe_api_error(APITimeoutError(request=request), provider="gemini", model="model")
        connection = describe_api_error(APIConnectionError(request=request), provider="gemini", model="model")
        self.assertIn("timed out", timeout)
        self.assertIn("Could not connect", connection)


if __name__ == "__main__":
    unittest.main()
