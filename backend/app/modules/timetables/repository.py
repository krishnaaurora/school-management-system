from typing import List, Optional, Dict, Any

_TIMETABLE_STORE: List[Dict[str, Any]] = []


class TimetableRepository:
    @staticmethod
    def find_all() -> List[Dict[str, Any]]:
        return _TIMETABLE_STORE

    @staticmethod
    def find_by_id(period_id: str) -> Optional[Dict[str, Any]]:
        for p in _TIMETABLE_STORE:
            if p["id"] == period_id:
                return p
        return None
