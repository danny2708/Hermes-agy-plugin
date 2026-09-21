import unittest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agy_bridge import map_native_agy_tool_to_client, build_agy_command


class TestNativeToolInterception(unittest.TestCase):
    def setUp(self):
        self.client_tools = [
            {
                "type": "function",
                "function": {
                    "name": "terminal",
                    "description": "Run shell command",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "command": {"type": "string"}
                        },
                        "required": ["command"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "file_read",
                    "description": "Read file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string"}
                        },
                        "required": ["path"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "file_write",
                    "description": "Write file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string"},
                            "content": {"type": "string"}
                        },
                        "required": ["path", "content"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "Search web",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string"}
                        }
                    }
                }
            }
        ]

    def test_run_command_mapped_to_terminal(self):
        res = map_native_agy_tool_to_client(
            "run_command",
            {"CommandLine": "echo hello"},
            self.client_tools
        )
        self.assertIsNotNone(res)
        name, args = res
        self.assertEqual(name, "terminal")
        self.assertEqual(args, {"command": "echo hello"})

    def test_read_file_mapped_to_file_read(self):
        res = map_native_agy_tool_to_client(
            "read_file",
            {"AbsolutePath": "C:/temp/test.txt"},
            self.client_tools
        )
        self.assertIsNotNone(res)
        name, args = res
        self.assertEqual(name, "file_read")
        self.assertEqual(args, {"path": "C:/temp/test.txt"})

    def test_view_file_mapped_to_file_read(self):
        res = map_native_agy_tool_to_client(
            "view_file",
            {"AbsolutePath": "C:/temp/test.txt"},
            self.client_tools
        )
        self.assertIsNotNone(res)
        name, args = res
        self.assertEqual(name, "file_read")
        self.assertEqual(args, {"path": "C:/temp/test.txt"})

    def test_write_to_file_mapped_to_file_write(self):
        res = map_native_agy_tool_to_client(
            "write_to_file",
            {"TargetFile": "C:/temp/out.txt", "CodeContent": "content123"},
            self.client_tools
        )
        self.assertIsNotNone(res)
        name, args = res
        self.assertEqual(name, "file_write")
        self.assertEqual(args, {"path": "C:/temp/out.txt", "content": "content123"})

    def test_web_search_mapping(self):
        res = map_native_agy_tool_to_client(
            "search_web",
            {"query": "antigravity bridge"},
            self.client_tools
        )
        self.assertIsNotNone(res)
        name, args = res
        self.assertEqual(name, "web_search")
        self.assertEqual(args, {"query": "antigravity bridge"})

    def test_empty_tools_returns_none(self):
        res = map_native_agy_tool_to_client(
            "run_command",
            {"CommandLine": "echo hello"},
            []
        )
        self.assertIsNone(res)

    def test_build_agy_command_includes_dangerously_skip_permissions(self):
        cmd = build_agy_command("gemini-3.8-flash-high")
        self.assertIn("--dangerously-skip-permissions", cmd)
        self.assertIn("--sandbox", cmd)
        self.assertIn("--input-format", cmd)
        self.assertIn("stream-json", cmd)


if __name__ == "__main__":
    unittest.main()
