from typing import List, Optional, Dict, Any

_STUDENTS_STORE: List[Dict[str, Any]] = []


class StudentRepository:
    @staticmethod
    def find_all() -> List[Dict[str, Any]]:
        return _STUDENTS_STORE

    @staticmethod
    def find_by_id(student_id: str) -> Optional[Dict[str, Any]]:
        for s in _STUDENTS_STORE:
            if s["id"] == student_id:
                return s
        return None

    @staticmethod
    def save(student: Dict[str, Any]) -> Dict[str, Any]:
        _STUDENTS_STORE.append(student)
        return student
