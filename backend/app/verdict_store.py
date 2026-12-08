"""Database-backed saved verdicts (see app/engine/store.py for the rules).

Concurrency: many people can check the same link at the same moment, so every write is a single
atomic upsert (INSERT ... ON CONFLICT DO UPDATE), counters are incremented inside the database
(check_count = check_count + 1), and each write is committed straight away. No write transaction is
ever held open while a check waits on the network. Works on SQLite (dev) and Postgres (production)."""
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from . import db
from .engine.store import DOMAIN_TTL, LINK_TTL, Counts, SavedDomain, SavedLink, now


def _aware(dt: datetime | None) -> datetime | None:
    # SQLite returns naive datetimes; treat them as UTC.
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class DbStore:
    def __init__(self, session: Session):
        self.s = session
        self._insert = pg_insert if session.get_bind().dialect.name == "postgresql" else sqlite_insert

    # ---------- reads (each ends its transaction, so no connection is held during network waits) ----------

    def get_link(self, key):
        row = self.s.execute(
            select(db.SavedLinkVerdict.record, db.SavedLinkVerdict.expires_at)
            .where(db.SavedLinkVerdict.url_hash == key)
        ).first()
        self.s.commit()
        if row and row.record and _aware(row.expires_at) and _aware(row.expires_at) > now():
            return SavedLink.from_json(row.record)
        return None

    def get_domain(self, domain):
        row = self.s.execute(
            select(db.SavedWebsite.record, db.SavedWebsite.expires_at).where(db.SavedWebsite.domain == domain)
        ).first()
        self.s.commit()
        if row and row.record and _aware(row.expires_at) and _aware(row.expires_at) > now():
            return SavedDomain.from_json(row.record)
        return None

    # ---------- writes (each one atomic and committed immediately) ----------

    def save_link(self, key, saved: SavedLink):
        t = db.SavedLinkVerdict.__table__
        values = dict(domain=saved.domain, verdict=saved.verdict, record=saved.to_json(),
                      expires_at=now() + LINK_TTL[saved.verdict])
        stmt = self._insert(t).values(url_hash=key, check_count=0, first_checked=now(), last_checked=now(), **values)
        self.s.execute(stmt.on_conflict_do_update(index_elements=[t.c.url_hash], set_=values))
        self.s.commit()

    def save_domain(self, domain, saved: SavedDomain):
        t = db.SavedWebsite.__table__
        values = dict(record=saved.to_json(), expires_at=now() + DOMAIN_TTL)
        stmt = self._insert(t).values(domain=domain, check_count=0, first_checked=now(), **values)
        self.s.execute(stmt.on_conflict_do_update(index_elements=[t.c.domain], set_=values))
        self.s.commit()

    def record_check(self, key, domain):
        lt, st = db.SavedLinkVerdict.__table__, db.SavedWebsite.__table__
        link_stmt = self._insert(lt).values(
            url_hash=key, domain=domain, verdict="safe", check_count=1, first_checked=now(), last_checked=now()
        )
        link_count = self.s.execute(
            link_stmt.on_conflict_do_update(
                index_elements=[lt.c.url_hash],
                set_={"check_count": lt.c.check_count + 1, "last_checked": now()},
            ).returning(lt.c.check_count)
        ).scalar_one()
        site_stmt = self._insert(st).values(domain=domain, check_count=1, first_checked=now())
        site = self.s.execute(
            site_stmt.on_conflict_do_update(
                index_elements=[st.c.domain], set_={"check_count": st.c.check_count + 1}
            ).returning(st.c.check_count, st.c.first_checked)
        ).one()
        self.s.commit()
        return Counts(link_count, site.check_count, _aware(site.first_checked).date().isoformat())

    def invalidate_domains(self, domains):
        """Forget saved answers for these websites so the next check is done fresh.
        Check counters are kept. The caller commits."""
        if not domains:
            return 0
        n = self.s.execute(
            update(db.SavedLinkVerdict).where(db.SavedLinkVerdict.domain.in_(domains),
                                              db.SavedLinkVerdict.record.is_not(None))
            .values(record=None, expires_at=None)
        ).rowcount or 0
        n += self.s.execute(
            update(db.SavedWebsite).where(db.SavedWebsite.domain.in_(domains), db.SavedWebsite.record.is_not(None))
            .values(record=None, expires_at=None)
        ).rowcount or 0
        return n
