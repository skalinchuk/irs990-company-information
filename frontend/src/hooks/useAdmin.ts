import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/adminClient';
import type { JobStatus } from '../types';

/**
 * Hook for fetching admin statistics
 */
export function useAdminStats() {
  return useQuery({
    queryKey: ['admin', 'stats'],
    queryFn: () => adminApi.getStats(),
    staleTime: 10 * 1000, // 10 seconds
    refetchInterval: 30 * 1000, // Refresh every 30 seconds
  });
}

/**
 * Hook for fetching list of jobs
 */
export function useJobs(status?: JobStatus | 'all', limit: number = 50, offset: number = 0) {
  return useQuery({
    queryKey: ['admin', 'jobs', status, limit, offset],
    queryFn: () => adminApi.getJobs(status, limit, offset),
    staleTime: 5 * 1000, // 5 seconds
    refetchInterval: 10 * 1000, // Refresh every 10 seconds
  });
}

/**
 * Hook for fetching a single job
 */
export function useJob(jobId: number | undefined) {
  return useQuery({
    queryKey: ['admin', 'job', jobId],
    queryFn: () => adminApi.getJob(jobId!),
    enabled: jobId !== undefined,
    staleTime: 2 * 1000, // 2 seconds
    refetchInterval: 5 * 1000, // Refresh every 5 seconds for live updates
  });
}

/**
 * Hook for creating a new job
 */
export function useCreateJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (url: string) => adminApi.createJob(url),
    onSuccess: () => {
      // Invalidate jobs list to trigger refetch
      queryClient.invalidateQueries({ queryKey: ['admin', 'jobs'] });
      queryClient.invalidateQueries({ queryKey: ['admin', 'stats'] });
    },
  });
}
