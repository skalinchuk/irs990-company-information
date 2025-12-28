import { useNavigate } from 'react-router-dom';
import type { CompanyListItem, SortColumn, SortOrder } from '../types';
import DeltaCell from './DeltaCell';
import { truncateText } from '../utils/format';

interface CompaniesTableProps {
  companies: CompanyListItem[];
  sortBy: SortColumn;
  sortOrder: SortOrder;
  onSort: (column: SortColumn) => void;
  isLoading?: boolean;
}

export default function CompaniesTable({
  companies,
  sortBy,
  sortOrder,
  onSort,
  isLoading = false,
}: CompaniesTableProps) {
  const navigate = useNavigate();

  const columns: { key: SortColumn; label: string; sortable: boolean }[] = [
    { key: 'name', label: 'Company', sortable: true },
    { key: 'revenue', label: 'Revenue', sortable: true },
    { key: 'expenses', label: 'Expenses', sortable: true },
    { key: 'assets', label: 'Assets', sortable: true },
    { key: 'employees', label: 'Employees', sortable: true },
  ];

  const getSortIcon = (column: SortColumn) => {
    if (sortBy !== column) {
      return (
        <svg className="w-4 h-4 opacity-30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4"
          />
        </svg>
      );
    }

    if (sortOrder === 'asc') {
      return (
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
        </svg>
      );
    }

    return (
      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
      </svg>
    );
  };

  if (companies.length === 0) {
    return (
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
              d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"
            />
          </svg>
          <h3 className="text-lg font-display font-semibold text-surface-200">
            No companies found
          </h3>
          <p className="text-surface-400 mt-1">
            Try adjusting your search criteria or import a dataset first.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="table-container relative">
      {/* Loading overlay */}
      {isLoading && (
        <div className="absolute inset-0 bg-surface-900/60 backdrop-blur-sm z-10 flex items-center justify-center rounded-lg">
          <div className="flex items-center gap-3 bg-surface-800 px-5 py-3 rounded-lg shadow-lg border border-surface-700">
            <div className="spinner w-5 h-5" />
            <span className="text-surface-200 text-sm font-medium">Loading...</span>
          </div>
        </div>
      )}

      <table className="data-table">
        <thead>
          <tr>
            {columns.map(column => (
              <th
                key={column.key}
                onClick={() => column.sortable && onSort(column.key)}
                className={column.sortable ? 'sortable' : ''}
              >
                <div className="flex items-center gap-2">
                  {column.label}
                  {column.sortable && getSortIcon(column.key)}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {companies.map(company => (
            <tr key={company.id} onClick={() => navigate(`/companies/${company.id}`)}>
              <td className="max-w-xs">
                <div className="flex flex-col">
                  <span className="font-medium text-surface-100 truncate" title={company.name}>
                    {company.name}
                  </span>
                  {company.website && (
                    <a
                      href={company.website}
                      target="_blank"
                      rel="noopener noreferrer"
                      onClick={e => e.stopPropagation()}
                      className="text-xs text-primary-400 hover:text-primary-300 truncate"
                    >
                      {company.website.replace(/^https?:\/\//, '')}
                    </a>
                  )}
                  {company.mission && (
                    <span className="text-xs text-surface-500 line-clamp-1" title={company.mission}>
                      {truncateText(company.mission, 60)}
                    </span>
                  )}
                </div>
              </td>
              <td>
                <DeltaCell delta={company.revenue} isCurrency />
              </td>
              <td>
                <DeltaCell delta={company.expenses} isCurrency />
              </td>
              <td>
                <DeltaCell delta={company.assets} isCurrency />
              </td>
              <td>
                <DeltaCell delta={company.employees} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
