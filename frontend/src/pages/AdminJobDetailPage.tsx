import { useParams, Link } from 'react-router-dom';
import { useJob } from '../hooks/useAdmin';
import Loading from '../components/Loading';
import ErrorDisplay from '../components/ErrorDisplay';
import type { JobStatus } from '../types';

const STATUS_COLORS: Record<JobStatus, string> = {
  pending: 'badge-neutral',
  processing: 'badge-warning',
  completed: 'badge-success',
  failed: 'badge-danger',
};

const STATUS_LABELS: Record<JobStatus, string> = {
  pending: 'Pending',
  processing: 'Processing',
  completed: 'Completed',
  failed: 'Failed',
};

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '-';
  return new Date(dateStr).toLocaleString();
}

function formatDuration(seconds: number | null): string {
  if (seconds === null) return '-';
  if (seconds < 60) return `${Math.round(seconds)} seconds`;
  if (seconds < 3600) return `${Math.round(seconds / 60)} minutes`;
  const hours = Math.floor(seconds / 3600);
  const mins = Math.round((seconds % 3600) / 60);
  return `${hours}h ${mins}m`;
}

export default function AdminJobDetailPage() {
  const { id } = useParams<{ id: string }>();
  const jobId = id ? parseInt(id, 10) : undefined;

  const { data: job, isLoading, isError, error, refetch } = useJob(jobId);

  if (isLoading) {
    return <Loading size="lg" text="Loading job details..." />;
  }

  if (isError || !job) {
    return (
      <ErrorDisplay
        title="Job not found"
        message={error instanceof Error ? error.message : 'Failed to load job details'}
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Back Navigation */}
      <Link
        to="/admin"
        className="inline-flex items-center gap-2 text-surface-400 hover:text-surface-200 transition-colors"
      >
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
        </svg>
        Back to jobs
      </Link>

      {/* Header */}
      <div className="card">
        <div className="card-body">
          <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
            <div>
              <div className="flex items-center gap-3">
                <h1 className="text-2xl font-display font-bold text-surface-100">Job #{job.id}</h1>
                <span className={`badge ${STATUS_COLORS[job.status]}`}>
                  {STATUS_LABELS[job.status]}
                </span>
              </div>
              <p className="text-surface-400 mt-2 break-all">{job.url}</p>
            </div>

            {job.status === 'processing' && (
              <div className="flex items-center gap-2 text-warning-500">
                <div className="spinner w-5 h-5" />
                <span>Processing...</span>
              </div>
            )}
          </div>

          {/* Progress Bar */}
          {(job.status === 'processing' || job.files_total > 0) && (
            <div className="mt-6">
              <div className="flex items-center justify-between text-sm text-surface-400 mb-2">
                <span>Progress</span>
                <span>
                  {job.files_processed + job.files_failed} / {job.files_total} files
                </span>
              </div>
              <div className="w-full h-3 bg-surface-700 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all ${
                    job.status === 'failed' ? 'bg-danger-500' : 'bg-primary-500'
                  }`}
                  style={{ width: `${job.progress_percentage}%` }}
                />
              </div>
            </div>
          )}

          {/* Result Message */}
          {job.result_message && (
            <div
              className={`mt-4 p-3 rounded-md ${
                job.status === 'completed'
                  ? 'bg-success-500/20 text-success-500'
                  : 'bg-danger-500/20 text-danger-500'
              }`}
            >
              {job.result_message}
            </div>
          )}
        </div>
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="card">
          <div className="card-body py-3">
            <div className="text-2xl font-bold text-surface-100">{job.files_total}</div>
            <div className="text-sm text-surface-400">Total Files</div>
          </div>
        </div>
        <div className="card">
          <div className="card-body py-3">
            <div className="text-2xl font-bold text-success-500">{job.files_processed}</div>
            <div className="text-sm text-surface-400">Processed</div>
          </div>
        </div>
        <div className="card">
          <div className="card-body py-3">
            <div className="text-2xl font-bold text-success-500">{job.companies_created}</div>
            <div className="text-sm text-surface-400">Companies Created</div>
          </div>
        </div>
        <div className="card">
          <div className="card-body py-3">
            <div className="text-2xl font-bold text-primary-500">{job.companies_updated}</div>
            <div className="text-sm text-surface-400">Companies Updated</div>
          </div>
        </div>
      </div>

      {/* Timestamps */}
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-display font-semibold text-surface-100">Timeline</h2>
        </div>
        <div className="card-body">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <div className="text-sm text-surface-400 mb-1">Created</div>
              <div className="text-surface-100">{formatDate(job.created_at)}</div>
            </div>
            <div>
              <div className="text-sm text-surface-400 mb-1">Started</div>
              <div className="text-surface-100">{formatDate(job.started_at)}</div>
            </div>
            <div>
              <div className="text-sm text-surface-400 mb-1">Completed</div>
              <div className="text-surface-100">{formatDate(job.completed_at)}</div>
            </div>
          </div>
          {job.duration_seconds !== null && (
            <div className="mt-4 pt-4 border-t border-surface-700">
              <div className="text-sm text-surface-400 mb-1">Duration</div>
              <div className="text-surface-100 text-lg font-medium">
                {formatDuration(job.duration_seconds)}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Celery Task Info */}
      {job.celery_task_id && (
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-display font-semibold text-surface-100">
              Technical Details
            </h2>
          </div>
          <div className="card-body">
            <div>
              <div className="text-sm text-surface-400 mb-1">Celery Task ID</div>
              <code className="text-surface-300 bg-surface-700 px-2 py-1 rounded text-sm">
                {job.celery_task_id}
              </code>
            </div>
          </div>
        </div>
      )}

      {/* Debug Logs */}
      {job.logs && job.logs.length > 0 && (
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-display font-semibold text-surface-100">
              Processing Logs ({job.logs.length})
            </h2>
          </div>
          <div className="card-body p-0">
            <div className="max-h-80 overflow-y-auto font-mono text-xs">
              <div className="divide-y divide-surface-700">
                {job.logs.map((log, idx) => (
                  <div key={idx} className="px-4 py-2 flex gap-3">
                    <span className="text-surface-500 whitespace-nowrap">
                      {new Date(log.timestamp).toLocaleTimeString()}
                    </span>
                    <span
                      className={`w-12 ${
                        log.level === 'ERROR'
                          ? 'text-danger-500'
                          : log.level === 'WARNING'
                            ? 'text-warning-500'
                            : log.level === 'DEBUG'
                              ? 'text-surface-500'
                              : 'text-primary-400'
                      }`}
                    >
                      {log.level}
                    </span>
                    <span className="text-surface-300 break-all">{log.message}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* File Errors */}
      {job.file_errors && job.file_errors.length > 0 && (
        <div className="card">
          <div className="card-header flex items-center justify-between">
            <h2 className="text-lg font-display font-semibold text-surface-100">
              File Errors ({job.file_errors.length})
            </h2>
            <span className="text-sm text-surface-400">Files that failed to process</span>
          </div>
          <div className="card-body p-0">
            <div className="max-h-96 overflow-y-auto">
              <table className="w-full text-sm">
                <thead className="bg-surface-700/50 sticky top-0">
                  <tr>
                    <th className="text-left px-4 py-2 text-surface-400 font-medium">Time</th>
                    <th className="text-left px-4 py-2 text-surface-400 font-medium">Filename</th>
                    <th className="text-left px-4 py-2 text-surface-400 font-medium">Error</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-700">
                  {job.file_errors.map((err, idx) => (
                    <tr key={idx} className="hover:bg-surface-700/30">
                      <td className="px-4 py-2 text-surface-500 whitespace-nowrap">
                        {new Date(err.timestamp).toLocaleTimeString()}
                      </td>
                      <td className="px-4 py-2 text-surface-200 font-mono text-xs">
                        {err.filename}
                      </td>
                      <td className="px-4 py-2 text-danger-500">{err.error}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Legacy Errors (for older jobs) */}
      {job.errors && job.errors.total > 0 && !job.file_errors && (
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-display font-semibold text-surface-100">
              Errors ({job.errors.total})
            </h2>
          </div>
          <div className="card-body p-0">
            <div className="max-h-80 overflow-y-auto">
              <div className="divide-y divide-surface-700">
                {job.errors.items.map((err, idx) => (
                  <div key={idx} className="px-6 py-3">
                    <div className="font-medium text-surface-200 text-sm">{err.filename}</div>
                    <div className="text-danger-500 text-sm mt-1">{err.error}</div>
                  </div>
                ))}
              </div>
            </div>
            {job.errors.total > job.errors.items.length && (
              <div className="px-6 py-3 bg-surface-700/30 text-surface-400 text-sm text-center">
                Showing {job.errors.items.length} of {job.errors.total} errors
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
