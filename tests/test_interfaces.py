import asyncio

from fastapi.testclient import TestClient

from maintainiq import api, mcp


def test_api(monkeypatch, agent):
    monkeypatch.setattr(api, "service", lambda: agent)
    with TestClient(api.app) as c:
        assert c.get("/").status_code == 200
        assert c.get("/health").json()["status"] == "ready"
        assert len(c.get("/api/assets").json()) == 6
        assert c.get("/api/assets/B-07").json()["model"] == "G0919"
        records = c.get("/api/assets/B-07/history?code=-&limit=1").json()
        assert records[0]["id"] == "WO-0498" and "notes" not in records[0]
        assert c.get("/api/assets/B-07/history?code=invalid").status_code == 422
        for body in [
            {"question": "  "},
            {"question": "a" * 601},
            {"question": "test", "asset_id": "' OR 1=1"},
        ]:
            assert c.post("/api/ask", json=body).status_code == 422
        reply = c.post(
            "/api/ask", json={"question": "weak suction again", "asset_id": "D-12"}
        ).json()
        assert reply["safety"] and reply["history"]
        trace = "/api/traces/" + reply["id"]
        assert c.post(trace + "/feedback", json={"vote": -1}).is_success
        assert c.get(trace).json()["vote"] == -1
        assert c.get("/api/report").json()["negative_rate"] == 1
        assert c.post(trace + "/feedback", json={"vote": 1}).is_success
        assert c.get("/api/report").json()["negative_rate"] == 0
        assert c.get("/api/orders/WO-0500").json()["asset"] == "D-12"
        assert c.get("/manuals/bad.pdf").status_code == 404
        assert c.get("/api/search?q=nothing&model=bad").status_code == 422


def test_mcp(monkeypatch, agent):
    monkeypatch.setattr(mcp, "service", lambda: agent)

    async def check():
        tools = {tool.name: tool for tool in await mcp.server.list_tools()}
        assert set(tools) == {"get_asset", "get_work_order_history", "search_manuals", "ask"}
        assert tools["ask"].inputSchema["required"] == ["question"]
        for name, params, expected in [
            ("ask", {"question": "D-12 weak suction again"}, "WO-0500"),
            ("search_manuals", {"question": "suction", "model": "G1029Z2"}, "Blocked duct"),
            ("get_asset", {"asset_id": "B-07"}, "G0919"),
            ("get_work_order_history", {"asset_id": "B-07", "code": "-"}, "WO-0498"),
        ]:
            data = await mcp.server.call_tool(name, params)
            assert expected in str(data) and "bypass" not in str(data)

    asyncio.run(check())
