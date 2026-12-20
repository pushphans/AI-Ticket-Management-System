import { Component, type ErrorInfo, type ReactNode } from "react";
import { Button } from "@/components/ui/button";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  message: string;
}

/** Last-resort UI guard: any render crash shows a friendly screen, not a blank page. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // In a real deployment this would report to an error tracker.
    console.error("ErrorBoundary caught:", error, info.componentStack);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center gap-4 p-4 text-center">
          <h1 className="text-xl font-semibold">Something went wrong</h1>
          <p className="max-w-md text-sm text-muted-foreground">
            An unexpected error occurred while rendering this page. Your data is safe — try
            reloading. If the problem persists, sign out and back in.
          </p>
          <div className="flex gap-2">
            <Button onClick={() => window.location.reload()}>Reload page</Button>
            <Button
              variant="outline"
              onClick={() => {
                localStorage.removeItem("tms_access_token");
                localStorage.removeItem("tms_refresh_token");
                window.location.href = "/login";
              }}
            >
              Sign out
            </Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}