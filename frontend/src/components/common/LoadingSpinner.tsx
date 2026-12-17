import React from 'react';
import { Loader2 } from 'lucide-react';

interface LoadingSpinnerProps {
  message?: string;
  className?: string;
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  message = 'Calculating risk vectors & network topology...',
  className = '',
}) => {
  return (
    <div className={`flex flex-col items-center justify-center p-12 text-slate-500 ${className}`}>
      <Loader2 className="w-6 h-6 text-slate-700 animate-spin mb-3" />
      <p className="text-xs num-mono uppercase tracking-wider text-slate-600">{message}</p>
    </div>
  );
};
