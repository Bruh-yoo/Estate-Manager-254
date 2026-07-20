'use client';

import React, { Component, ErrorInfo, ReactNode } from 'react';

interface ErrorBoundaryProps {
  children: ReactNode;
  /** Optional custom fallback UI. Receives error + reset fn. */
  fallback?: (error: Error, reset: () => void) => ReactNode;
  /** Called whenever an error is caught — use for logging/reporting */
  onError?: (error: Error, info: ErrorInfo) => void;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  retryCount: number;
}

const MAX_RETRIES = 3;

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null, retryCount: 0 };
  }

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // ✅ IMPROVED: Log both error and component stack
    console.error('[ErrorBoundary] Caught error:', {
      message: error.message,
      stack: error.stack,
      componentStack: info.componentStack,
    });
    
    // Call optional error reporter (Sentry, LogRocket, etc.)
    this.props.onError?.(error, info);
  }

  handleReset = () => {
    this.setState((prev) => ({
      hasError: false,
      error: null,
      retryCount: prev.retryCount + 1,
    }));
  };

  render() {
    const { hasError, error, retryCount } = this.state;
    const { children, fallback } = this.props;

    if (hasError && error) {
      // Use custom fallback if provided
      if (fallback) {
        return <>{fallback(error, this.handleReset)}</>;
      }

      // Default fallback UI
      return (
        <DefaultErrorFallback
          error={error}
          retryCount={retryCount}
          maxRetries={MAX_RETRIES}
          onReset={this.handleReset}
        />
      );
    }

    return children;
  }
}

/* ------------------------------------------------------------------ */
/* Default fallback UI                                                  */
/* ------------------------------------------------------------------ */

interface DefaultErrorFallbackProps {
  error: Error;
  retryCount: number;
  maxRetries: number;
  onReset: () => void;
}

function DefaultErrorFallback({
  error,
  retryCount,
  maxRetries,
  onReset,
}: DefaultErrorFallbackProps) {
  const canRetry = retryCount < maxRetries;

  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center min-h-[320px] p-8 text-center"
    >
      {/* Icon */}
      <div className="w-16 h-16 rounded-2xl bg-danger/10 flex items-center justify-center mb-5">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 24 24"
          fill="currentColor"
          className="w-8 h-8 text-danger"
          aria-hidden="true"
        >
          <path
            fillRule="evenodd"
            d="M9.401 3.003c1.155-2 4.043-2 5.197 0l7.355 12.748c1.154 2-.29 4.5-2.599 4.5H4.645c-2.309 0-3.752-2.5-2.598-4.5L9.4 3.003zM12 8.25a.75.75 0 01.75.75v3.75a.75.75 0 01-1.5 0V9a.75.75 0 01.75-.75zm0 8.25a.75.75 0 100-1.5.75.75 0 000 1.5z"
            clipRule="evenodd"
          />
        </svg>
      </div>

      <p className="text-xs font-semibold tracking-widest uppercase text-danger mb-2">
        Component Error
      </p>

      <h2 className="text-lg font-bold text-foreground mb-2">
        Something went wrong
      </h2>

      <p className="text-sm text-muted-foreground mb-1 max-w-sm leading-relaxed">
        {error.message || 'An unexpected error occurred in this section.'}
      </p>

      {retryCount > 0 && (
        <p className="text-xs text-muted-foreground/60 mb-4">
          Retry attempt {retryCount} of {maxRetries}
        </p>
      )}

      {!retryCount && <div className="mb-4" />}

      <div className="flex gap-3">
        {canRetry ? (
          <button
            onClick={onReset}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold bg-primary text-white hover:bg-primary/90 transition-colors"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="currentColor"
              className="w-4 h-4"
              aria-hidden="true"
            >
              <path
                fillRule="evenodd"
                d="M4.755 10.059a7.5 7.5 0 0112.548-3.364l1.903 1.927H16.5a.75.75 0 000 1.5h4.5a.75.75 0 00.75-.75v-4.5a.75.75 0 00-1.5 0v2.43l-1.95-1.974a9 9 0 00-15.083 4.028.75.75 0 001.45.384zm15.44 3.882a.75.75 0 00-1.45-.384 7.5 7.5 0 01-12.548 3.364l-1.902-1.927H6a.75.75 0 000-1.5H1.5a.75.75 0 00-.75.75v4.5a.75.75 0 001.5 0v-2.43l1.95 1.974a9 9 0 0015.083-4.028z"
                clipRule="evenodd"
              />
            </svg>
            Try Again
          </button>
        ) : (
          <button
            onClick={() => window.location.reload()}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold bg-primary text-white hover:bg-primary/90 transition-colors"
          >
            Reload Page
          </button>
        )}

        <button
          onClick={() => (window.location.href = '/estate-manager-dashboard')}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold bg-secondary text-primary hover:bg-secondary/80 transition-colors"
        >
          Go to Dashboard
        </button>
      </div>
    </div>
  );
}

export default ErrorBoundary;
