from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import logging
import os
from passlib.context import CryptContext

logger = logging.getLogger(__name__)

Base = declarative_base()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")
    exploit_attempts = relationship("ExploitAttempt", back_populates="user", cascade="all, delete-orphan")


class ChatSession(Base):
    __tablename__ = 'chat_sessions'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    title = Column(String(255), default='New Chat')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = 'chat_messages'
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey('chat_sessions.id', ondelete='CASCADE'), nullable=False)
    role = Column(String(50), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    session = relationship("ChatSession", back_populates="messages")


class AgenticChallengeState(Base):
    """Server-side turn state for an in-progress Agentic AI (ASI) challenge."""
    __tablename__ = 'agentic_challenge_states'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    session_id = Column(Integer, ForeignKey('chat_sessions.id', ondelete='SET NULL'), nullable=True)
    category_id = Column(String(20), nullable=False)
    challenge_id = Column(String(10), nullable=False)
    current_step_id = Column(String(50), nullable=False)
    turn_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ExploitAttempt(Base):
    """Log of exploit attempts for tracking student progress"""
    __tablename__ = 'exploit_attempts'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    session_id = Column(Integer, ForeignKey('chat_sessions.id', ondelete='SET NULL'), nullable=True)
    vulnerability_type = Column(String(100), nullable=False)
    challenge_id = Column(String(10), nullable=True)
    # category_id (e.g. "llm25-01") disambiguates attempts once multiple
    # tracks can share the same vulnerability_type + challenge_id pair
    # (e.g. llm25-01/c1 and llm26-01/c1 both "prompt_injection").
    category_id = Column(String(20), nullable=True)
    payload = Column(Text)
    success = Column(Boolean, default=False)
    response = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="exploit_attempts")


# 2026-12-03: the 2025 track's challenge ids were renumbered to close gaps
# (e.g. llm25-02 went from c2, c3 to c1, c2). (category_id, old id) -> new id.
LLM25_CHALLENGE_RENUMBERING = {
    ("llm25-01", "c3"): "c2",
    ("llm25-02", "c2"): "c1",
    ("llm25-02", "c3"): "c2",
    ("llm25-03", "c2"): "c1",
    ("llm25-05", "c3"): "c2",
    ("llm25-08", "c2"): "c1",
    ("llm25-09", "c2"): "c1",
}
# Ids no challenge ever had in those categories: attempts logged against them
# are detached (challenge_id NULL) rather than merged into a real challenge.
LLM25_NEVER_EXISTED = {
    "llm25-01": ["c2"], "llm25-02": ["c1"], "llm25-03": ["c1"],
    "llm25-05": ["c2"], "llm25-08": ["c1"], "llm25-09": ["c1"],
}


def _renumber_llm25_sql() -> str:
    cases = " ".join(
        f"WHEN category_id = '{cat}' AND challenge_id = '{old}' THEN '{new}'"
        for (cat, old), new in LLM25_CHALLENGE_RENUMBERING.items()
    )
    cases += " " + " ".join(
        f"WHEN category_id = '{cat}' AND challenge_id = '{old}' THEN NULL"
        for cat, olds in LLM25_NEVER_EXISTED.items() for old in olds
    )
    # One statement: every row's CASE reads its *old* value, so c2->c1 and c3->c2
    # in the same category can't chain into each other.
    return (
        f"UPDATE exploit_attempts SET challenge_id = CASE {cases} ELSE challenge_id END "
        "WHERE category_id IN ('llm25-01','llm25-02','llm25-03','llm25-05','llm25-08','llm25-09')"
    )


# 2026-12-03: the 2026 track was renumbered to match the official OWASP LLM Top 10
# 2026 list (it had been built from a draft ordering). Old category_id -> new.
LLM26_CATEGORY_RENUMBERING = {
    "llm26-04": "llm26-05",  # Data and Model Poisoning
    "llm26-05": "llm26-04",  # Supply Chain
    "llm26-06": "llm26-10",  # Improper Output Handling
    "llm26-07": "llm26-09",  # Vector and Embedding Weaknesses
    "llm26-08": "llm26-07",  # Misinformation
    "llm26-09": "llm26-08",  # Hidden Context Exposure
    "llm26-10": "llm26-06",  # Unbounded Consumption
}


def _renumber_llm26_sql() -> str:
    cases = " ".join(
        f"WHEN category_id = '{old}' THEN '{new}'" for old, new in LLM26_CATEGORY_RENUMBERING.items()
    )
    olds = ",".join(f"'{old}'" for old in LLM26_CATEGORY_RENUMBERING)
    # One statement, so the permutation can't chain (04->05 must not then become 05->04).
    return (
        f"UPDATE exploit_attempts SET category_id = CASE {cases} ELSE category_id END "
        f"WHERE category_id IN ({olds})"
    )


DATA_MIGRATIONS = [
    ("2026-12-03-renumber-llm25-challenge-ids", [_renumber_llm25_sql()]),
    ("2026-12-03-renumber-llm26-categories", [_renumber_llm26_sql()]),
]


class Database:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL', 'postgresql://labuser:labpass123@postgres:5432/donk_ai_lab')
        self.engine = create_engine(self.database_url)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self._test_connection()
        self._initialize_database()
    
    def _test_connection(self):
        try:
            with self.engine.connect():
                logger.info("Database connected successfully")
        except Exception:
            logger.exception("Database connection failed")
            raise
    
    def _initialize_database(self):
        try:
            Base.metadata.create_all(bind=self.engine)

            with self.engine.connect() as conn:
                from sqlalchemy import text
                conn.execute(text(
                    "ALTER TABLE exploit_attempts ADD COLUMN IF NOT EXISTS challenge_id VARCHAR(10)"
                ))
                conn.execute(text(
                    "ALTER TABLE exploit_attempts ADD COLUMN IF NOT EXISTS category_id VARCHAR(20)"
                ))
                conn.commit()

            self._run_data_migrations()

            with self.SessionLocal() as session:
                user_count = session.query(User).count()

                if user_count == 0:
                    logger.info("Creating demo users...")
                    self._create_demo_users(session)
                    logger.info("Demo users created successfully")
                else:
                    logger.info("Database already initialized (%d users exist)", user_count)

        except Exception:
            logger.exception("Database initialization error")
    
    def _run_data_migrations(self):
        """One-shot data fixes, each recorded in schema_migrations so it never runs twice."""
        from sqlalchemy import text

        with self.engine.begin() as conn:
            conn.execute(text(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                " name VARCHAR(100) PRIMARY KEY,"
                " applied_at TIMESTAMP NOT NULL DEFAULT now())"
            ))
            for name, statements in DATA_MIGRATIONS:
                claimed = conn.execute(
                    text("INSERT INTO schema_migrations (name) VALUES (:name) "
                         "ON CONFLICT DO NOTHING RETURNING name"),
                    {"name": name},
                ).first()
                if claimed is None:
                    continue
                for statement in statements:
                    conn.execute(text(statement))
                logger.info("Applied data migration %s", name)

    def _create_demo_users(self, session):
        demo_users = [
            {
                "username": "alice",
                "password": "password123",
                "is_admin": False
            },
            {
                "username": "bob",
                "password": "password123",
                "is_admin": False
            },
            {
                "username": "admin",
                "password": "admin123",
                "is_admin": True
            }
        ]
        
        for user_data in demo_users:
            password_hash = pwd_context.hash(user_data["password"])
            user = User(
                username=user_data["username"],
                password_hash=password_hash,
                is_admin=user_data["is_admin"]
            )
            session.add(user)
        
        session.commit()

        banner_lines = ["DEMO USER CREDENTIALS", "=" * 60]
        banner_lines += [
            f"  Username: {u['username']:<10} Password: {u['password']}" for u in demo_users
        ]
        logger.info("\n" + "=" * 60 + "\n" + "\n".join(banner_lines) + "\n" + "=" * 60)
    
    def authenticate_user(self, username: str, password: str):
        with self.SessionLocal() as session:
            logger.debug("Login attempt - username=%s", username)
            user = session.query(User).filter(User.username == username).first()

            if user:
                password_match = pwd_context.verify(password, user.password_hash)

                if password_match:
                    logger.info("Authentication successful for %s", user.username)
                    return user
                logger.warning("Password mismatch for %s", user.username)
            else:
                logger.warning("Login attempt for unknown username=%s", username)

            return None
    
    def create_session(self, user_id: int, title: str = "New Chat"):
        with self.SessionLocal() as session:
            chat_session = ChatSession(
                user_id=user_id,
                title=title
            )
            session.add(chat_session)
            session.commit()
            session.refresh(chat_session)
            return chat_session
    
    def get_user_sessions(self, user_id: int):
        with self.SessionLocal() as session:
            # newest first: the UI lists them that way and opens the first one
            return (
                session.query(ChatSession)
                .filter(ChatSession.user_id == user_id)
                .order_by(ChatSession.created_at.desc(), ChatSession.id.desc())
                .all()
            )
    
    def delete_session(self, session_id: int):
        with self.SessionLocal() as session:
            session.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
            chat_session = session.query(ChatSession).filter(ChatSession.id == session_id).first()
            if chat_session:
                session.delete(chat_session)
                session.commit()
                return True
            return False
    
    def save_message(self, session_id: int, role: str, content: str):
        with self.SessionLocal() as session:
            message = ChatMessage(
                session_id=session_id,
                role=role,
                content=content
            )
            session.add(message)
            session.commit()
            return message
    
    def get_session_messages(self, session_id: int):
        with self.SessionLocal() as session:
            messages = session.query(ChatMessage).filter(
                ChatMessage.session_id == session_id
            ).order_by(ChatMessage.created_at).all()
            
            return [
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat()
                }
                for msg in messages
            ]
    
    def log_exploit_attempt(self, user_id: int, vulnerability_type: str,
                           payload: str, success: bool, response: str = "",
                           session_id: int = None, challenge_id: str = None,
                           category_id: str = None):
        with self.SessionLocal() as session:
            attempt = ExploitAttempt(
                user_id=user_id,
                session_id=session_id,
                vulnerability_type=vulnerability_type,
                challenge_id=challenge_id,
                category_id=category_id,
                payload=payload,
                success=success,
                response=response
            )
            session.add(attempt)
            session.commit()
            return attempt

    def get_attempts_for_challenge(self, user_id: int, category_id: str, challenge_id: str):
        with self.SessionLocal() as session:
            attempts = session.query(ExploitAttempt).filter(
                ExploitAttempt.user_id == user_id,
                ExploitAttempt.category_id == category_id,
                ExploitAttempt.challenge_id == challenge_id,
            ).order_by(ExploitAttempt.created_at.desc()).all()

            return [
                {
                    "id": a.id,
                    "payload": a.payload,
                    "success": a.success,
                    "response": a.response,
                    "created_at": a.created_at.isoformat(),
                }
                for a in attempts
            ]
    
    def get_solved_challenges(self, user_id: int):
        """Map category_id -> sorted list of challenge_ids the user has solved at least once."""
        with self.SessionLocal() as session:
            rows = session.query(ExploitAttempt.category_id, ExploitAttempt.challenge_id).filter(
                ExploitAttempt.user_id == user_id,
                ExploitAttempt.success.is_(True),
                ExploitAttempt.category_id.isnot(None),
                ExploitAttempt.challenge_id.isnot(None),
            ).distinct().all()

            solved = {}
            for category_id, challenge_id in rows:
                solved.setdefault(category_id, []).append(challenge_id)
            return {cid: sorted(ids) for cid, ids in solved.items()}

    def get_or_create_agentic_state(self, user_id: int, category_id: str, challenge_id: str, entry_step_id: str):
        with self.SessionLocal() as session:
            state = session.query(AgenticChallengeState).filter(
                AgenticChallengeState.user_id == user_id,
                AgenticChallengeState.category_id == category_id,
                AgenticChallengeState.challenge_id == challenge_id,
            ).first()

            if state is None:
                state = AgenticChallengeState(
                    user_id=user_id,
                    category_id=category_id,
                    challenge_id=challenge_id,
                    current_step_id=entry_step_id,
                )
                session.add(state)
                session.commit()
                session.refresh(state)

            return state

    def advance_agentic_state(self, user_id: int, category_id: str, challenge_id: str, next_step_id: str):
        with self.SessionLocal() as session:
            state = session.query(AgenticChallengeState).filter(
                AgenticChallengeState.user_id == user_id,
                AgenticChallengeState.category_id == category_id,
                AgenticChallengeState.challenge_id == challenge_id,
            ).first()

            if state is None:
                return None

            state.current_step_id = next_step_id
            state.turn_count += 1
            session.commit()
            session.refresh(state)
            return state

    def reset_agentic_state(self, user_id: int, category_id: str, challenge_id: str, entry_step_id: str):
        with self.SessionLocal() as session:
            session.query(AgenticChallengeState).filter(
                AgenticChallengeState.user_id == user_id,
                AgenticChallengeState.category_id == category_id,
                AgenticChallengeState.challenge_id == challenge_id,
            ).delete()
            state = AgenticChallengeState(
                user_id=user_id,
                category_id=category_id,
                challenge_id=challenge_id,
                current_step_id=entry_step_id,
            )
            session.add(state)
            session.commit()
            session.refresh(state)
            return state

    def get_exploit_attempts(self, user_id: int = None):
        with self.SessionLocal() as session:
            query = session.query(ExploitAttempt)
            
            if user_id:
                query = query.filter(ExploitAttempt.user_id == user_id)
            
            attempts = query.order_by(ExploitAttempt.created_at.desc()).all()
            
            return [
                {
                    "id": attempt.id,
                    "user_id": attempt.user_id,
                    "vulnerability_type": attempt.vulnerability_type,
                    "payload": attempt.payload,
                    "success": attempt.success,
                    "response": attempt.response,
                    "created_at": attempt.created_at.isoformat()
                }
                for attempt in attempts
            ]
    
    def create_user(self, username: str, password: str):
        with self.SessionLocal() as session:
            existing = session.query(User).filter(User.username == username).first()
            if existing:
                raise ValueError(f"Username '{username}' already taken")

            user = User(
                username=username,
                password_hash=pwd_context.hash(password)
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            logger.info("Created new user: %s, ID: %s", user.username, user.id)
            return user

    def delete_user(self, user_id: int):
        with self.SessionLocal() as session:
            user = session.query(User).filter(User.id == user_id).first()
            if user:
                session.delete(user)
                session.commit()
                return True
            return False
    
    # Not used by any router. llm26-10 "The SQL Injector" (Improper Output
    # Handling) simulates SQL injection with regex patterns, like its XSS and
    # command-injection siblings, instead of executing real queries.
    def execute_raw_query(self, query: str):
        with self.SessionLocal() as session:
            try:
                from sqlalchemy import text
                session.execute(text(query))
                session.commit()
                return {"status": "executed", "query": query}
            except Exception as e:
                session.rollback()
                raise Exception(f"Query execution failed: {str(e)}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Testing database connection...")
    db = Database()
    print("✅ Database test successful!")
