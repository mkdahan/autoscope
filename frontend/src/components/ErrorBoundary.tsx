import { Component, ErrorInfo, ReactNode } from "react";
import { AppError, fromUnknown } from "../errors";
import { ErrorCard } from "./ErrorCard";

type Props = { children: ReactNode };
type State = { error: AppError | null };

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: unknown): State {
    return { error: fromUnknown(error, "רינדור הממשק") };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    this.setState({
      error: fromUnknown(
        new Error(`${error.message}\n${info.componentStack || ""}`),
        "רינדור הממשק",
      ),
    });
  }

  render() {
    if (this.state.error) {
      return (
        <div className="app-shell">
          <ErrorCard
            error={this.state.error}
            onDismiss={() => window.location.reload()}
            dismissLabel="רענון הדף"
          />
        </div>
      );
    }
    return this.props.children;
  }
}
