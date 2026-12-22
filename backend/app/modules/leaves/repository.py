from typing import List, Optional, Dict, Any

_LEAVES_STORE: List[Dict[str, Any]] = []


class LeaveRepository:
    @staticmethod
    def find_all() -> List[Dict[str, Any]]:
        return _LEAVES_STORE

    @staticmethod
    def find_by_id(leave_id: str) -> Optional[Dict[str, Any]]:
        for l in _LEAVES_STORE:
            if l["id"] == leave_id:
                return l
        return None

    @staticmethod
    def insert(leave: Dict[str, Any]) -> Dict[str, Any]:
        _LEAVES_STORE.insert(0, leave)
        return leave
