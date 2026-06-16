"""Mochi's agent side.

Mochi uses the JROS agent shape as a baseline: a tier-1 loop owns
chat/persona/tool flow and publishes typed emotion intents. Model-specific
code belongs in adapters, not in the node wrapper or GUI.
"""
