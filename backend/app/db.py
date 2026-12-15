"""Database models (SQLAlchemy). SQLite locally; set DATABASE_URL to Postgres in production.

Privacy: check logs keep only the domain, a hash of the URL without its query string, and
the verdict - never the full message, the query string, or the user's IP address."""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text, create_engine, event, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from .config import get_settings


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class CheckLog(Base):
    __tablename__ = "check_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    mode: Mapped[str] = mapped_column(String(10))
    verdict: Mapped[str] = mapped_column(String(12), index=True)
    scam_type: Mapped[str] = mapped_column(String(32), index=True)
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tld: Mapped[str | None] = mapped_column(String(32), nullable=True)
    brand: Mapped[str | None] = mapped_column(String(64), nullable=True)
    url_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str] = mapped_column(String(10), default="web")  # web | api


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    content: Mapped[str] = mapped_column(Text)          # the link/message the user chose to report
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    scam_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(12), default="pending", index=True)  # pending|confirmed|rejected
    reporter: Mapped[str] = mapped_column(String(64))   # salted hash, used only for anti-abuse limits


class BlockedDomain(Base):
    __tablename__ = "blocked_domains"
    domain: Mapped[str] = mapped_column(String(255), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    source: Mapped[str] = mapped_column(String(32), default="report")


class SavedLinkVerdict(Base):
    """Saved answer for one link (key = privacy hash of the link without its query string)."""
    __tablename__ = "saved_link_verdicts"
    url_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    domain: Mapped[str] = mapped_column(String(255), index=True)
    verdict: Mapped[str] = mapped_column(String(12))
    record: Mapped[str | None] = mapped_column(Text, nullable=True)   # JSON (engine.store.SavedLink)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    check_count: Mapped[int] = mapped_column(Integer, default=0)
    first_checked: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    last_checked: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class SavedWebsite(Base):
    """Per-website check counter, plus a saved 'dangerous website' verdict when the website
    itself is proven dangerous."""
    __tablename__ = "saved_websites"
    domain: Mapped[str] = mapped_column(String(255), primary_key=True)
    record: Mapped[str | None] = mapped_column(Text, nullable=True)   # JSON (engine.store.SavedDomain)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    check_count: Mapped[int] = mapped_column(Integer, default=0)
    first_checked: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Appeal(Base):
    __tablename__ = "appeals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    domain: Mapped[str] = mapped_column(String(255))
    contact: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending|accepted|declined


_engine = None
_SessionLocal = None


def init_db() -> None:
    global _engine, _SessionLocal
    url = get_settings().database_url
    is_sqlite = url.startswith("sqlite")
    if is_sqlite:
        kwargs = {"connect_args": {"check_same_thread": False, "timeout": 30}}
    else:
        # Serverless hosts run many small copies, so each keeps few connections.
        # prepare_threshold=None: Supabase's connection pooler doesn't support prepared statements.
        size = (2, 3) if get_settings().temporary_disk else (10, 20)
        kwargs = {"pool_pre_ping": True, "pool_size": size[0], "max_overflow": size[1],
                  "connect_args": {"prepare_threshold": None}}
    _engine = create_engine(url, **kwargs)
    if is_sqlite:
        # Write-ahead logging lets reads continue during a write; busy_timeout makes a second writer
        # wait its turn instead of failing.
        @event.listens_for(_engine, "connect")
        def _sqlite_pragmas(dbapi_conn, _):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA busy_timeout=30000")
            cur.execute("PRAGMA synchronous=NORMAL")
            cur.close()
    _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    if is_sqlite:
        Base.metadata.create_all(_engine)
        return
    with _engine.begin() as c:
        # Several copies can start at the same moment: take turns, so only one creates the tables.
        c.execute(text("select pg_advisory_xact_lock(7263001)"))
        Base.metadata.create_all(c)
        # Supabase publishes every table in `public` through its own API. Row level security with no
        # policies closes that door; this app connects as the table owner, so it is unaffected.
        for t in Base.metadata.sorted_tables:
            off = c.scalar(text("select not relrowsecurity from pg_class where oid = to_regclass(:t)"), {"t": t.name})
            if off:
                c.execute(text(f'alter table "{t.name}" enable row level security'))


def get_session():
    if _SessionLocal is None:
        init_db()
    with _SessionLocal() as s:
        yield s


def blocked_domains(session: Session) -> set[str]:
    return set(session.scalars(select(BlockedDomain.domain)))
