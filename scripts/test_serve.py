"""Offline checks for the local OpenRouter proxy validation."""
import unittest
from unittest.mock import patch

import serve


class ProxyValidationTests(unittest.TestCase):
    def test_loopback(self):
        for value in ("localhost", "localhost:4173", "127.0.0.1:4173", "[::1]:4173", "::1"):
            self.assertTrue(serve.is_loopback(value))
        for value in ("example.org", "192.168.1.2:4173", "10.0.0.1", ""):
            self.assertFalse(serve.is_loopback(value))

    def test_payload_validation(self):
        messages, model, tokens, temperature = serve.validate_payload({
            "messages": [{"role": "user", "content": "test"}],
            "model": "openrouter/auto",
            "max_tokens": 99999,
            "temperature": 2
        })
        self.assertEqual(messages, [{"role": "user", "content": "test"}])
        self.assertEqual(model, "openrouter/auto")
        self.assertEqual(tokens, 4000)
        self.assertEqual(temperature, 1.0)
        for bad in (
            {},
            {"messages": []},
            {"messages": [{"role": "tool", "content": "x"}]},
            {"messages": [{"role": "user", "content": ""}]},
            {"messages": [{"role": "user", "content": "x"}], "model": "bad model"},
        ):
            with self.assertRaises(ValueError):
                serve.validate_payload(bad)

    def test_missing_key_is_reported(self):
        with patch.object(serve, "openrouter_key", return_value=""):
            with self.assertRaises(RuntimeError):
                serve.call_openrouter([{"role": "user", "content": "x"}], "openrouter/auto", 64, 0.2)


if __name__ == "__main__":
    unittest.main()
