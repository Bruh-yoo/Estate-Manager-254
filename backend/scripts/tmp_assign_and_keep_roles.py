import asyncio
import os

import asyncpg
from passlib.context import CryptContext

# Similar to tmp_assign_roles.py but does NOT perform cleanup by default.
# Set CLEANUP=1 in the environment to remove test users after verification.

try:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    _ = pwd_context.hash("build-verification")
except Exception:
    pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


async def main():
    d = os.environ.get("DATABASE_URL")
    if not d:
        print("DATABASE_URL not found in env")
        return
    d = d.replace("+asyncpg", "")
    conn = await asyncpg.connect(d)

    test_users = [
        ("test_admin@example.com", "Admin", 2),
        ("test_finance@example.com", "Finance", 3),
        ("test_board@example.com", "Board", 4),
        ("test_security@example.com", "Security", 5),
        ("test_member@example.com", "Member", 6),
    ]

    created_ids = []
    for email, name, role_id in test_users:
        row = await conn.fetchrow("SELECT id FROM users WHERE email=$1", email)
        if row:
            uid = str(row["id"])
        else:
            pwd = get_password_hash("Temporary-Test-Password-123!")
            rec = await conn.fetchrow(
                "INSERT INTO users (email, phone, password_hash, first_name, last_name, is_active, is_verified) VALUES ($1,$2,$3,$4,$5,true,false) RETURNING id",
                email,
                None,
                pwd,
                "Temp",
                name,
            )
            uid = str(rec["id"])
            created_ids.append(uid)
        await conn.execute(
            "INSERT INTO user_roles(user_id, role_id, assigned_by) SELECT $1,$2,NULL WHERE NOT EXISTS (SELECT 1 FROM user_roles WHERE user_id=$1 AND role_id=$2)",
            uid,
            role_id,
        )

    rows = await conn.fetch(
        "select u.email, array_agg(r.name) as roles from users u join user_roles ur on u.id=ur.user_id join roles r on r.id=ur.role_id where u.email like 'test_%' group by u.email order by u.email"
    )
    print("VERIFIED_ROLES:")
    for r in rows:
        print(r["email"], r["roles"])

    if os.environ.get("CLEANUP"):
        await conn.execute(
            "delete from user_roles where user_id in (select id from users where email like 'test_%')"
        )
        await conn.execute("delete from users where email like 'test_%'")
        print("CLEANUP_DONE")
    else:
        print("NOTE: test users were created and NOT cleaned up (CLEANUP env not set).")

    await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
