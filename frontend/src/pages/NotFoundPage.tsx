import { Link } from 'react-router-dom';

export default function NotFoundPage() {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center animate-fade-in">
      <div className="text-8xl font-display font-bold text-surface-700">404</div>
      <h1 className="text-2xl font-display font-semibold text-surface-200 mt-4">Page Not Found</h1>
      <p className="text-surface-400 mt-2 max-w-md">
        The page you're looking for doesn't exist or has been moved.
      </p>
      <Link to="/" className="btn btn-primary mt-6">
        Back to Home
      </Link>
    </div>
  );
}
