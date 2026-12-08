import { useState } from "react";

import { type Contact, ContactForm, type SentCode } from "./ContactForm";
import { CodeForm } from "./CodeForm";
import { maskPhone } from "./phoneMask";

interface Props {
  withComment?: boolean;
  requestLabel: string;
  confirmLabel: string;
  busy?: boolean;
  onVerified: (contact: Contact) => void;
}

const EMPTY: Contact = { name: "", phone: "", comment: "" };

export function PhoneVerification(props: Props) {
  const { withComment = false, requestLabel, confirmLabel, busy = false, onVerified } = props;
  const [contact, setContact] = useState(EMPTY);
  const [sent, setSent] = useState<SentCode | null>(null);

  if (!sent) {
    return (
      <ContactForm
        initial={contact}
        withComment={withComment}
        submitLabel={requestLabel}
        onSent={(next) => {
          setContact({ ...next.contact, phone: maskPhone(next.contact.phone) });
          setSent(next);
        }}
      />
    );
  }
  return (
    <CodeForm
      key={sent.challenge.request_id}
      sent={sent}
      submitLabel={confirmLabel}
      busy={busy}
      onVerified={onVerified}
      onResent={setSent}
      onChangePhone={() => {
        setSent(null);
      }}
    />
  );
}
