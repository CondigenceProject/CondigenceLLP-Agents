import asyncio
import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
import pymongo
from app.config import settings

logger = logging.getLogger("condigence.db")


class MongoDBManager:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    is_connected: bool = False

    async def connect(self):
        try:
            logger.info(f"Connecting to MongoDB at {settings.MONGODB_URI}...")
            self.client = AsyncIOMotorClient(
                settings.MONGODB_URI,
                serverSelectionTimeoutMS=5000
            )
            # Ping cluster with 5s timeout
            await asyncio.wait_for(self.client.admin.command("ping"), timeout=5.0)
            self.db = self.client[settings.MONGODB_DB_NAME]
            self.is_connected = True
            logger.info(f"Connected to MongoDB database: {settings.MONGODB_DB_NAME}")
            
            # Setup database indexes
            await self.init_indexes()
        except Exception as e:
            self.is_connected = False
            logger.warning(
                f"MongoDB connection offline ({type(e).__name__}: {e}). Running in development mode with in-memory persistence."
            )

    async def init_indexes(self):
        """
        Creates mandatory indexes and TTL indexes across auth and domain collections.
        """
        if self.db is None:
            return

        try:
            # 1. Users collection
            await self.db.users.create_index("email", unique=True)
            await self.db.users.create_index("org_id")
            await self.db.users.create_index("role")
            await self.db.users.create_index("status")

            # 2. Organizations collection
            await self.db.organizations.create_index("domain", unique=True)

            # 3. Email verifications collection (24h TTL)
            await self.db.email_verifications.create_index("token_hash", unique=True)
            await self.db.email_verifications.create_index("expires_at", expireAfterSeconds=0)

            # 4. Invites collection (72h TTL)
            await self.db.invites.create_index("token_hash", unique=True)
            await self.db.invites.create_index("email")
            await self.db.invites.create_index("expires_at", expireAfterSeconds=0)

            # 5. Password resets collection (1h TTL)
            await self.db.password_resets.create_index("token_hash", unique=True)
            await self.db.password_resets.create_index("expires_at", expireAfterSeconds=0)

            # 6. Sessions collection
            await self.db.sessions.create_index("refresh_token_hash", unique=True)
            await self.db.sessions.create_index("user_id")
            await self.db.sessions.create_index("expires_at", expireAfterSeconds=0)

            # 7. Intakes collection
            await self.db.intakes.create_index("customer_id")
            await self.db.intakes.create_index("org_id")
            await self.db.intakes.create_index("status")
            await self.db.intakes.create_index("created_at")

            logger.info("MongoDB authentication and intake indexes verified.")
        except Exception as e:
            logger.warning(f"Error creating MongoDB indexes: {e}")

    def get_database(self) -> Optional[AsyncIOMotorDatabase]:
        return self.db

    async def disconnect(self):
        if self.client:
            logger.info("Closing MongoDB connection...")
            self.client.close()
            self.is_connected = False


db_manager = MongoDBManager()


async def get_db() -> Optional[AsyncIOMotorDatabase]:
    return db_manager.get_database()
