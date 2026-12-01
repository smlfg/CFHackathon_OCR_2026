import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
  title?: string;
}

interface State {
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error(`[ErrorBoundary:${this.props.title || "View"}]`, error, info.componentStack);
  }

  render() {
    if (this.state.error) {
      return (
        <div className="bg-[#0f141c] border border-rose-500/40 rounded-lg p-6 space-y-3">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-sm font-semibold text-rose-300">
              {this.props.title ? `${this.props.title} encountered a rendering error` : "View encountered a rendering error"}
            </h2>
            <button
              type="button"
              onClick={() => this.setState({ error: null })}
              className="px-3 py-1 rounded text-xs mono bg-rose-500/15 text-rose-200 border border-rose-500/40 hover:bg-rose-500/25 transition"
            >
              Retry
            </button>
          </div>
          <pre className="text-xs mono text-slate-300 bg-[#090c10] border border-[#1f2937] rounded p-3 overflow-x-auto whitespace-pre-wrap">
            {this.state.error.message || String(this.state.error)}
          </pre>
        </div>
      );
    }
    return this.props.children;
  }
}
