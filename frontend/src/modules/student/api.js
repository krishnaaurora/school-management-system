import apiClient from '../../services/apiClient';

export const studentApi = {
  getProfile: async () => {
    try {
      const res = await apiClient.get('/students/profile');
      return res.data || null;
    } catch {
      return null;
    }
  },

  getTimetable: async () => {
    try {
      const res = await apiClient.get('/students/timetable');
      return res.data || {};
    } catch {
      return {};
    }
  },

  getAttendance: async () => {
    try {
      const res = await apiClient.get('/students/attendance');
      return res.data || { overall: 0, subjects: [], monthly: [] };
    } catch {
      return { overall: 0, subjects: [], monthly: [] };
    }
  },

  getExams: async () => {
    try {
      const res = await apiClient.get('/students/exams');
      return res.data || [];
    } catch {
      return [];
    }
  },

  getAnnouncements: async () => {
    try {
      const res = await apiClient.get('/students/announcements');
      return res.data || [];
    } catch {
      return [];
    }
  },

  getNotifications: async () => {
    try {
      const res = await apiClient.get('/students/notifications');
      return res.data || [];
    } catch {
      return [];
    }
  },
};
