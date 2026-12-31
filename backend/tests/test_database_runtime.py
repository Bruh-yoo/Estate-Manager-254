import os
import unittest
from urllib.parse import urlparse

import asyncpg


class TestAppRoleDatabaseAuthentication(unittest.IsolatedAsyncioTestCase):
    async def test_app_role_can_connect_to_estate_database(self) -> None:
        database_url = os.environ["DATABASE_URL"]
        native_url = database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
        parsed_url = urlparse(native_url)
        expected_database = parsed_url.path.lstrip("/")

        connection = await asyncpg.connect(native_url)
        try:
            user_and_database = await connection.fetchval(
                "SELECT current_user || '|' || current_database()"
            )
            self.assertEqual(
                user_and_database,
                f"{parsed_url.username}|{expected_database}",
            )
        finally:
            await connection.close()
