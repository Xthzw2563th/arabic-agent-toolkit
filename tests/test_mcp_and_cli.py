import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

from arabic_agent_toolkit.cli import main as cli_main
from arabic_agent_toolkit.mcp_server import handle_message, serve


def rpc(method, params=None, message_id=1):
    message = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if message_id is not None:
        message["id"] = message_id
    return message


class McpTests(unittest.TestCase):
    def test_initialize(self):
        response = handle_message(
            rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}})
        )
        self.assertEqual(response["id"], 1)
        self.assertEqual(response["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual(
            response["result"]["serverInfo"]["name"], "arabic-agent-toolkit"
        )
        self.assertIn("tools", response["result"]["capabilities"])

    def test_initialized_notification_gets_no_response(self):
        self.assertIsNone(
            handle_message(rpc("notifications/initialized", message_id=None))
        )

    def test_ping(self):
        self.assertEqual(handle_message(rpc("ping"))["result"], {})

    def test_tools_list(self):
        tools = handle_message(rpc("tools/list"))["result"]["tools"]
        names = {tool["name"] for tool in tools}
        self.assertEqual(
            names,
            {
                "normalize_arabic",
                "convert_digits",
                "number_to_words",
                "slugify_arabic",
                "detect_direction",
                "text_stats",
                "gregorian_to_hijri",
                "hijri_to_gregorian",
            },
        )
        for tool in tools:
            self.assertIn("inputSchema", tool)
            self.assertEqual(tool["inputSchema"]["type"], "object")

    def test_tools_call_text_result(self):
        response = handle_message(
            rpc(
                "tools/call",
                {"name": "normalize_arabic", "arguments": {"text": "السَّلَامُ"}},
            )
        )
        result = response["result"]
        self.assertFalse(result["isError"])
        self.assertEqual(result["content"][0]["text"], "السلام")

    def test_tools_call_json_result(self):
        response = handle_message(
            rpc(
                "tools/call",
                {"name": "gregorian_to_hijri", "arguments": {"date": "2023-07-19"}},
            )
        )
        payload = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual(payload["hijri"], "1445-01-01")
        self.assertIn("tabular", payload["calendar"])

    def test_tools_call_tool_error_is_reported(self):
        response = handle_message(
            rpc("tools/call", {"name": "number_to_words", "arguments": {"number": 10**10}})
        )
        self.assertTrue(response["result"]["isError"])

    def test_unknown_tool_and_method(self):
        response = handle_message(
            rpc("tools/call", {"name": "nope", "arguments": {}})
        )
        self.assertEqual(response["error"]["code"], -32602)
        response = handle_message(rpc("no/such/method"))
        self.assertEqual(response["error"]["code"], -32601)

    def test_stdio_round_trip(self):
        lines = [
            json.dumps(rpc("initialize", {"protocolVersion": "2024-11-05"})),
            json.dumps(rpc("notifications/initialized", message_id=None)),
            json.dumps(rpc("ping", message_id=2)),
            "this is not json",
            json.dumps(
                rpc(
                    "tools/call",
                    {"name": "number_to_words", "arguments": {"number": 42}},
                    message_id=3,
                )
            ),
        ]
        stdout = io.StringIO()
        exit_code = serve(stdin=io.StringIO("\n".join(lines) + "\n"), stdout=stdout)
        self.assertEqual(exit_code, 0)
        responses = [json.loads(line) for line in stdout.getvalue().splitlines()]
        # Notification is skipped; parse error is answered with id null.
        self.assertEqual([r["id"] for r in responses], [1, 2, None, 3])
        self.assertEqual(responses[2]["error"]["code"], -32700)
        self.assertEqual(
            responses[3]["result"]["content"][0]["text"], "اثنان وأربعون"
        )


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli_main(argv)
        return code, stdout.getvalue().strip(), stderr.getvalue().strip()

    def test_normalize(self):
        code, out, _ = self.run_cli(["normalize", "السَّلَامُ عَلَيْكُم"])
        self.assertEqual((code, out), (0, "السلام عليكم"))

    def test_digits_number_slug(self):
        self.assertEqual(self.run_cli(["digits", "2026"])[1], "٢٠٢٦")
        self.assertEqual(
            self.run_cli(["digits", "٢٠٢٦", "--to", "western"])[1], "2026"
        )
        self.assertEqual(self.run_cli(["number", "2026"])[1], "ألفان وستة وعشرون")
        self.assertEqual(self.run_cli(["slug", "ذكاء اصطناعي"])[1], "dhka-astnaay")

    def test_direction_and_stats_json(self):
        code, out, _ = self.run_cli(["direction", "مرحبا", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["direction"], "rtl")
        code, out, _ = self.run_cli(["stats", "مرحبا بالعالم", "--json"])
        self.assertEqual(json.loads(out)["words"], 2)

    def test_hijri_both_ways(self):
        code, out, _ = self.run_cli(["hijri", "2023-07-19", "--to", "hijri"])
        self.assertEqual(code, 0)
        self.assertIn("1445-01-01", out)
        self.assertIn("tabular", out)
        code, out, _ = self.run_cli(["hijri", "1445-01-01", "--to", "gregorian"])
        self.assertIn("2023-07-19", out)

    def test_invalid_number_returns_error_code(self):
        code, _, err = self.run_cli(["number", "1000000000"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_module_entry_point_help(self):
        completed = subprocess.run(
            [sys.executable, "-m", "arabic_agent_toolkit", "--help"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertIn("normalize", completed.stdout)
        self.assertIn("mcp", completed.stdout)


if __name__ == "__main__":
    unittest.main()
