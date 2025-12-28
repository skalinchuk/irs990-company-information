import { useState, useCallback } from 'react';
import { useCompanies } from '../hooks/useCompanies';
import CompaniesTable from '../components/CompaniesTable';
import SearchInput from '../components/SearchInput';
import Pagination from '../components/Pagination';
import Loading from '../components/Loading';
import ErrorDisplay from '../components/ErrorDisplay';
import type { SortColumn, SortOrder } from '../types';

export default function CompaniesPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState<SortColumn>('name');
  const [sortOrder, setSortOrder] = useState<SortOrder>('asc');

  const { data, isLoading, isFetching, isError, error, refetch } = useCompanies({
    page,
    per_page: 20,
    search: search || undefined,
    sort_by: sortBy,
    sort_order: sortOrder,
  });

  const handleSearch = useCallback((value: string) => {
    setSearch(value);
    setPage(1); // Reset to first page on search
  }, []);

  const handleSort = useCallback(
    (column: SortColumn) => {
      if (sortBy === column) {
        // Toggle order if same column
        setSortOrder(prev => (prev === 'asc' ? 'desc' : 'asc'));
      } else {
        // New column, default to ascending
        setSortBy(column);
        setSortOrder('asc');
      }
      setPage(1); // Reset to first page on sort
    },
    [sortBy]
  );

  const handlePageChange = useCallback((newPage: number) => {
    setPage(newPage);
    // Scroll to top smoothly
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, []);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-display font-bold text-surface-100">
            Non-Profit Organizations
          </h1>
          <p className="text-surface-400 mt-1">
            Browse and analyze IRS Form 990 filings from non-profit companies
          </p>
        </div>

        <div className="w-full sm:w-72">
          <SearchInput value={search} onChange={handleSearch} placeholder="Search by name..." />
        </div>
      </div>

      {/* Stats Bar */}
      {data && (
        <div className="flex items-center gap-6 text-sm">
          <div className="flex items-center gap-2">
            <span className="text-surface-400">Total:</span>
            <span className="font-medium text-surface-200">{data.meta.total_items} companies</span>
          </div>
          {search && (
            <div className="flex items-center gap-2">
              <span className="text-surface-400">Filtered by:</span>
              <span className="badge badge-neutral">{search}</span>
            </div>
          )}
          <div className="flex items-center gap-2">
            <span className="text-surface-400">Sorted by:</span>
            <span className="badge badge-neutral">
              {sortBy} ({sortOrder})
            </span>
          </div>
        </div>
      )}

      {/* Content */}
      {isLoading ? (
        <Loading text="Loading companies..." />
      ) : isError ? (
        <ErrorDisplay
          title="Failed to load companies"
          message={error instanceof Error ? error.message : 'An unexpected error occurred'}
          onRetry={() => refetch()}
        />
      ) : data ? (
        <>
          <CompaniesTable
            companies={data.items}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSort={handleSort}
            isLoading={isFetching}
          />
          <Pagination meta={data.meta} onPageChange={handlePageChange} />
        </>
      ) : null}
    </div>
  );
}
