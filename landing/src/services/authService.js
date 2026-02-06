import api from './api';

export const authService = {
    login: async (username, password) => {
        try {
            const response = await api.post('/auth/login', { username, password });
            return response.data;
        } catch (error) {
            throw error.response?.data?.detail || 'Login failed';
        }
    },

    fetchLoginContent: async () => {
        try {
            const response = await api.get('/content/login');
            return response.data;
        } catch (error) {
            console.error('Failed to fetch login content', error);
            return [];
        }
    },

    // Setup initial data if needed (admin/content)
    setup: async () => {
        try {
            await api.post('/auth/setup');
        } catch (error) {
            console.error('Setup failed', error);
        }
    }
};
