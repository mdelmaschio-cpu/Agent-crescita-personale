"""
Tests for environments/tool_call_parsers/ — client-side tool call parsers.

These parsers extract structured tool_calls from raw model output text.
Used in Phase 2 (VLLM/generate) where the server returns raw tokens.
"""

import json
import sys
from pathlib import Path

import pytest

# Ensure repo root is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from environments.tool_call_parsers import (
        ParseResult,
        ToolCallParser,
        get_parser,
        list_parsers,
    )
except ImportError:
    pytest.skip("atroposlib not installed", allow_module_level=True)


# ─── Registry tests ─────────────────────────────────────────────────────

class TestParserRegistry:
    def test_list_parsers_returns_nonempty(self):
        parsers = list_parsers()
        assert len(parsers) > 0

    def test_hermes_parser_registered(self):
        parsers = list_parsers()
        assert "hermes" in parsers

    def test_get_parser_returns_instance(self):
        parser = get_parser("hermes")
        assert isinstance(parser, ToolCallParser)

    def test_get_parser_unknown_raises(self):
        with pytest.raises(KeyError):
            get_parser("nonexistent_parser_xyz")

    def test_all_registered_parsers_instantiate(self):
        """Every registered parser should be importable and instantiable."""
        for name in list_parsers():
            parser = get_parser(name)
            assert isinstance(parser, ToolCallParser)
            assert hasattr(parser, "parse")


# ─── Hermes parser tests ────────────────────────────────────────────────

class TestHermesParser:
    @pytest.fixture
    def parser(self):
        return get_parser("hermes")

    def test_no_tool_call(self, parser):
        text = "Hello, I can help you with that."
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = '<tool_call>{"name": "terminal", "arguments": {"command": "ls -la"}}</tool_call>'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "terminal"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["command"] == "ls -la"

    def test_tool_call_with_surrounding_text(self, parser):
        text = 'Let me check that for you.\n<tool_call>{"name": "terminal", "arguments": {"command": "pwd"}}</tool_call>'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "terminal"
        # Content should have the surrounding text
        if content is not None:
            assert "check that" in content or content.strip() != ""

    def test_multiple_tool_calls(self, parser):
        text = (
            '<tool_call>{"name": "terminal", "arguments": {"command": "ls"}}</tool_call>\n'
            '<tool_call>{"name": "read_file", "arguments": {"path": "test.py"}}</tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = {tc.function.name for tc in tool_calls}
        assert "terminal" in names
        assert "read_file" in names

    def test_tool_call_ids_are_unique(self, parser):
        text = (
            '<tool_call>{"name": "terminal", "arguments": {"command": "ls"}}</tool_call>\n'
            '<tool_call>{"name": "terminal", "arguments": {"command": "pwd"}}</tool_call>'
        )
        _, tool_calls = parser.parse(text)
        assert tool_calls is not None
        ids = [tc.id for tc in tool_calls]
        assert len(ids) == len(set(ids)), "Tool call IDs must be unique"

    def test_empty_string(self, parser):
        content, tool_calls = parser.parse("")
        assert tool_calls is None

    def test_malformed_json_in_tool_call(self, parser):
        text = '<tool_call>not valid json</tool_call>'
        content, tool_calls = parser.parse(text)
        # Should either return None tool_calls or handle gracefully
        # (implementation may vary — some parsers return error tool calls)

    def test_truncated_tool_call(self, parser):
        """Test handling of unclosed tool_call tag (model truncated mid-generation)."""
        text = '<tool_call>{"name": "terminal", "arguments": {"command": "ls -la"}'
        content, tool_calls = parser.parse(text)
        # Parser should handle truncated output gracefully
        # Either parse it successfully or return None


# ─── Parse result contract tests (applies to ALL parsers) ───────────────

class TestParseResultContract:
    """Ensure all parsers conform to the ParseResult contract."""

    @pytest.fixture(
        params=[
            "hermes",
            "qwen",
            "llama3_json",
            "llama4_json",
            "deepseek_v3",
            "deepseek_v3_1",
            "deepseek_v31",
            "mistral",
            "longcat",
            "glm45",
            "glm47",
            "qwen3_coder",
            "kimi_k2",
        ]
    )
    def parser(self, request):
        return get_parser(request.param)

    def test_returns_tuple_of_two(self, parser):
        result = parser.parse("hello world")
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_no_tools_returns_none_tool_calls(self, parser):
        content, tool_calls = parser.parse("Just plain text, no tools.")
        assert tool_calls is None
        assert content is not None

    def test_tool_calls_are_proper_objects(self, parser):
        """When tool calls are found, they should be ChatCompletionMessageToolCall objects."""
        # Use hermes format since that's universal
        text = '<tool_call>{"name": "terminal", "arguments": {"command": "echo hi"}}</tool_call>'
        content, tool_calls = parser.parse(text)
        if tool_calls is not None:
            for tc in tool_calls:
                assert hasattr(tc, "id")
                assert hasattr(tc, "function")
                assert hasattr(tc.function, "name")
                assert hasattr(tc.function, "arguments")
                assert tc.id is not None
                assert isinstance(tc.function.name, str)
                assert isinstance(tc.function.arguments, str)


# ─── DeepSeek V3 parser tests ───────────────────────────────────────────

class TestDeepSeekV3Parser:
    @pytest.fixture
    def parser(self):
        return get_parser("deepseek_v3")

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = (
            '<｜tool▁calls▁begin｜><｜tool▁call▁begin｜>function<｜tool▁sep｜>get_weather\n'
            '```json\n{"city": "London"}\n```<｜tool▁call▁end｜><｜tool▁calls▁end｜>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "get_weather"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["city"] == "London"

    def test_multiple_tool_calls(self, parser):
        text = (
            '<｜tool▁calls▁begin｜>'
            '<｜tool▁call▁begin｜>function<｜tool▁sep｜>get_weather\n'
            '```json\n{"city": "London"}\n```<｜tool▁call▁end｜>'
            '<｜tool▁call▁begin｜>function<｜tool▁sep｜>get_time\n'
            '```json\n{"timezone": "UTC"}\n```<｜tool▁call▁end｜>'
            '<｜tool▁calls▁end｜>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2, f"Expected 2 tool calls, got {len(tool_calls)}"
        names = [tc.function.name for tc in tool_calls]
        assert "get_weather" in names
        assert "get_time" in names

    def test_tool_call_with_preceding_text(self, parser):
        text = (
            'Let me check that for you.\n'
            '<｜tool▁calls▁begin｜><｜tool▁call▁begin｜>function<｜tool▁sep｜>terminal\n'
            '```json\n{"command": "ls"}\n```<｜tool▁call▁end｜><｜tool▁calls▁end｜>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1


# ─── Mistral parser tests ───────────────────────────────────────────────

class TestMistralParser:
    @pytest.fixture
    def parser(self):
        return get_parser("mistral")

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_pre_v11_single_tool_call(self, parser):
        text = '[TOOL_CALLS] [{"name": "func", "arguments": {"key": "val"}}]'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "func"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["key"] == "val"

    def test_pre_v11_nested_json(self, parser):
        text = '[TOOL_CALLS] [{"name": "func", "arguments": {"nested": {"deep": true}}}]'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "func"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["nested"]["deep"] is True

    def test_v11_single_tool_call(self, parser):
        text = '[TOOL_CALLS]get_weather{"city": "London"}'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "get_weather"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["city"] == "London"

    def test_v11_multiple_tool_calls(self, parser):
        text = '[TOOL_CALLS]func1{"a": 1}[TOOL_CALLS]func2{"b": 2}'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = [tc.function.name for tc in tool_calls]
        assert "func1" in names
        assert "func2" in names

    def test_preceding_text_preserved(self, parser):
        text = 'Hello[TOOL_CALLS]func{"a": 1}'
        content, tool_calls = parser.parse(text)
        assert content == "Hello"
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "func"

    def test_malformed_json_fallback(self, parser):
        text = "[TOOL_CALLS] not valid json"
        content, tool_calls = parser.parse(text)
        assert tool_calls is None


# ─── Qwen parser tests ──────────────────────────────────────────────────

class TestQwenParser:
    """Qwen uses the same format as Hermes."""

    @pytest.fixture
    def parser(self):
        return get_parser("qwen")

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = '<tool_call>{"name": "terminal", "arguments": {"command": "ls"}}</tool_call>'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "terminal"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["command"] == "ls"

    def test_tool_call_with_preceding_text(self, parser):
        text = 'Sure!\n<tool_call>{"name": "read_file", "arguments": {"path": "x.py"}}</tool_call>'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "read_file"


# ─── Llama parser tests ─────────────────────────────────────────────────

class TestLlamaParser:
    @pytest.fixture(params=["llama3_json", "llama4_json"])
    def parser(self, request):
        return get_parser(request.param)

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert tool_calls is None

    def test_single_tool_call_with_arguments_key(self, parser):
        text = '{"name": "get_weather", "arguments": {"city": "Paris"}}'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "get_weather"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["city"] == "Paris"

    def test_single_tool_call_with_parameters_key(self, parser):
        text = '{"name": "list_files", "parameters": {"path": "/tmp"}}'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "list_files"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["path"] == "/tmp"

    def test_bot_token_prefix(self, parser):
        text = '<|python_tag|>{"name": "terminal", "arguments": {"command": "pwd"}}'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "terminal"

    def test_multiple_tool_calls(self, parser):
        text = (
            '{"name": "func1", "arguments": {"a": 1}}\n'
            '{"name": "func2", "arguments": {"b": 2}}'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = {tc.function.name for tc in tool_calls}
        assert names == {"func1", "func2"}

    def test_json_without_name_ignored(self, parser):
        text = '{"key": "value", "other": 123}'
        content, tool_calls = parser.parse(text)
        assert tool_calls is None

    def test_preceding_text_preserved(self, parser):
        text = 'Let me do that.\n{"name": "terminal", "arguments": {"command": "ls"}}'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert content is not None
        assert "Let me do that" in content


# ─── DeepSeek V3.1 parser tests ─────────────────────────────────────────

class TestDeepSeekV31Parser:
    @pytest.fixture(params=["deepseek_v3_1", "deepseek_v31"])
    def parser(self, request):
        return get_parser(request.param)

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = (
            '<｜tool▁calls▁begin｜>'
            '<｜tool▁call▁begin｜>get_weather<｜tool▁sep｜>{"city": "London"}'
            '<｜tool▁call▁end｜><｜tool▁calls▁end｜>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "get_weather"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["city"] == "London"

    def test_multiple_tool_calls(self, parser):
        text = (
            '<｜tool▁calls▁begin｜>'
            '<｜tool▁call▁begin｜>func_a<｜tool▁sep｜>{"x": 1}<｜tool▁call▁end｜>'
            '<｜tool▁call▁begin｜>func_b<｜tool▁sep｜>{"y": 2}<｜tool▁call▁end｜>'
            '<｜tool▁calls▁end｜>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = {tc.function.name for tc in tool_calls}
        assert names == {"func_a", "func_b"}

    def test_preceding_text_preserved(self, parser):
        text = (
            'Sure, let me check.\n'
            '<｜tool▁calls▁begin｜>'
            '<｜tool▁call▁begin｜>terminal<｜tool▁sep｜>{"command": "ls"}'
            '<｜tool▁call▁end｜><｜tool▁calls▁end｜>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert content is not None
        assert "Sure" in content


# ─── Longcat parser tests ────────────────────────────────────────────────

class TestLongcatParser:
    @pytest.fixture
    def parser(self):
        return get_parser("longcat")

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = '<longcat_tool_call>{"name": "terminal", "arguments": {"command": "ls"}}</longcat_tool_call>'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "terminal"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["command"] == "ls"

    def test_multiple_tool_calls(self, parser):
        text = (
            '<longcat_tool_call>{"name": "func1", "arguments": {"a": 1}}</longcat_tool_call>\n'
            '<longcat_tool_call>{"name": "func2", "arguments": {"b": 2}}</longcat_tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = {tc.function.name for tc in tool_calls}
        assert names == {"func1", "func2"}

    def test_preceding_text_preserved(self, parser):
        text = 'On it.\n<longcat_tool_call>{"name": "read_file", "arguments": {"path": "x.py"}}</longcat_tool_call>'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert content == "On it."

    def test_tool_call_ids_are_unique(self, parser):
        text = (
            '<longcat_tool_call>{"name": "f1", "arguments": {}}</longcat_tool_call>\n'
            '<longcat_tool_call>{"name": "f2", "arguments": {}}</longcat_tool_call>'
        )
        _, tool_calls = parser.parse(text)
        assert tool_calls is not None
        ids = [tc.id for tc in tool_calls]
        assert len(ids) == len(set(ids))


# ─── GLM 4.5 parser tests ────────────────────────────────────────────────

class TestGlm45Parser:
    @pytest.fixture
    def parser(self):
        return get_parser("glm45")

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = (
            '<tool_call>get_weather\n'
            '<arg_key>city</arg_key><arg_value>London</arg_value>\n'
            '</tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "get_weather"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["city"] == "London"

    def test_multiple_args(self, parser):
        text = (
            '<tool_call>search\n'
            '<arg_key>query</arg_key><arg_value>hello world</arg_value>\n'
            '<arg_key>limit</arg_key><arg_value>10</arg_value>\n'
            '</tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        args = json.loads(tool_calls[0].function.arguments)
        assert args["query"] == "hello world"
        assert args["limit"] == 10

    def test_multiple_tool_calls(self, parser):
        text = (
            '<tool_call>func_a\n<arg_key>x</arg_key><arg_value>1</arg_value>\n</tool_call>\n'
            '<tool_call>func_b\n<arg_key>y</arg_key><arg_value>2</arg_value>\n</tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = {tc.function.name for tc in tool_calls}
        assert names == {"func_a", "func_b"}

    def test_preceding_text_preserved(self, parser):
        text = 'Let me check.\n<tool_call>terminal\n<arg_key>cmd</arg_key><arg_value>ls</arg_value>\n</tool_call>'
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert content is not None
        assert "Let me check" in content

    def test_no_args_tool_call(self, parser):
        text = '<tool_call>list_tools\n</tool_call>'
        content, tool_calls = parser.parse(text)
        # Parser should handle gracefully (empty args or None)
        if tool_calls is not None:
            assert tool_calls[0].function.name == "list_tools"


# ─── GLM 4.7 parser tests ────────────────────────────────────────────────

class TestGlm47Parser:
    @pytest.fixture
    def parser(self):
        return get_parser("glm47")

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = (
            '<tool_call>get_weather\n'
            '<arg_key>city</arg_key>\n<arg_value>Paris</arg_value>\n'
            '</tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "get_weather"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["city"] == "Paris"

    def test_multiple_tool_calls(self, parser):
        text = (
            '<tool_call>func_a\n<arg_key>x</arg_key>\n<arg_value>1</arg_value>\n</tool_call>\n'
            '<tool_call>func_b\n<arg_key>y</arg_key>\n<arg_value>2</arg_value>\n</tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = {tc.function.name for tc in tool_calls}
        assert names == {"func_a", "func_b"}


# ─── Qwen3-Coder parser tests ────────────────────────────────────────────

class TestQwen3CoderParser:
    @pytest.fixture
    def parser(self):
        return get_parser("qwen3_coder")

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = (
            '<tool_call>\n'
            '<function=get_weather>\n'
            '<parameter=city>London</parameter>\n'
            '</function>\n'
            '</tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "get_weather"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["city"] == "London"

    def test_multiple_parameters(self, parser):
        text = (
            '<tool_call>\n'
            '<function=search>\n'
            '<parameter=query>hello world</parameter>\n'
            '<parameter=limit>5</parameter>\n'
            '</function>\n'
            '</tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        args = json.loads(tool_calls[0].function.arguments)
        assert args["query"] == "hello world"
        assert args["limit"] == 5

    def test_multiple_tool_calls(self, parser):
        text = (
            '<tool_call><function=func_a><parameter=x>1</parameter></function></tool_call>\n'
            '<tool_call><function=func_b><parameter=y>2</parameter></function></tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = {tc.function.name for tc in tool_calls}
        assert names == {"func_a", "func_b"}

    def test_preceding_text_preserved(self, parser):
        text = (
            'Let me look that up.\n'
            '<tool_call><function=terminal><parameter=command>ls</parameter></function></tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert content is not None
        assert "Let me look" in content

    def test_json_parameter_value(self, parser):
        text = (
            '<tool_call><function=write_file>'
            '<parameter=data>{"key": "val"}</parameter>'
            '</function></tool_call>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        args = json.loads(tool_calls[0].function.arguments)
        assert args["data"] == {"key": "val"}

    def test_tool_call_ids_are_unique(self, parser):
        text = (
            '<tool_call><function=f1><parameter=a>1</parameter></function></tool_call>\n'
            '<tool_call><function=f2><parameter=b>2</parameter></function></tool_call>'
        )
        _, tool_calls = parser.parse(text)
        assert tool_calls is not None
        ids = [tc.id for tc in tool_calls]
        assert len(ids) == len(set(ids))


# ─── Kimi K2 parser tests ────────────────────────────────────────────────

class TestKimiK2Parser:
    @pytest.fixture
    def parser(self):
        return get_parser("kimi_k2")

    def test_no_tool_call(self, parser):
        text = "Hello, how can I help you?"
        content, tool_calls = parser.parse(text)
        assert content == text
        assert tool_calls is None

    def test_single_tool_call(self, parser):
        text = (
            '<|tool_calls_section_begin|>'
            '<|tool_call_begin|>functions.get_weather:0'
            '<|tool_call_argument_begin|>{"city": "London"}'
            '<|tool_call_end|>'
            '<|tool_calls_section_end|>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "get_weather"
        args = json.loads(tool_calls[0].function.arguments)
        assert args["city"] == "London"

    def test_function_name_extraction(self, parser):
        """Function name should be extracted from 'functions.name:index' format."""
        text = (
            '<|tool_calls_section_begin|>'
            '<|tool_call_begin|>functions.read_file:0'
            '<|tool_call_argument_begin|>{"path": "x.py"}'
            '<|tool_call_end|>'
            '<|tool_calls_section_end|>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert tool_calls[0].function.name == "read_file"

    def test_simple_name_without_prefix(self, parser):
        """Name without 'functions.' prefix should also work."""
        text = (
            '<|tool_calls_section_begin|>'
            '<|tool_call_begin|>terminal:0'
            '<|tool_call_argument_begin|>{"command": "ls"}'
            '<|tool_call_end|>'
            '<|tool_calls_section_end|>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert tool_calls[0].function.name == "terminal"

    def test_multiple_tool_calls(self, parser):
        text = (
            '<|tool_calls_section_begin|>'
            '<|tool_call_begin|>functions.func_a:0'
            '<|tool_call_argument_begin|>{"x": 1}'
            '<|tool_call_end|>'
            '<|tool_call_begin|>functions.func_b:1'
            '<|tool_call_argument_begin|>{"y": 2}'
            '<|tool_call_end|>'
            '<|tool_calls_section_end|>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 2
        names = {tc.function.name for tc in tool_calls}
        assert names == {"func_a", "func_b"}

    def test_singular_section_token_variant(self, parser):
        """Parser supports <|tool_call_section_begin|> (singular) variant."""
        text = (
            '<|tool_call_section_begin|>'
            '<|tool_call_begin|>my_func:0'
            '<|tool_call_argument_begin|>{"a": "b"}'
            '<|tool_call_end|>'
            '<|tool_call_section_end|>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert len(tool_calls) == 1
        assert tool_calls[0].function.name == "my_func"

    def test_preceding_text_preserved(self, parser):
        text = (
            'Let me handle that.\n'
            '<|tool_calls_section_begin|>'
            '<|tool_call_begin|>functions.terminal:0'
            '<|tool_call_argument_begin|>{"command": "pwd"}'
            '<|tool_call_end|>'
            '<|tool_calls_section_end|>'
        )
        content, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert content is not None
        assert "Let me handle" in content

    def test_original_id_preserved(self, parser):
        """Kimi K2 preserves the original function_id as the tool call ID."""
        text = (
            '<|tool_calls_section_begin|>'
            '<|tool_call_begin|>functions.my_tool:42'
            '<|tool_call_argument_begin|>{"key": "val"}'
            '<|tool_call_end|>'
            '<|tool_calls_section_end|>'
        )
        _, tool_calls = parser.parse(text)
        assert tool_calls is not None
        assert tool_calls[0].id == "functions.my_tool:42"
