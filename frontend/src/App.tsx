import { useCallback, useEffect, useState } from "react";

import { ApiError, getProfile, hasToken, logout, type User } from "./api";
import { AuthForm } from "./AuthForm";
import { DataBrowser } from "./DataBrowser";
import { formatDate } from "./format";

type State =
  | { status: "loading" }
  | { status: "signed-out"; notice?: string }
  | { status: "failed"; message: string }
  | { status: "signed-in"; user: User };

export function App() {
  const [state, setState] = useState<State>({ status: "loading" });

  const restore = useCallback(async () => {
    if (!hasToken()) return setState({ status: "signed-out" });
    setState({ status: "loading" });
    try {
      setState({ status: "signed-in", user: await getProfile() });
    } catch (error) {
      const message = (error as Error).message;
      const ended = error instanceof ApiError && error.status === 401;
      setState(ended ? { status: "signed-out", notice: message } : { status: "failed", message });
    }
  }, []);

  useEffect(() => void restore(), [restore]);

  const endSession = useCallback(
    (notice: string) => setState({ status: "signed-out", notice }),
    [],
  );

  async function signOut() {
    setState({ status: "signed-out" });
    // This browser has already dropped its token, so a failure here only
    // leaves the server-side session to expire on its own.
    await logout().catch(() => undefined);
  }

  if (state.status === "loading") return <p className="splash">Loading…</p>;
  if (state.status === "failed") {
    return (
      <div className="splash">
        <p role="alert">{state.message}</p>
        <button onClick={() => void restore()}>Try again</button>
      </div>
    );
  }
  if (state.status === "signed-out") {
    return (
      <AuthForm
        notice={state.notice}
        onSignedIn={(user) => setState({ status: "signed-in", user })}
      />
    );
  }

  const { user } = state;
  return (
    <>
      <header>
        <strong>Clean Architecture Console</strong>
        <button className="secondary" onClick={() => void signOut()}>
          Sign out
        </button>
      </header>
      <main>
        <section>
          <h1>{`${user.first_name} ${user.last_name}`.trim() || user.email}</h1>
          <dl>
            <div>
              <dt>Email</dt>
              <dd>{user.email}</dd>
            </div>
            <div>
              <dt>User ID</dt>
              <dd>{user.id}</dd>
            </div>
            <div>
              <dt>Member since</dt>
              <dd>{formatDate(user.created_at)}</dd>
            </div>
          </dl>
        </section>
        <DataBrowser onSessionEnded={endSession} />
      </main>
    </>
  );
}
