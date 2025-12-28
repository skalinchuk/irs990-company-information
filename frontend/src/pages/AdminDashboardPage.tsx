import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAdmin } from '../context/AdminContext';
import { useJobs, useAdminStats, useCreateJob } from '../hooks/useAdmin';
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

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleString();
}

function formatDuration(seconds: number | null): string {
  if (seconds === null) return '-';
  if (seconds < 60) return `${Math.round(seconds)}s`;
  if (seconds < 3600) return `${Math.round(seconds / 60)}m`;
  return `${Math.round(seconds / 3600)}h ${Math.round((seconds % 3600) / 60)}m`;
}

export default function AdminDashboardPage() {
  const { logout } = useAdmin();
  const navigate = useNavigate();
  const [statusFilter, setStatusFilter] = useState<JobStatus | 'all'>('all');
  const [newUrl, setNewUrl] = useState('');
  const [showAddForm, setShowAddForm] = useState(false);

  const { data: jobs, isLoading: jobsLoading, error: jobsError, refetch } = useJobs(statusFilter);
  const { data: stats } = useAdminStats();
  const createJobMutation = useCreateJob();

  const handleCreateJob = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newUrl.trim()) return;

    try {
      await createJobMutation.mutateAsync(newUrl);
      setNewUrl('');
      setShowAddForm(false);
    } catch {
      // Error is handled by mutation
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-display font-bold text-surface-100">Data Admin</h1>
          <p className="text-surface-400 mt-1">Manage IRS Form 990 dataset processing jobs</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowAddForm(true)}
            className="btn btn-primary flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 4v16m8-8H4"
              />
            </svg>
            Add Job
          </button>
          <button onClick={logout} className="btn btn-secondary">
            Logout
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="card">
            <div className="card-body py-3">
              <div className="text-2xl font-bold text-surface-100">
                {stats.jobs_by_status.pending || 0}
              </div>
              <div className="text-sm text-surface-400">Pending</div>
            </div>
          </div>
          <div className="card">
            <div className="card-body py-3">
              <div className="text-2xl font-bold text-warning-500">
                {stats.jobs_by_status.processing || 0}
              </div>
              <div className="text-sm text-surface-400">Processing</div>
            </div>
          </div>
          <div className="card">
            <div className="card-body py-3">
              <div className="text-2xl font-bold text-success-500">
                {stats.jobs_by_status.completed || 0}
              </div>
              <div className="text-sm text-surface-400">Completed</div>
            </div>
          </div>
          <div className="card">
            <div className="card-body py-3">
              <div className="text-2xl font-bold text-danger-500">
                {stats.jobs_by_status.failed || 0}
              </div>
              <div className="text-sm text-surface-400">Failed</div>
            </div>
          </div>
        </div>
      )}

      {/* Add Job Form Modal */}
      {showAddForm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="card w-full max-w-lg mx-4 animate-slide-up">
            <div className="card-header flex items-center justify-between">
              <h2 className="text-lg font-display font-semibold text-surface-100">
                Add New Processing Job
              </h2>
              <button
                onClick={() => setShowAddForm(false)}
                className="text-surface-400 hover:text-surface-200"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </div>
            <form onSubmit={handleCreateJob} className="card-body space-y-4">
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-2">
                  IRS ZIP File URL
                </label>
                <input
                  type="url"
                  value={newUrl}
                  onChange={e => setNewUrl(e.target.value)}
                  placeholder="https://apps.irs.gov/pub/epostcard/990/xml/2024/..."
                  className="input"
                  required
                />
                <p className="text-xs text-surface-500 mt-2">
                  Enter the full URL to an IRS Form 990 ZIP file from the{' '}
                  <a
                    href="https://www.irs.gov/charities-non-profits/form-990-series-downloads"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-primary-400 hover:text-primary-300"
                  >
                    IRS downloads page
                  </a>
                </p>
              </div>

              {createJobMutation.isError && (
                <div className="p-3 rounded-md bg-danger-500/20 text-danger-500 text-sm">
                  Failed to create job. Please check the URL and try again.
                </div>
              )}

              <div className="flex gap-3 justify-end">
                <button
                  type="button"
                  onClick={() => setShowAddForm(false)}
                  className="btn btn-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={createJobMutation.isPending || !newUrl}
                  className="btn btn-primary flex items-center gap-2"
                >
                  {createJobMutation.isPending ? (
                    <>
                      <div className="spinner w-4 h-4" />
                      Creating...
                    </>
                  ) : (
                    'Create Job'
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex gap-2 border-b border-surface-700 pb-2">
        {(['all', 'pending', 'processing', 'completed', 'failed'] as const).map(status => (
          <button
            key={status}
            onClick={() => setStatusFilter(status)}
            className={`px-4 py-2 text-sm rounded-t-md transition-colors ${
              statusFilter === status
                ? 'bg-surface-700 text-surface-100'
                : 'text-surface-400 hover:text-surface-200'
            }`}
          >
            {status === 'all' ? 'All Jobs' : STATUS_LABELS[status]}
          </button>
        ))}
      </div>

      {/* Jobs Table */}
      {jobsLoading ? (
        <Loading text="Loading jobs..." />
      ) : jobsError ? (
        <ErrorDisplay
          title="Failed to load jobs"
          message="Unable to fetch job data"
          onRetry={() => refetch()}
        />
      ) : jobs && jobs.items.length > 0 ? (
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>URL</th>
                <th>Status</th>
                <th>Progress</th>
                <th>Results</th>
                <th>Created</th>
                <th>Duration</th>
              </tr>
            </thead>
            <tbody>
              {jobs.items.map(job => (
                <tr
                  key={job.id}
                  onClick={() => navigate(`/admin/jobs/${job.id}`)}
                  className="cursor-pointer hover:bg-surface-700/50 transition-colors"
                >
                  <td>
                    <span className="text-primary-400 font-medium">#{job.id}</span>
                  </td>
                  <td className="max-w-xs">
                    <span className="truncate block" title={job.url}>
                      {job.url.split('/').pop()}
                    </span>
                  </td>
                  <td>
                    <span className={`badge ${STATUS_COLORS[job.status]}`}>
                      {STATUS_LABELS[job.status]}
                    </span>
                  </td>
                  <td>
                    {job.status === 'processing' ? (
                      <div className="flex items-center gap-2">
                        <div className="w-20 h-2 bg-surface-700 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-primary-500 transition-all"
                            style={{ width: `${job.progress_percentage}%` }}
                          />
                        </div>
                        <span className="text-xs text-surface-400">
                          {job.progress_percentage.toFixed(0)}%
                        </span>
                      </div>
                    ) : job.status === 'completed' || job.status === 'failed' ? (
                      <span className="text-surface-400">
                        {job.files_processed}/{job.files_total}
                      </span>
                    ) : (
                      <span className="text-surface-500">-</span>
                    )}
                  </td>
                  <td>
                    {job.status === 'completed' ? (
                      <span className="text-success-500">
                        +{job.companies_created} / ↻{job.companies_updated}
                      </span>
                    ) : job.status === 'failed' ? (
                      <span className="text-danger-500">{job.files_failed} errors</span>
                    ) : (
                      <span className="text-surface-500">-</span>
                    )}
                  </td>
                  <td className="text-surface-400 text-sm">{formatDate(job.created_at)}</td>
                  <td className="text-surface-400">{formatDuration(job.duration_seconds)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="card">
          <div className="card-body text-center py-12">
            <svg
              className="w-16 h-16 mx-auto text-surface-500 mb-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
              />
            </svg>
            <h3 className="text-lg font-display font-semibold text-surface-200">No jobs found</h3>
            <p className="text-surface-400 mt-1">
              Click "Add Job" to queue a new dataset for processing.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
