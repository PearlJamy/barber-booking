import { type SubmitEvent, useState } from "react";

import { errorMessage, useConfirmCode, useRequestCode } from "../../api/account";
import { formatPhone } from "../../shared/format";
import { Field } from "../ui/Field";
import type { Contact, SentCode } from "./ContactForm";

const CODE_PATTERN = /^\d{4}$/;

interface Props {
  sent: SentCode;
  submitLabel: string;
  busy: boolean;
  onVerified: (contact: Contact) => void;
  onResent: (sent: SentCode) => void;
  onChangePhone: () => void;
}

export function CodeForm({ sent, submitLabel, busy, onVerified, onResent, onChangePhone }: Props) {
  const { contact, challenge } = sent;
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const confirm = useConfirmCode();
  const resend = useRequestCode();

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!CODE_PATTERN.test(code)) {
      setError("Введите 4 цифры из SMS");
      return;
    }
    setError(null);
    confirm.mutate(
      { request_id: challenge.request_id, code, name: contact.name },
      {
        onSuccess: () => {
          onVerified(contact);
        },
        onError: (e) => {
          setError(errorMessage(e));
        },
      },
    );
  };

  const sendAgain = () => {
    resend.mutate(contact.phone, {
      onSuccess: (next) => {
        onResent({ contact, challenge: next });
      },
      onError: (e) => {
        setError(errorMessage(e));
      },
    });
  };

  return (
    <form className="form" noValidate onSubmit={submit}>
      <p>
        Код отправлен на <span className="num">{formatPhone(contact.phone)}</span>.
      </p>
      {challenge.demo_code && (
        <p className="demo-code">
          Демо: код <strong className="num">{challenge.demo_code}</strong> — в реальном салоне
          придёт SMS
        </p>
      )}
      <Field
        id="phone-code"
        label="Код из SMS"
        inputMode="numeric"
        autoComplete="one-time-code"
        maxLength={4}
        value={code}
        error={error}
        onChange={(event) => {
          setCode(event.target.value.replace(/\D/g, ""));
        }}
      />
      <button type="submit" className="plate plate--primary" disabled={confirm.isPending || busy}>
        {confirm.isPending || busy ? "Проверяем…" : submitLabel}
      </button>
      <div className="form__secondary">
        <button type="button" className="plate" onClick={sendAgain} disabled={resend.isPending}>
          Отправить код ещё раз
        </button>
        <button type="button" className="plate" onClick={onChangePhone}>
          Изменить номер
        </button>
      </div>
    </form>
  );
}
