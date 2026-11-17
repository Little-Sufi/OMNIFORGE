"""
Unit tests for the Dedicated Research Agent, code snippet extraction,
and inter-agent swarm collaboration.
"""

import pytest
from omniforge_engine.browser import (
    BrowserService,
    ResearchQuery,
)
from omniforge_engine.swarm import SwarmMessageBus

DOCS_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>FastAPI WebSockets Architecture Guide</title>
</head>
<body>
    <h1>Real-time Communication with WebSockets</h1>
    <p>WebSockets allow bidirectional full-duplex communication channels over a single TCP connection.</p>
    <h2>Implementation Guide</h2>
    <p>To establish a WebSocket endpoint in modern frameworks, use the native async WebSocket route.</p>
    <pre><code class="language-python">
from fastapi import FastAPI, WebSocket

app = FastAPI()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(f"Message received: {data}")
    </code></pre>
</body>
</html>
"""


@pytest.mark.asyncio
async def test_research_agent_execution_and_extraction():
    service = BrowserService()
    try:
        await service.initialize()
        data_url = "data:text/html;charset=utf-8," + DOCS_HTML.replace("\n", "").replace("#", "%23")

        query = ResearchQuery(
            topic="FastAPI WebSockets",
            query="how to implement real-time websockets",
            target_domains=[data_url],
            max_pages=1,
            extract_code_snippets=True,
        )

        report = await service.research(query)
        assert report.topic == "FastAPI WebSockets"
        assert len(report.sources) == 1
        assert any("Real-time Communication" in h for h in report.sources[0].headings)
        assert len(report.code_examples) >= 1
        assert "websocket.accept()" in report.code_examples[0]["code"]
        assert len(report.key_takeaways) >= 2
        assert "FastAPI WebSockets" in report.summary

        # Test inter-agent collaboration with SwarmMessageBus
        bus = SwarmMessageBus()
        bus.register_agent("backend-agent-1")
        research_req = {
            "sender_id": "backend-agent-1",
            "sender_role": "backend-agent-1",
            "topic": "FastAPI WebSockets",
            "query": "how to implement real-time websockets",
            "target_domains": [data_url],
        }

        collab_report = await service.handle_agent_research_request(research_req, message_bus=bus)
        assert collab_report.topic == "FastAPI WebSockets"

        # Check messages delivered on the bus
        inbox = bus.get_inbox("backend-agent-1")
        assert len(inbox) == 1
        assert inbox[0].sender_agent_id == "agent-research-engineer"
        assert inbox[0].payload["report_id"] == collab_report.report_id

    finally:
        await service.shutdown()
