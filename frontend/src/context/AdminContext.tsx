import { createContext, useContext, useState, useCallback, useEffect, ReactNode } from 'react';
import { setApiKey, clearApiKey, validateApiKey } from '../api/adminClient';

interface AdminContextType {
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (apiKey: string) => Promise<boolean>;
  logout: () => void;
}

const AdminContext = createContext<AdminContextType | undefined>(undefined);

const API_KEY_STORAGE_KEY = 'irs990_admin_api_key';

export function AdminProvider({ children }: { children: ReactNode }) {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  // Check for stored API key on mount
  useEffect(() => {
    const storedKey = sessionStorage.getItem(API_KEY_STORAGE_KEY);
    if (storedKey) {
      validateApiKey(storedKey)
        .then(valid => {
          if (valid) {
            setApiKey(storedKey);
            setIsAuthenticated(true);
          } else {
            sessionStorage.removeItem(API_KEY_STORAGE_KEY);
          }
        })
        .catch(() => {
          sessionStorage.removeItem(API_KEY_STORAGE_KEY);
        })
        .finally(() => {
          setIsLoading(false);
        });
    } else {
      setIsLoading(false);
    }
  }, []);

  const login = useCallback(async (apiKey: string): Promise<boolean> => {
    try {
      const valid = await validateApiKey(apiKey);
      if (valid) {
        setApiKey(apiKey);
        sessionStorage.setItem(API_KEY_STORAGE_KEY, apiKey);
        setIsAuthenticated(true);
        return true;
      }
      return false;
    } catch {
      return false;
    }
  }, []);

  const logout = useCallback(() => {
    clearApiKey();
    sessionStorage.removeItem(API_KEY_STORAGE_KEY);
    setIsAuthenticated(false);
  }, []);

  return (
    <AdminContext.Provider value={{ isAuthenticated, isLoading, login, logout }}>
      {children}
    </AdminContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAdmin() {
  const context = useContext(AdminContext);
  if (context === undefined) {
    throw new Error('useAdmin must be used within an AdminProvider');
  }
  return context;
}
