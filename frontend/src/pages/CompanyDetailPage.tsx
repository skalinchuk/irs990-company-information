import { useParams, Link } from 'react-router-dom';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import { useCompany } from '../hooks/useCompanies';
import Loading from '../components/Loading';
import ErrorDisplay from '../components/ErrorDisplay';
import DeltaCell from '../components/DeltaCell';
import { formatCurrency, formatEIN, getDeltaDisplay } from '../utils/format';

// Chart colors
const CHART_COLORS = [
  '#3b82f6',
  '#10b981',
  '#f59e0b',
  '#ef4444',
  '#8b5cf6',
  '#06b6d4',
  '#ec4899',
  '#84cc16',
  '#f97316',
  '#6366f1',
];

export default function CompanyDetailPage() {
  const { id } = useParams<{ id: string }>();
  const companyId = id ? parseInt(id, 10) : undefined;

  const { data: company, isLoading, isError, error, refetch } = useCompany(companyId);

  if (isLoading) {
    return <Loading size="lg" text="Loading company details..." />;
  }

  if (isError || !company) {
    return (
      <ErrorDisplay
        title="Company not found"
        message={error instanceof Error ? error.message : 'Failed to load company details'}
        onRetry={() => refetch()}
      />
    );
  }

  // Prepare expense chart data
  const expenseChartData = company.expense_categories
    .filter(ec => ec.amount > 0)
    .sort((a, b) => b.amount - a.amount)
    .slice(0, 10)
    .map((ec, index) => ({
      name: ec.category_name,
      amount: ec.amount,
      color: CHART_COLORS[index % CHART_COLORS.length],
    }));

  const revenueDisplay = getDeltaDisplay(company.revenue, true);
  const expensesDisplay = getDeltaDisplay(company.expenses, true);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Back Navigation */}
      <Link
        to="/"
        className="inline-flex items-center gap-2 text-surface-400 hover:text-surface-200 transition-colors"
      >
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
        </svg>
        Back to companies
      </Link>

      {/* Company Header */}
      <div className="card">
        <div className="card-body">
          <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-display font-bold text-surface-100">{company.name}</h1>
              <p className="text-surface-400 mt-1">EIN: {formatEIN(company.ein)}</p>
              {company.website && (
                <a
                  href={company.website}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-primary-400 hover:text-primary-300 mt-2"
                >
                  {company.website.replace(/^https?:\/\//, '')}
                  <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
                    />
                  </svg>
                </a>
              )}
            </div>

            <div className="flex gap-2">
              {/* Financial Status Badge */}
              <span
                className={`badge ${
                  company.financial_status === 'Profitable'
                    ? 'badge-success'
                    : company.financial_status === 'Scaling'
                      ? 'badge-warning'
                      : 'badge-neutral'
                }`}
              >
                {company.financial_status}
              </span>

              {/* Staffing Signal Badge */}
              <span
                className={`badge ${
                  company.staffing_signal === 'Growing'
                    ? 'badge-success'
                    : company.staffing_signal === 'Shrinking'
                      ? 'badge-danger'
                      : 'badge-neutral'
                }`}
              >
                Staff {company.staffing_signal}
              </span>
            </div>
          </div>

          {/* Mission */}
          {company.mission && (
            <div className="mt-4 pt-4 border-t border-surface-700">
              <h3 className="text-sm font-semibold text-surface-400 uppercase tracking-wider mb-2">
                Mission
              </h3>
              <p className="text-surface-200">{company.mission}</p>
            </div>
          )}
        </div>
      </div>

      {/* Financial Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card">
          <div className="card-body">
            <h3 className="text-sm font-semibold text-surface-400 uppercase tracking-wider mb-2">
              Total Revenue
            </h3>
            <DeltaCell delta={company.revenue} isCurrency />
          </div>
        </div>

        <div className="card">
          <div className="card-body">
            <h3 className="text-sm font-semibold text-surface-400 uppercase tracking-wider mb-2">
              Total Expenses
            </h3>
            <DeltaCell delta={company.expenses} isCurrency />
          </div>
        </div>

        <div className="card">
          <div className="card-body">
            <h3 className="text-sm font-semibold text-surface-400 uppercase tracking-wider mb-2">
              Total Assets
            </h3>
            <DeltaCell delta={company.assets} isCurrency />
          </div>
        </div>

        <div className="card">
          <div className="card-body">
            <h3 className="text-sm font-semibold text-surface-400 uppercase tracking-wider mb-2">
              Employees
            </h3>
            <DeltaCell delta={company.employees} />
          </div>
        </div>
      </div>

      {/* Revenue vs Expense Summary */}
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-display font-semibold text-surface-100">
            Revenue vs. Expense Analysis
          </h2>
        </div>
        <div className="card-body">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-4 bg-surface-700/30 rounded-lg">
              <h4 className="text-sm text-surface-400 mb-1">Net Position</h4>
              <p
                className={`text-2xl font-bold ${
                  company.revenue.current_value > company.expenses.current_value
                    ? 'text-success-500'
                    : 'text-danger-500'
                }`}
              >
                {formatCurrency(company.revenue.current_value - company.expenses.current_value)}
              </p>
            </div>

            <div className="p-4 bg-surface-700/30 rounded-lg">
              <h4 className="text-sm text-surface-400 mb-1">Revenue Growth</h4>
              <p className={`text-2xl font-bold ${revenueDisplay.className}`}>
                {revenueDisplay.percentageFormatted}
              </p>
            </div>

            <div className="p-4 bg-surface-700/30 rounded-lg">
              <h4 className="text-sm text-surface-400 mb-1">Expense Growth</h4>
              <p className={`text-2xl font-bold ${expensesDisplay.className}`}>
                {expensesDisplay.percentageFormatted}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Key Personnel */}
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-display font-semibold text-surface-100">Key Personnel</h2>
          </div>
          <div className="card-body p-0">
            {company.key_personnel.length > 0 ? (
              <div className="divide-y divide-surface-700">
                {company.key_personnel.slice(0, 10).map(person => (
                  <div
                    key={person.id}
                    className="px-6 py-3 hover:bg-surface-700/30 transition-colors"
                  >
                    <div className="flex justify-between items-start">
                      <div>
                        <p className="font-medium text-surface-100">{person.full_name}</p>
                        <p className="text-sm text-surface-400">{person.title}</p>
                      </div>
                      {person.compensation && (
                        <span className="text-sm text-surface-300">
                          {formatCurrency(person.compensation)}
                        </span>
                      )}
                    </div>
                    {person.hours_per_week && (
                      <p className="text-xs text-surface-500 mt-1">
                        {person.hours_per_week} hrs/week
                      </p>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="px-6 py-8 text-center text-surface-400">
                No key personnel data available
              </div>
            )}
          </div>
        </div>

        {/* Expenses by Category - Table */}
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-display font-semibold text-surface-100">
              Expenses by Category
            </h2>
          </div>
          <div className="card-body p-0">
            {company.expense_categories.length > 0 ? (
              <div className="divide-y divide-surface-700">
                {company.expense_categories
                  .filter(ec => ec.amount > 0)
                  .sort((a, b) => b.amount - a.amount)
                  .slice(0, 10)
                  .map((category, index) => (
                    <div
                      key={category.id}
                      className="px-6 py-3 flex justify-between items-center hover:bg-surface-700/30 transition-colors"
                    >
                      <div className="flex items-center gap-3">
                        <div
                          className="w-3 h-3 rounded-full"
                          style={{ backgroundColor: CHART_COLORS[index % CHART_COLORS.length] }}
                        />
                        <span className="text-surface-200">{category.category_name}</span>
                      </div>
                      <span className="font-medium text-surface-100">
                        {formatCurrency(category.amount)}
                      </span>
                    </div>
                  ))}
              </div>
            ) : (
              <div className="px-6 py-8 text-center text-surface-400">
                No expense breakdown available
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Expense Bar Chart */}
      {expenseChartData.length > 0 && (
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-display font-semibold text-surface-100">
              Expense Distribution Chart
            </h2>
          </div>
          <div className="card-body">
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={expenseChartData}
                  layout="vertical"
                  margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis
                    type="number"
                    tickFormatter={value => formatCurrency(value)}
                    stroke="#9ca3af"
                    fontSize={12}
                  />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={150}
                    stroke="#9ca3af"
                    fontSize={12}
                    tick={{ fill: '#9ca3af' }}
                  />
                  <Tooltip
                    formatter={(value: number) => [formatCurrency(value), 'Amount']}
                    contentStyle={{
                      backgroundColor: '#1f2937',
                      border: '1px solid #374151',
                      borderRadius: '0.5rem',
                    }}
                    labelStyle={{ color: '#f9fafb' }}
                  />
                  <Bar dataKey="amount" radius={[0, 4, 4, 0]}>
                    {expenseChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
