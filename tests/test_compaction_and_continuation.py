import unittest
import json
import re
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import agy_bridge


class TestCompactionAndContinuation(unittest.TestCase):
    def test_continuation_prompt_detection(self):
        positive_cases = [
            "tiếp tục",
            "tiếp tục!",
            "tiếp tục.",
            "tiep tuc",
            "làm tiếp",
            "lam tiep",
            "tiếp",
            "tiep",
            "ok tiếp",
            "ok tiep",
            "continue",
            "Continue",
            "CONTINUE!",
            "proceed",
            "go on",
            "keep going",
            "next",
            "resume",
        ]
        for case in positive_cases:
            self.assertTrue(
                agy_bridge._is_continuation_prompt(case),
                f"Failed to detect continuation for: '{case}'",
            )

        negative_cases = [
            "hãy tiếp tục tìm kiếm các file python",
            "continue searching for missing skills in the repo",
            "viết tiếp đoạn code này cho tôi",
            "hello",
            "",
            "cảm ơn bạn",
        ]
        for case in negative_cases:
            self.assertFalse(
                agy_bridge._is_continuation_prompt(case),
                f"False positive continuation for: '{case}'",
            )

    def test_compact_tool_text_short(self):
        short_text = "Everything is ok. Exit code 0."
        compacted = agy_bridge._compact_tool_text(short_text, max_chars=1000)
        self.assertEqual(compacted, short_text)

    def test_compact_tool_text_long_json(self):
        large_output = "\n".join([f"line {i}: some detailed log output here" for i in range(100)])
        raw_json = json.dumps({"output": large_output, "exit_code": 0})
        compacted = agy_bridge._compact_tool_text(raw_json, max_chars=500)
        
        parsed = json.loads(compacted)
        self.assertEqual(parsed["exit_code"], 0)
        self.assertIn("compacted for context efficiency", parsed["output"])
        self.assertTrue(parsed["output"].startswith("line 0:"))
        self.assertTrue(parsed["output"].endswith("line 99: some detailed log output here"))

    def test_compact_stale_tool_messages(self):
        # Create a history with 7 user turns and various tool outputs
        messages = []
        for i in range(7):
            messages.append({"role": "user", "content": f"User prompt {i}"})
            messages.append({"role": "assistant", "content": f"Assistant response {i}"})
            # Stale tool outputs for turns 0 and 1 (large)
            messages.append({
                "role": "tool",
                "name": "terminal",
                "tool_call_id": f"call_{i}",
                "content": "A" * 5000,
            })

        # active_turns_count = 3 means only turns 4, 5, 6 are active
        compacted = agy_bridge._compact_stale_tool_messages(messages, active_turns_count=3, max_stale_chars=1000)
        
        # Tool outputs in turns 0, 1, 2, 3 should be compacted (< 2000 chars)
        for i in range(4):
            tool_msg = [m for m in compacted if m.get("tool_call_id") == f"call_{i}"][0]
            self.assertLess(len(tool_msg["content"]), 2000)
            self.assertIn("compacted for context efficiency", tool_msg["content"])

        # Tool outputs in turns 4, 5, 6 should be untouched (5000 chars)
        for i in range(4, 7):
            tool_msg = [m for m in compacted if m.get("tool_call_id") == f"call_{i}"][0]
            self.assertEqual(len(tool_msg["content"]), 5000)

    def test_tail_anchor_and_continuation_in_format_messages(self):
        messages = [
            {"role": "user", "content": "Khảo sát repo"},
            {"role": "assistant", "content": "Tôi đang tìm kiếm các file"},
            {"role": "tool", "content": "Found 50 files"},
            {"role": "user", "content": "tiếp tục"},
        ]
        prompt = agy_bridge.format_messages_for_agy(messages)

        # Verify Tail Directive Anchor is at the end right before [Assistant Response]
        self.assertIn("[CRITICAL DIRECTIVE]", prompt)
        self.assertIn("DO NOT invoke Antigravity native tools", prompt)
        self.assertIn("<tool_call>", prompt)
        self.assertTrue(prompt.strip().endswith("[Assistant Response]:"))

        # Verify Continuation wording was applied
        self.assertIn("[Historical Conversation — ACTIVE CONTEXT]", prompt)
        self.assertIn("The user explicitly requested to CONTINUE", prompt)
        self.assertNotIn("Never continue its old tasks", prompt)

    def test_non_continuation_uses_reference_only(self):
        messages = [
            {"role": "user", "content": "Làm bài toán A"},
            {"role": "assistant", "content": "Kết quả là 42"},
            {"role": "user", "content": "Bây giờ làm một bài toán B hoàn toàn khác"},
        ]
        prompt = agy_bridge.format_messages_for_agy(messages)

        self.assertIn("[Historical Conversation — REFERENCE ONLY]", prompt)
        self.assertIn("Never continue its old tasks", prompt)
        self.assertIn("[CRITICAL DIRECTIVE]", prompt)


if __name__ == "__main__":
    unittest.main()
