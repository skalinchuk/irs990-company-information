import axios, { AxiosError } from 'axios';
import type {
  AdminStats,
  DatasetJob,
  JobCreateResponse,
  JobListResponse,
  JobStatus,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

// Create a separate axios instance for admin endpoints
const adminClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Function to set the API key header
export const setApiKey = (apiKey: string) => {
  adminClient.defaults.headers.common['X-API-Key'] = apiKey;
};

// Function to clear the API key
export const clearApiKey = () => {
  delete adminClient.defaults.headers.common['X-API-Key'];
};

// Check if we have a valid API key by testing the admin endpoint
export const validateApiKey = async (apiKey: string): Promise<boolean> => {
  try {
    await adminClient.get('/admin/stats', {
      headers: { 'X-API-Key': apiKey },
    });
    return true;
  } catch (error) {
    if (
      error instanceof AxiosError &&
      (error.response?.status === 401 || error.response?.status === 403)
    ) {
      return false;
    }
    throw error;
  }
};

export const adminApi = {
  /**
   * Get list of dataset jobs
   */
  getJobs: async (
    status?: JobStatus | 'all',
    limit: number = 50,
    offset: number = 0
  ): Promise<JobListResponse> => {
    const response = await adminClient.get<JobListResponse>('/admin/jobs', {
      params: { status: status || 'all', limit, offset },
    });
    return response.data;
  },

  /**
   * Get a specific job by ID
   */
  getJob: async (jobId: number): Promise<DatasetJob> => {
    const response = await adminClient.get<DatasetJob>(`/admin/jobs/${jobId}`);
    return response.data;
  },

  /**
   * Create a new dataset processing job
   */
  createJob: async (url: string): Promise<JobCreateResponse> => {
    const response = await adminClient.post<JobCreateResponse>('/admin/jobs', {
      irsZipUrl: url,
    });
    return response.data;
  },

  /**
   * Get admin statistics
   */
  getStats: async (): Promise<AdminStats> => {
    const response = await adminClient.get<AdminStats>('/admin/stats');
    return response.data;
  },
};

export default adminClient;
