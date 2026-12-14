from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Optional

from backend.database.connection import Database


@dataclass
class Overstay:
    """A visitor who is still checked in after the visit's expected duration."""
    visit_id: int
    visitor_id: int
    visitor_name: str
    site_name: str
    checkin_time: datetime
    expected_duration_minutes: int
    minutes_over: int

    def to_dict(self) -> dict:
        d = asdict(self)
        d["checkin_time"] = self.checkin_time.isoformat()
        return d


class OverstayService:
    """Finds visits that ran past their expected duration, so security can follow up."""

    def __init__(self, db: Optional[Database] = None):
        self.db = db or Database()

    def find_overstays(self, now: Optional[datetime] = None) -> List[Overstay]:
        now = now or datetime.now()
        rows = self.db.fetchall("""
            SELECT v.visit_id, v.visitor_id, vi.full_name AS visitor_name, s.site_name,
                   v.checkin_time, v.expected_duration_minutes
            FROM Visits v
            INNER JOIN Visitors vi ON vi.visitor_id = v.visitor_id
            INNER JOIN Sites s ON s.site_id = v.site_id
            WHERE v.status = 'checked_in' AND v.checkin_time IS NOT NULL
        """) or []
        overstays = []
        for row in rows:
            minutes_in = int((now - row["checkin_time"]).total_seconds() // 60)
            over = minutes_in - row["expected_duration_minutes"]
            if over > 0:
                overstays.append(Overstay(
                    visit_id=row["visit_id"],
                    visitor_id=row["visitor_id"],
                    visitor_name=row["visitor_name"],
                    site_name=row["site_name"],
                    checkin_time=row["checkin_time"],
                    expected_duration_minutes=row["expected_duration_minutes"],
                    minutes_over=over,
                ))
        # Longest overstays first: those need attention soonest.
        return sorted(overstays, key=lambda o: o.minutes_over, reverse=True)
