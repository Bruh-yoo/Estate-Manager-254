import asyncio
import os
import unittest

import asyncpg


class TestAppRoleDatabaseAuthentication(unittest.IsolatedAsyncioTestCase):
    async def test_app_role_can_connect_to_estate_database(self) -> None:
        database_url = os.environ["DATABASE_URL"]
        native_url = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)

        connection = await asyncpg.connect(native_url)
        try:
            user_and_database = await connection.fetchval(
                "SELECT current_user || '|' || current_database()"
            )
            self.assertEqual(user_and_database, "estate_app|estate_db")
        finally:
            await connection.close()
