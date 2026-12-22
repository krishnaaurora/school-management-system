import { useState, useEffect } from 'react';
import { teacherApi } from '../api';

function getInitialTeacherProfile() {
  try {
    const stored = localStorage.getItem('gis_user');
    if (stored) {
      const parsed = JSON.parse(stored);
      return {
        id: parsed.profileId || parsed.id || '',
        name: parsed.name || '',
        email: parsed.email || '',
        department: parsed.department || '',
        subject: parsed.subject || '',
        role: parsed.role_title || parsed.role || 'TEACHER',
      };
    }
  } catch {}
  return { id: '', name: '', email: '', department: '', subject: '', role: 'TEACHER' };
}

export function useTeacherData() {
  const [profile, setProfile] = useState(getInitialTeacherProfile);
  const [timetable, setTimetable] = useState([]);
  const [studentsRoster, setStudentsRoster] = useState({});
  const [leaves, setLeaves] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    const loadTeacherData = async () => {
      setLoading(true);
      try {
        const [ttRes, leavesRes] = await Promise.allSettled([
          teacherApi.getTimetable(),
          teacherApi.getLeaves(),
        ]);
        if (!active) return;
        if (ttRes.status === 'fulfilled' && Array.isArray(ttRes.value?.data)) {
          setTimetable(ttRes.value.data);
        }
        if (leavesRes.status === 'fulfilled' && Array.isArray(leavesRes.value?.data)) {
          setLeaves(leavesRes.value.data);
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    loadTeacherData();
    return () => { active = false; };
  }, []);

  // Submit leave request and automatically compute affected periods
  const submitLeaveRequest = async (leaveForm) => {
    // Generate affected classes from timetable
    const affectedPeriods = timetable
      .filter((t) => !t.isFree)
      .map((t) => ({
        period: `Period ${t.period} (${t.time})`,
        class_name: `Grade ${t.classId}`,
        room: `Room ${t.room}`,
        status: "Unassigned",
      }));

    const newLeave = {
      id: `LV-T-2026-${String(leaves.length + 1).padStart(3, '0')}`,
      dateRange: `${leaveForm.fromDate} to ${leaveForm.toDate}`,
      fromDate: leaveForm.fromDate,
      toDate: leaveForm.toDate,
      duration: leaveForm.duration || "1 day",
      type: leaveForm.type || "Personal Leave",
      reason: leaveForm.reason || "Personal reason",
      additionalNotes: leaveForm.additionalNotes || "",
      status: "Pending",
      appliedOn: new Date().toISOString().slice(0, 10),
      adminRemarks: "Pending Admin Review. AI substitution engine analyzing available faculty...",
      substitutesCovered: [],
      affectedClasses: affectedPeriods,
    };

    setLeaves((prev) => [newLeave, ...prev]);

    // Add notification
    const newNotif = {
      id: `NOTIF-${Date.now()}`,
      title: "Leave Request Submitted",
      description: `Your leave request for ${newLeave.dateRange} has been submitted for Admin approval.`,
      time: "Just now",
      unread: true,
      type: "leave-submitted",
    };
    setNotifications((prev) => [newNotif, ...prev]);

    // Attempt backend sync
    try {
      await teacherApi.submitLeave({
        teacher_id: profile.id,
        teacher_name: profile.name,
        subject: profile.subject,
        department: profile.department,
        dates: newLeave.dateRange,
        reason: newLeave.reason,
        type: newLeave.type,
        affected_classes: affectedPeriods,
      });
    } catch {
      // Offline fallback state already set
    }

    return newLeave;
  };

  // Mark student attendance in roster
  const updateAttendance = (classId, studentId, status) => {
    setStudentsRoster((prev) => {
      const classList = prev[classId] || [];
      const updated = classList.map((s) => (s.id === studentId ? { ...s, status } : s));
      return { ...prev, [classId]: updated };
    });
  };

  const bulkUpdateAttendance = (classId, status) => {
    setStudentsRoster((prev) => {
      const classList = prev[classId] || [];
      const updated = classList.map((s) => ({ ...s, status }));
      return { ...prev, [classId]: updated };
    });
  };

  return {
    profile,
    timetable,
    studentsRoster,
    leaves,
    notifications,
    loading,
    submitLeaveRequest,
    updateAttendance,
    bulkUpdateAttendance,
    setLeaves,
    setNotifications,
  };
}
