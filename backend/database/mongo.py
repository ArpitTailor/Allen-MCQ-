import logging
from typing import Optional
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


class MongoManager:
    """Manages MongoDB / MongoDB Atlas connections and collection indexes."""

    COLLECTIONS = (
        "users",
        "pdf_documents",
        "extracted_content",
        "topics",
        "questions",
        "question_history",
        "test_attempts",
        "user_progress",
    )

    def __init__(self) -> None:
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None

    def connect(self, uri: str, db_name: str, client: Optional[MongoClient] = None) -> Database:
        """Connect to MongoDB (Atlas or local) and ensure required indexes exist."""
        if client is not None:
            self.client = client
        else:
            self.client = MongoClient(
                uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                retryWrites=True,
            )
        self.db = self.client[db_name]
        try:
            self.client.admin.command("ping")
            self.ensure_indexes()
            logger.info("Connected to MongoDB database '%s'", db_name)
        except PyMongoError as exc:
            logger.warning("MongoDB ping/index warning (will retry on demand): %s", exc)
        return self.db

    def ensure_indexes(self) -> None:
        """Create indexes on all 8 collections for fast queries and deduplication."""
        if self.db is None:
            return

        self.db.users.create_index([("email", ASCENDING)], unique=True)
        self.db.users.create_index([("user_id", ASCENDING)], unique=True)

        self.db.pdf_documents.create_index([("document_id", ASCENDING)], unique=True)
        self.db.pdf_documents.create_index([("sha256", ASCENDING)])
        self.db.pdf_documents.create_index([("status", ASCENDING)])

        self.db.extracted_content.create_index([("chunk_id", ASCENDING)], unique=True)
        self.db.extracted_content.create_index(
            [("document_id", ASCENDING), ("page_number", ASCENDING)]
        )
        self.db.extracted_content.create_index([("remedy", ASCENDING)])
        self.db.extracted_content.create_index([("category", ASCENDING)])
        self.db.extracted_content.create_index([("folder", ASCENDING)])
        self.db.extracted_content.create_index([("folders", ASCENDING)])
        self.db.extracted_content.create_index([("chapter", ASCENDING)])
        self.db.extracted_content.create_index([("is_excluded", ASCENDING)])

        self.db.topics.create_index(
            [("document_id", ASCENDING), ("slug", ASCENDING)], unique=True
        )
        self.db.topics.create_index([("category", ASCENDING)])
        self.db.topics.create_index([("remedy", ASCENDING)])

        self.db.questions.create_index([("question_uid", ASCENDING)], unique=True)
        self.db.questions.create_index([("content_hash", ASCENDING)], unique=True)
        self.db.questions.create_index([("category", ASCENDING), ("difficulty", ASCENDING)])
        self.db.questions.create_index([("folder", ASCENDING), ("difficulty", ASCENDING)])
        self.db.questions.create_index([("folders", ASCENDING)])
        self.db.questions.create_index([("remedy", ASCENDING)])
        self.db.questions.create_index([("chapter", ASCENDING)])
        self.db.questions.create_index([("question_type", ASCENDING)])
        self.db.questions.create_index([("page_number", ASCENDING)])
        self.db.questions.create_index([("verified", ASCENDING)])

        self.db.question_history.create_index(
            [("user_id", ASCENDING), ("question_uid", ASCENDING)]
        )
        self.db.question_history.create_index(
            [("user_id", ASCENDING), ("attempt_id", ASCENDING)]
        )
        self.db.question_history.create_index([("answered_at", DESCENDING)])

        self.db.test_attempts.create_index([("attempt_id", ASCENDING)], unique=True)
        self.db.test_attempts.create_index(
            [("user_id", ASCENDING), ("started_at", DESCENDING)]
        )

        self.db.user_progress.create_index([("user_id", ASCENDING)], unique=True)

    def ping(self) -> bool:
        """Check whether MongoDB is reachable."""
        if self.client is None:
            return False
        try:
            self.client.admin.command("ping")
            return True
        except PyMongoError:
            return False

    def close(self) -> None:
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None


mongo_manager = MongoManager()


def init_db(uri: str, db_name: str, client: Optional[MongoClient] = None) -> Database:
    return mongo_manager.connect(uri=uri, db_name=db_name, client=client)


def get_db() -> Database:
    if mongo_manager.db is None:
        raise RuntimeError("Database has not been initialized. Call init_db first.")
    return mongo_manager.db

