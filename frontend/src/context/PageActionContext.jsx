// src/context/PageActionContext.tsx

import { createContext, useState, useContext, ReactNode, useCallback, useRef } from 'react';


const PageActionContext = createContext(undefined);

export const PageActionProvider = ({ children }) => {
  const [isSaving, setIsSaving] = useState(false);
  // Use a ref to hold the function, preventing re-renders when it's set
  const saveActionRef = useRef(null);

  const setSaveAction = useCallback((action) => {
    saveActionRef.current = action;
  }, []);

  const executeSaveAction = async () => {
    if (saveActionRef.current) {
      setIsSaving(true);
      try {
        await saveActionRef.current();
      } catch (error) {
        // The page's own error handling will manage the UI
        console.error("Save action failed:", error);
      } finally {
        setIsSaving(false);
      }
    }
  };

  const value = { isSaving, executeSaveAction, setSaveAction };

  return (
    <PageActionContext.Provider value={value}>
      {children}
    </PageActionContext.Provider>
  );
};

export const usePageAction = () => {
  const context = useContext(PageActionContext);
  if (context === undefined) {
    throw new Error('usePageAction must be used within a PageActionProvider');
  }
  return context;
};
