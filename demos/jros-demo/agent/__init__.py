"""The agentic agent — Tier 1, the identity.

Real JROS: ``jaeger_os/agent/`` (loop/, adapters/, dialects/, tools/,
prompts/, schemas/, skill_registry/, personas/, background/). This
demo keeps the same internal layout with stand-ins, so you can see
WHERE everything lives in the format:

    agent/loop/       the agent loop — runs as a tier-1 NODE
                      (restart=never: identity is not respawnable)
    agent/adapters/   model adapters (anthropic/openai/mlx/llama.cpp)
    agent/tools/      the tool registry — tools act by PUBLISHING on
                      the bus; nodes do the work (real JROS pattern)
    agent/prompts/    prompt/persona assembly
    agent/personas/   the persona bundle (Lilith)

The demo agent is rule-based (no LLM) but the pipeline is the real
one: input → loop → tool dispatch → bus → node → sim hardware →
telemetry back. Swap agent/adapters stubs for real model calls and
this becomes JROS.
"""
