"""Regression checks for AI review-only behavior and private image routing."""

import sys
import subprocess
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_local_vision as benchmark


def _stub_process_run(args, **_kwargs):
    return subprocess.CompletedProcess(args, 0, stdout="", stderr="")


# The engine's inventory helper runs the DigiAgent CLI at import time. Stub it
# so this regression test never contacts the classroom network or CLI.
with patch.object(subprocess, "run", _stub_process_run):
    import synapse_sentinel_engine as engine


class _SinkHandler(BaseHTTPRequestHandler):
    received_posts = 0

    def do_POST(self):
        type(self).received_posts += 1
        self.send_response(204)
        self.end_headers()

    def log_message(self, _format, *_args):
        pass


class _RedirectHandler(BaseHTTPRequestHandler):
    sink_url = ""

    def do_POST(self):
        self.send_response(307)
        self.send_header("Location", type(self).sink_url)
        self.end_headers()

    def log_message(self, _format, *_args):
        pass


class AISafetyTests(unittest.TestCase):
    def test_ai_candidates_never_qualify_for_auto_freeze(self):
        config = {"auto_freeze": True}
        for metrics in (
            {"ai_candidate": True, "ai_api_misuse": True},
            {"ai_candidate": True, "ai_model": "siglip-base-patch16-224-int8"},
        ):
            with self.subTest(metrics=metrics):
                self.assertFalse(engine.is_auto_freeze_allowed(config, metrics))
        self.assertTrue(engine.is_auto_freeze_allowed(config, {}))
        self.assertFalse(engine.is_auto_freeze_allowed({"auto_freeze": False}, {}))

    def test_private_image_post_is_not_forwarded_on_307_redirect(self):
        _SinkHandler.received_posts = 0
        sink = ThreadingHTTPServer(("127.0.0.1", 0), _SinkHandler)
        _RedirectHandler.sink_url = f"http://127.0.0.1:{sink.server_port}/collect"
        redirector = ThreadingHTTPServer(("127.0.0.1", 0), _RedirectHandler)
        sink_thread = threading.Thread(target=sink.serve_forever, daemon=True)
        redirect_thread = threading.Thread(target=redirector.serve_forever, daemon=True)
        sink_thread.start()
        redirect_thread.start()
        try:
            request = urllib.request.Request(
                f"http://127.0.0.1:{redirector.server_port}/chat/completions",
                data=b"synthetic-test-frame-only",
                headers={"Content-Type": "application/octet-stream"},
                method="POST",
            )
            for handler in (engine.NoRedirectHandler, benchmark.NoRedirectHandler):
                opener = urllib.request.build_opener(handler)
                with self.assertRaises(urllib.error.HTTPError) as raised:
                    opener.open(request, timeout=2)
                self.assertEqual(raised.exception.code, 307)
            self.assertEqual(_SinkHandler.received_posts, 0)
        finally:
            redirector.shutdown()
            sink.shutdown()
            redirector.server_close()
            sink.server_close()
            redirect_thread.join(timeout=2)
            sink_thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
