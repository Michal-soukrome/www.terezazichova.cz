"use client";

import {
  createContext,
  useContext,
  useState,
  useEffect,
  ReactNode,
} from "react";
import { usePathname } from "next/navigation";

interface LoadingContextType {
  isLoading: boolean;
  startLoading: () => void;
  stopLoading: () => void;
}

const LoadingContext = createContext<LoadingContextType | undefined>(undefined);

export const useLoading = () => {
  const context = useContext(LoadingContext);
  if (!context) {
    throw new Error("useLoading must be used within a LoadingProvider");
  }
  return context;
};

interface LoadingProviderProps {
  children: ReactNode;
}

export const LoadingProvider = ({ children }: LoadingProviderProps) => {
  // Loading is tied to the path it started on, so it ends automatically when
  // the route changes (no state reset inside an effect).
  const [loadingPath, setLoadingPath] = useState<string | null>(null);
  const pathname = usePathname();
  const isLoading = loadingPath === pathname;

  // Auto-stop loading if it takes too long (failsafe)
  useEffect(() => {
    if (isLoading) {
      const timeout = setTimeout(() => {
        setLoadingPath(null);
      }, 5000);

      return () => clearTimeout(timeout);
    }
  }, [isLoading]);
  const startLoading = () => {
    setLoadingPath(pathname);
  };

  const stopLoading = () => {
    setLoadingPath(null);
  };

  return (
    <LoadingContext.Provider
      value={{
        isLoading,
        startLoading,
        stopLoading,
      }}
    >
      {children}
    </LoadingContext.Provider>
  );
};
