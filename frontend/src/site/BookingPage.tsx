import { AnyBarberFlow, BarberFlow, NearestFlow } from "./booking/flows";
import { ModeSwitch } from "./booking/ModeSwitch";
import { visibleSteps } from "./booking/state";
import { Summary } from "./booking/Summary";
import { useBookingUrl } from "./booking/useBookingUrl";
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
  const url = useBookingUrl(initialBarberId ?? null);
  const { state, stage, dispatch } = url;
  const submit = useSubmitBooking(url);
  useStepFocus(state.mode, visibleSteps(state));

  if (url.booking) {
    return <SuccessScreen booking={url.booking} onAgain={submit.again} />;
  }
  const Flow = FLOWS[state.mode];
  return (
    <main className="booking">
      <section className="booking__flow" aria-labelledby="booking-title">
        <h1 id="booking-title">Записаться</h1>
        {stage === "confirm" ? (
          <Checkout busy={submit.busy} onVerified={submit.book} onBack={url.back} />
        ) : (
          <>
            <ModeSwitch
              value={state.mode}
              onChange={(mode) => {
                dispatch({ type: "mode", mode });
              }}
            />
            {url.notice && (
              <p className="notice" role="alert">
                {url.notice}
              </p>
            )}
            <Flow state={state} dispatch={dispatch} />
          </>
        )}
      </section>
      <Summary
        state={state}
        showAction={stage === "pick"}
        busy={submit.busy}
        waiting={!submit.meReady}
        onSubmit={submit.start}
      />
    </main>
  );
}
