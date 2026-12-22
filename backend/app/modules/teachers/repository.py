from typing import List, Optional, Dict, Any
from app.modules.teachers.models import TeacherModel

_TEACHERS_STORE: List[Dict[str, Any]] = []


class TeacherRepository:
    @staticmethod
    def find_all() -> List[Dict[str, Any]]:
        return _TEACHERS_STORE

    @staticmethod
    def find_by_id(teacher_id: str) -> Optional[Dict[str, Any]]:
        for t in _TEACHERS_STORE:
            if t["id"] == teacher_id:
                return t
        return None

    @staticmethod
    def save(record: Dict[str, Any]) -> Dict[str, Any]:
        _TEACHERS_STORE.append(record)
        return record
