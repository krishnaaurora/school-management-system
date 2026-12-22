from typing import List, Optional, Dict, Any

_INQUIRIES_STORE: List[Dict[str, Any]] = []


class AdmissionRepository:
    @staticmethod
    def find_all() -> List[Dict[str, Any]]:
        return _INQUIRIES_STORE

    @staticmethod
    def insert(inquiry: Dict[str, Any]) -> Dict[str, Any]:
        _INQUIRIES_STORE.insert(0, inquiry)
        return inquiry
