import { type SubmitEvent, useState } from "react";

import { errorMessage, useRequestCode } from "../../api/account";
import type { PhoneChallenge } from "../../api/types";
import { normalizePhone } from "../../shared/format";
import { Field } from "../ui/Field";
import { maskPhone } from "./phoneMask";

export interface Contact {
  name: string;
  phone: string;
  comment: string;
}

export interface SentCode {
  contact: Contact;
  challenge: PhoneChallenge;
}

interface Props {
  initial: Contact;
  withComment: boolean;
  submitLabel: string;
  onSent: (sent: SentCode) => void;
}

interface Errors {
  name: string | null;
  phone: string | null;
}

function validate(contact: Contact): Errors {
  return {
    name: contact.name.trim().length < 2 ? "Напишите, как к вам обращаться" : null,
    phone: normalizePhone(contact.phone) ? null : "Нужен номер из 10 цифр после +7",
  };
}

export function ContactForm({ initial, withComment, submitLabel, onSent }: Props) {
  const [contact, setContact] = useState(initial);
  const [errors, setErrors] = useState<Errors>({ name: null, phone: null });
  const request = useRequestCode();
  const update = (patch: Partial<Contact>) => {
    setContact((current) => ({ ...current, ...patch }));
  };

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    const found = validate(contact);
    setErrors(found);
    const phone = normalizePhone(contact.phone);
    if (found.name || !phone) return;
    request.mutate(phone, {
      onSuccess: (challenge) => {
        onSent({ contact: { ...contact, name: contact.name.trim(), phone }, challenge });
      },
    });
  };

  return (
    <form className="form" noValidate onSubmit={submit}>
      <Field
        id="contact-name"
        label="Имя"
        autoComplete="given-name"
        value={contact.name}
        error={errors.name}
        onChange={(event) => {
          update({ name: event.target.value });
        }}
      />
      <Field
        id="contact-phone"
        label="Телефон"
        type="tel"
        inputMode="tel"
        autoComplete="tel"
        hint="Пришлём код подтверждения"
        value={contact.phone}
        error={errors.phone}
        onChange={(event) => {
          update({ phone: maskPhone(event.target.value) });
        }}
      />
      {withComment && (
        <CommentField
          value={contact.comment}
          onChange={(comment) => {
            update({ comment });
          }}
        />
      )}
      {request.isError && (
        <p className="form__error" role="alert">
          {errorMessage(request.error)}
        </p>
      )}
      <button type="submit" className="plate plate--primary" disabled={request.isPending}>
        {request.isPending ? "Отправляем код…" : submitLabel}
      </button>
    </form>
  );
}

function CommentField({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  return (
    <div className="field">
      <label className="field__label" htmlFor="contact-comment">
        Комментарий для мастера (необязательно)
      </label>
      <textarea
        id="contact-comment"
        className="field__input field__input--area"
        rows={3}
        maxLength={500}
        value={value}
        onChange={(event) => {
          onChange(event.target.value);
        }}
      />
    </div>
  );
}
