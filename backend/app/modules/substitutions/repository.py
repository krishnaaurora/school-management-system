from typing import List, Optional, Dict, Any

_SUBSTITUTIONS_STORE: List[Dict[str, Any]] = []


class SubstitutionRepository:
    @staticmethod
    def find_all() -> List[Dict[str, Any]]:
        return _SUBSTITUTIONS_STORE

    @staticmethod
    def find_by_leave_id(leave_id: str) -> List[Dict[str, Any]]:
        return [s for s in _SUBSTITUTIONS_STORE if s["leave_id"] == leave_id]
