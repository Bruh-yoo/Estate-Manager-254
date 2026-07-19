---
version: "1.0.0"
revision_history:
  - date: "2026-07-19"
    author: "Estate Manager Team"
    change: "Initial version"
author: "Estate Manager Team"
approval_status: "Approved"
related_documents:
  - "docs/governance/DISASTER_RECOVERY.md"
  - "docs/governance/DATA_GOVERNANCE.md"
---

# Backup Strategy

## Overview

This document defines the backup strategy for Estate Manager, ensuring data availability and recoverability in case of system failures.

## Backup Objectives

### Recovery Point Objective (RPO)

- **Database**: 24 hours (daily backups)
- **Files**: 1 hour (continuous backup)
- **Configuration**: Real-time (Git version control)

### Recovery Time Objective (RTO)

- **Database**: 4 hours
- **Files**: 2 hours
- **Full System**: 8 hours

## Backup Types

### Full Backups

- **Frequency**: Weekly (Sunday 02:00 UTC)
- **Retention**: 4 weeks
- **Storage**: Encrypted cloud storage

### Incremental Backups

- **Frequency**: Daily (02:00 UTC)
- **Retention**: 30 days
- **Storage**: Encrypted cloud storage

### Transaction Log Backups

- **Frequency**: Every 15 minutes
- **Retention**: 7 days
- **Storage**: Encrypted cloud storage

## Data to Backup

### Critical Data

| Data | Backup Method | RPO |
|------|---------------|-----|
| PostgreSQL database | pg_dump + WAL | 15 min |
| Member documents | MinIO versioning | 1 hour |
| CCTV footage | Object storage replication | 24 hours |
| Configuration | Git repository | Real-time |
| Application code | Git repository | Real-time |

### Non-Critical Data

| Data | Backup Method | RPO |
|------|---------------|-----|
| Logs | Log aggregation | 1 hour |
| Cache | Redis persistence | 24 hours |
| Temporary files | None | N/A |

## Backup Storage

### Primary Storage

- **Location**: AWS S3 (eu-west-1)
- **Encryption**: AES-256 server-side
- **Access**: IAM roles with least privilege

### Secondary Storage

- **Location**: Google Cloud Storage (asia-southeast1)
- **Encryption**: AES-256 server-side
- **Access**: Service account with least privilege

### Offline Storage

- **Location**: Offline encrypted drives
- **Frequency**: Monthly snapshots
- **Retention**: 12 months

## Backup Process

### Automated Backup Script

```bash
#!/bin/bash
# Daily backup script

# Database backup
pg_dump -h $DB_HOST -U $DB_USER $DB_NAME | \
  gzip > /backups/db_$(date +%Y%m%d).sql.gz

# Upload to cloud
aws s3 cp /backups/db_$(date +%Y%m%d).sql.gz \
  s3://estate-manager-backups/database/

# Verify backup
aws s3 ls s3://estate-manager-backups/database/ | \
  grep $(date +%Y%m%d)
```

### Backup Verification

- Weekly restore tests
- Integrity checksums
- Backup size monitoring
- Alert on backup failure

## Retention Policy

| Data Type | Retention | Archive |
|-----------|-----------|---------|
| Database (full) | 4 weeks | 12 months |
| Database (incremental) | 30 days | N/A |
| Transaction logs | 7 days | N/A |
| Documents | 7 years | Permanent |
| CCTV footage | 30 days | 90 days |
| Logs | 90 days | 1 year |

## Security Controls

### Encryption

- AES-256 for all backups
- Key management via AWS KMS
- Key rotation every 90 days

### Access Control

- IAM roles for backup service
- MFA for backup access
- Audit logging for all access

### Network Security

- Private network for backup traffic
- TLS for data transfer
- Firewall rules for backup servers

## Monitoring and Alerts

### Backup Metrics

- Backup success rate
- Backup duration
- Storage utilization
- Restore test results

### Alerts

- Backup failure (immediate)
- Storage threshold (80%, 90%, 95%)
- Restore test failure (immediate)
- Integrity check failure (immediate)

## Related Documents

- [Disaster Recovery](DISASTER_RECOVERY.md)
- [Data Governance](DATA_GOVERNANCE.md)
- [Incident Response](INCIDENT_RESPONSE.md)