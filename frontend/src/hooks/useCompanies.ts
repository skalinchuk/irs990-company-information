import { useQuery, keepPreviousData } from '@tanstack/react-query';
import { companiesApi } from '../api/client';
import type { CompanyQueryParams } from '../types';

/**
 * Hook for fetching paginated companies with search and sorting
 */
export function useCompanies(params: CompanyQueryParams = {}) {
  return useQuery({
    queryKey: ['companies', params],
    queryFn: () => companiesApi.getCompanies(params),
    placeholderData: keepPreviousData,
    staleTime: 30 * 1000, // 30 seconds
  });
}

/**
 * Hook for fetching a single company by ID
 */
export function useCompany(id: number | undefined) {
  return useQuery({
    queryKey: ['company', id],
    queryFn: () => companiesApi.getCompanyById(id!),
    enabled: id !== undefined,
    staleTime: 60 * 1000, // 1 minute
  });
}
