from datetime import datetime, timezone
import json
try:
    from app.schemas.security import SecurityIncidentCreate
    data = {
        "incident_type": "suspicious",
        "severity": "medium",
        "description": "Unknown person loitering",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "location": "Main Gate",
        "witness_count": 0,
        "evidence_count": 0,
    }
    print(f"Data: {data}")
    obj = SecurityIncidentCreate(**data)
    print("Validation successful")
except Exception as e:
    print(f"Validation failed: {e}")
