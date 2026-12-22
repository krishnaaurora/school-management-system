import { useState, useEffect } from 'react';
import { studentApi } from '../api';

const EMPTY_TIMETABLE = { Mon: [], Tue: [], Wed: [], Thu: [], Fri: [] };
const EMPTY_ATTENDANCE = { overall: 0, subjects: [], monthly: [] };

function getStoredStudentProfile() {
  try {
    const stored = localStorage.getItem('gis_user');
    if (stored) {
      const parsed = JSON.parse(stored);
      return {
        id: parsed.profileId || parsed.id || '',
        name: parsed.name || '',
        email: parsed.email || '',
        grade: parsed.grade || parsed.class_name || '',
        section: parsed.section || '',
        rollNo: parsed.rollNumber || parsed.roll_no || '',
        role: parsed.role || 'STUDENT',
      };
    }
  } catch {}
  return { id: '', name: '', email: '', grade: '', section: '', rollNo: '', role: 'STUDENT' };
}

export function useStudentData() {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [student, setStudent] = useState(getStoredStudentProfile);
  const [summary, setSummary] = useState({});
  const [timetable, setTimetable] = useState(EMPTY_TIMETABLE);
  const [attendance, setAttendance] = useState(EMPTY_ATTENDANCE);
  const [subjects, setSubjects] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [exams, setExams] = useState([]);
  const [announcements, setAnnouncements] = useState([]);
  const [notifications, setNotifications] = useState([]);

  const [selectedDay, setSelectedDay] = useState('Mon');
  const [selectedSubjectDetail, setSelectedSubjectDetail] = useState(null);

  useEffect(() => {
    let active = true;
    const loadStudentData = async () => {
      setLoading(true);
      try {
        const [profileData, ttData, attData, examData, annData, notifData] = await Promise.all([
          studentApi.getProfile(),
          studentApi.getTimetable(),
          studentApi.getAttendance(),
          studentApi.getExams(),
          studentApi.getAnnouncements(),
          studentApi.getNotifications(),
        ]);
        if (!active) return;
        if (profileData) setStudent(prev => ({ ...prev, ...profileData }));
        if (ttData && Object.keys(ttData).length > 0) setTimetable(ttData);
        if (attData) setAttendance(attData);
        if (Array.isArray(examData)) setExams(examData);
        if (Array.isArray(annData)) setAnnouncements(annData);
        if (Array.isArray(notifData)) setNotifications(notifData);
      } finally {
        if (active) setLoading(false);
      }
    };
    loadStudentData();
    return () => { active = false; };
  }, []);

  const handleTabChange = (tabId) => {
    setActiveTab(tabId);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleMarkNotificationRead = (id) => {
    setNotifications(prev =>
      prev.map(n => n.id === id ? { ...n, read: true } : n)
    );
  };

  const handleMarkAllNotificationsRead = () => {
    setNotifications(prev => prev.map(n => ({ ...n, read: true })));
  };

  const handleClearNotifications = () => {
    setNotifications([]);
  };

  return {
    loading,
    activeTab,
    student,
    summary,
    timetable,
    attendance,
    subjects,
    teachers,
    exams,
    announcements,
    notifications,
    selectedDay,
    setSelectedDay,
    selectedSubjectDetail,
    setSelectedSubjectDetail,
    handleTabChange,
    handleMarkNotificationRead,
    handleMarkAllNotificationsRead,
    handleClearNotifications,
  };
}
