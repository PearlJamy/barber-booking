import { useDemoAccounts } from "../../api/adminAuth";
import type { LoginBody } from "../../api/adminTypes";
import { ROLE_LABEL } from "../lib/permissions";
import { QueryView } from "../ui/states";

interface DemoAccountsProps {
  onLogin: (body: LoginBody) => void;
  pending: boolean;
}

export function DemoAccounts({ onLogin, pending }: DemoAccountsProps) {
  const accounts = useDemoAccounts();
  return (
    <section className="login__demo" aria-labelledby="demo-title">
      <h2 id="demo-title">Демо-доступы</h2>
      <QueryView query={accounts} loading="Загружаем демо-доступы…">
        {(list) =>
          list.length === 0 ? (
            <p className="muted">Демо-режим выключен: войдите со своими данными.</p>
          ) : (
            <ul className="login__accounts">
              {list.map((account) => (
                <li key={account.login} className="login__account">
                  <p className="login__account-name">
                    {account.name}
                    {account.name !== ROLE_LABEL[account.role] && (
                      <span className="muted"> · {ROLE_LABEL[account.role]}</span>
                    )}
                  </p>
                  <p className="login__account-creds num">
                    {account.login} / {account.password}
                  </p>
                  <button
                    type="button"
                    className="plate plate--compact"
                    disabled={pending}
                    onClick={() => {
                      onLogin({ login: account.login, password: account.password });
                    }}
                  >
                    Войти как {account.name}
                  </button>
                </li>
              ))}
            </ul>
          )
        }
      </QueryView>
    </section>
  );
}
