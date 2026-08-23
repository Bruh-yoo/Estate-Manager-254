import asyncio
import sys
import os

# Add current dir to sys.path
sys.path.append(os.getcwd())

from httpx import AsyncClient, ASGITransport
from app.main import app
from datetime import datetime, timezone

async def test():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        data = {
            "incident_type": "suspicious",
            "severity": "medium",
            "location": "Main Gate",
            "description": "Unknown person loitering",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "witness_count": 0,
            "evidence_count": 0,
        }
        # Intentionally missing Auth to see if it's 401 or 422
        response = await client.post("/api/v1/security/incidents", json=data)
        print(f"Status: {response.status_code}")
        try:
            print(f"Body: {response.json()}")
        except:
            print(f"Body: {response.text}")

if __name__ == "__main__":
    os.environ["PYTEST_ALLOW_SQLITE"] = "1"
    asyncio.run(test())
