import { type FormEvent, useState } from "react";

import { login, register, type User } from "./api";

interface Props {
  notice?: string;
  onSignedIn: (user: User) => void;
}

export function AuthForm({ notice, onSignedIn }: Props) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [message, setMessage] = useState(notice);
  const [busy, setBusy] = useState(false);
  const registering = mode === "register";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (name: string) => String(form.get(name) ?? "");
    setBusy(true);
    setMessage(undefined);
    try {
      if (registering) {
        await register({
          email: value("email"),
          password: value("password"),
          first_name: value("first_name").trim(),
          last_name: value("last_name").trim(),
        });
        // From here the account exists, so a failed login must not offer to create it again.
        setMode("login");
      }
      onSignedIn(await login(value("email"), value("password")));
    } catch (error) {
      setMessage((error as Error).message);
      setBusy(false);
    }
  }

  return (
    <main className="auth">
      <form onSubmit={(event) => void submit(event)}>
        <h1>{registering ? "Create an account" : "Sign in"}</h1>
        {message && (
          <p className="error" role="alert">
            {message}
          </p>
        )}
        {registering && (
          <div className="row">
            <label>
              First name
              <input name="first_name" autoComplete="given-name" required />
            </label>
            <label>
              Last name
              <input name="last_name" autoComplete="family-name" required />
            </label>
          </div>
        )}
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            autoComplete={registering ? "new-password" : "current-password"}
            required
          />
        </label>
        <button disabled={busy}>
          {busy ? "Please wait…" : registering ? "Create account" : "Sign in"}
        </button>
        <p className="switch">
          {registering ? "Already have an account?" : "No account yet?"}{" "}
          <button
            type="button"
            className="link"
            disabled={busy}
            onClick={() => {
              setMode(registering ? "login" : "register");
              setMessage(undefined);
            }}
          >
            {registering ? "Sign in" : "Create one"}
          </button>
        </p>
      </form>
    </main>
  );
}
