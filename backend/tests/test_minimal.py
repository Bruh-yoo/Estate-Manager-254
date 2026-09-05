import pytest
from httpx import AsyncClient
from datetime import datetime, timezone

@pytest.mark.asyncio
async def test_create_incident_minimal(client: AsyncClient, test_token: str):
    headers = {"Authorization": f"Bearer {test_token}"}
    data = {
        "incident_type": "theft",
        "severity": "medium",
        "location": "Main Gate",
        "description": "Test",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "witness_count": 0,
        "evidence_count": 0,
    }
    response = await client.post("/api/v1/security/incidents", json=data, headers=headers)
    if response.status_code != 200:
        print(f"\nERROR {response.status_code}: {response.text}\n")
    assert response.status_code == 200
