import { useState, type SubmitEvent } from "react";
import { Navigate } from "react-router";

import { useLogin, useStaffMe } from "../../api/adminAuth";
import type { LoginBody } from "../../api/adminTypes";
import { TextField } from "../ui/Field";
import { Loading, MutationError } from "../ui/states";
import { DemoAccounts } from "./DemoAccounts";
import "../admin.css";
import "../ui/ui.css";

function LoginForm({ onLogin, pending }: { onLogin: (body: LoginBody) => void; pending: boolean }) {
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    onLogin({ login: login.trim(), password });
  };
  return (
    <form className="form" onSubmit={submit}>
      <TextField label="Логин" autoComplete="username" required value={login} onValue={setLogin} />
      <TextField
        label="Пароль"
        type="password"
        autoComplete="current-password"
        required
        value={password}
        onValue={setPassword}
      />
      <button type="submit" className="plate plate--primary" disabled={pending}>
        Войти
      </button>
    </form>
  );
}

export function LoginPage() {
  const me = useStaffMe();
  const login = useLogin();
  if (me.isPending) return <Loading label="Проверяем вход…" />;
  if (me.data) return <Navigate to="/admin" replace />;
  const submit = (body: LoginBody) => {
    login.mutate(body);
  };
  return (
    <main className="login">
      <div className="login__panel">
        <p className="login__brand">БарберПлюс</p>
        <h1>Вход для персонала</h1>
        <LoginForm onLogin={submit} pending={login.isPending} />
        <MutationError error={login.error} />
      </div>
      <DemoAccounts onLogin={submit} pending={login.isPending} />
    </main>
  );
}
