import { useState, FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAdmin } from '../context/AdminContext';

export default function AdminLoginPage() {
  const [apiKey, setApiKey] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const { login } = useAdmin();
  const navigate = useNavigate();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      const success = await login(apiKey);
      if (success) {
        navigate('/admin');
      } else {
        setError('Invalid API key');
      }
    } catch {
      setError('Failed to authenticate. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-[60vh] flex items-center justify-center">
      <div className="card w-full max-w-md animate-fade-in">
        <div className="card-header">
          <h1 className="text-xl font-display font-bold text-surface-100 text-center">
            Data Admin Access
          </h1>
          <p className="text-surface-400 text-center mt-2 text-sm">
            Enter your API key to access the admin panel
          </p>
        </div>
        <div className="card-body">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="apiKey" className="block text-sm font-medium text-surface-300 mb-2">
                API Key
              </label>
              <input
                id="apiKey"
                type="password"
                value={apiKey}
                onChange={e => setApiKey(e.target.value)}
                placeholder="Enter your API key"
                className="input"
                required
                disabled={isLoading}
              />
            </div>

            {error && (
              <div className="p-3 rounded-md bg-danger-500/20 text-danger-500 text-sm">{error}</div>
            )}

            <button
              type="submit"
              disabled={isLoading || !apiKey}
              className="btn btn-primary w-full flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <>
                  <div className="spinner w-4 h-4" />
                  Authenticating...
                </>
              ) : (
                'Access Admin Panel'
              )}
            </button>
          </form>

          <div className="mt-6 pt-6 border-t border-surface-700">
            <p className="text-xs text-surface-500 text-center">
              The API key is stored in your session and will be cleared when you close the browser.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
