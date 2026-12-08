import { useReducer } from "react";

import { dateKey } from "../shared/format";
import { AnyBarberFlow, BarberFlow, NearestFlow } from "./booking/flows";
import { ModeSwitch } from "./booking/ModeSwitch";
import { bookingReducer, initialState, visibleSteps } from "./booking/state";
import { Summary } from "./booking/Summary";
import { useSubmitBooking } from "./booking/useSubmitBooking";
import { Checkout } from "./checkout/Checkout";
import { SuccessScreen } from "./checkout/SuccessScreen";
import { useStepFocus } from "./ui/useStepFocus";

import "./booking/booking.css";

const FLOWS = {
  specific_barber: BarberFlow,
  any_barber_at_time: AnyBarberFlow,
  any_slot_in_range: NearestFlow,
};

interface Props {
  initialBarberId?: number;
}

export function BookingPage({ initialBarberId }: Props) {
  const [state, dispatch] = useReducer(bookingReducer, initialBarberId ?? null, (barberId) =>
    initialState(dateKey(new Date()), barberId),
  );
  const submit = useSubmitBooking(state, dispatch);
  useStepFocus(state.mode, visibleSteps(state));

  if (submit.booking) {
    return <SuccessScreen booking={submit.booking} onAgain={submit.reset} />;
  }
  const Flow = FLOWS[state.mode];
  return (
    <main className="booking">
      <section className="booking__flow" aria-labelledby="booking-title">
        <h1 id="booking-title">Записаться</h1>
        {submit.stage === "verify" ? (
          <Checkout busy={submit.busy} onVerified={submit.book} onBack={submit.back} />
        ) : (
          <>
            <ModeSwitch
              value={state.mode}
              onChange={(mode) => {
                dispatch({ type: "mode", mode });
              }}
            />
            {submit.notice && (
              <p className="notice" role="alert">
                {submit.notice}
              </p>
            )}
            <Flow state={state} dispatch={dispatch} />
          </>
        )}
      </section>
      <Summary
        state={state}
        showAction={submit.stage === "pick"}
        busy={submit.busy}
        waiting={!submit.meReady}
        onSubmit={submit.start}
      />
    </main>
  );
}
