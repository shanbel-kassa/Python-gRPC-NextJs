// src/services/api/axiosInstance.ts
import axios from 'axios';

const axiosInstance = axios.create({
  baseURL: 'http://127.0.0.1:8002/api/', 
});

// Request interceptor: attach token if exists
axiosInstance.interceptors.request.use(
  async (config) => {
    const token = await localStorage.getItem('auth_token');
    console.log("Token:", token);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor: handle errors
axiosInstance.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      return Promise.reject(new Error('Unauthorized'));
    } else if (error.message === 'Network Error') {
      console.log('Network error occurred');
    }

    return Promise.reject(error);
  }
);

export default axiosInstance;
