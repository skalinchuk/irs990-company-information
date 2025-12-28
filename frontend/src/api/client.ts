import axios from 'axios';
import type { CompanyDetail, CompanyListResponse, CompanyQueryParams } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add response interceptor for error handling
apiClient.interceptors.response.use(
  response => response,
  error => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

export const companiesApi = {
  /**
   * Get paginated list of companies with optional search and sorting
   */
  getCompanies: async (params: CompanyQueryParams = {}): Promise<CompanyListResponse> => {
    const response = await apiClient.get<CompanyListResponse>('/companies', {
      params: {
        page: params.page ?? 1,
        per_page: params.per_page ?? 20,
        search: params.search || undefined,
        sort_by: params.sort_by || 'name',
        sort_order: params.sort_order || 'asc',
      },
    });
    return response.data;
  },

  /**
   * Get detailed information for a specific company
   */
  getCompanyById: async (id: number): Promise<CompanyDetail> => {
    const response = await apiClient.get<CompanyDetail>(`/companies/${id}`);
    return response.data;
  },
};

export default apiClient;
