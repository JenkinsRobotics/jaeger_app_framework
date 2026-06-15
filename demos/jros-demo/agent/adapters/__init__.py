"""Model adapters — STAND-INS.

Real JROS: ``jaeger_os/agent/adapters/`` — anthropic.py, openai.py,
local_llama.py, mlx.py, hermes_xml.py, each translating the loop's
neutral message format to one provider's wire format and back, with
streaming, interrupts, and usage accounting.

In this demo the "model" is the rule table in agent/tools + the
persona reply in agent/prompts — zero adapters needed. The folder
exists to show WHERE they live: swap these stubs for the real ones
and the agent node's ``_respond`` becomes an adapter call.
"""

from typing import Any, Protocol


class ProviderAdapter(Protocol):
    """The shape every real adapter implements (abridged)."""

    def format_messages(self, messages: list[dict]) -> Any: ...
    def call(self, payload: Any) -> Any: ...
    def parse_response(self, raw: Any) -> dict: ...
