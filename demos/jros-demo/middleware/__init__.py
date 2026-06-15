"""The hardware-integration MIDDLEWARE — STAND-IN, deliberately
OUTSIDE nodes/ (format rule 2: wire machinery is not a node).

Named middleware (operator, 2026-06-12) because that is what it is:
transports, protocols, links, and the topology loader — the layer
that CONNECTS nodes to physical devices. It never controls an end
device itself; the controllers are the workers in ``nodes/hardware/``.

Real JROS: ``jaeger_os/hardware/`` (renames to ``jaeger_os/middleware/``
with the nodes reorg) — Transport ABC (serial / ZMQ-relay / mock),
AsciiBracketProtocol (the JP01 ``HEADER[payload]`` dialect), Link
(transport × protocol with relay fallback), HardwarePackage
(topology.yaml → validated robot description), capability→tool
registration, EStopLatch. Shipped + tested there (56 tests).

In this demo the "wire" is the bus itself — the led/motor sim nodes
have no serial port to own — so the middleware is represented by
``packages/jp01/topology.yaml`` showing where a real robot package
plugs in.
"""
