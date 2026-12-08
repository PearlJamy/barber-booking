import type { Dispatch } from "react";

import { useShop } from "../../api/public";
import type { NearestSlot, Slot } from "../../api/types";
import { formatTime } from "../../shared/format";
import { Step } from "../ui/Step";
import { BarberStep } from "./BarberStep";
import { DayPicker } from "./DayPicker";
import { NearestList } from "./NearestList";
import { RangePicker } from "./RangePicker";
import { ServiceStep } from "./ServiceStep";
import type { BookingAction, BookingState } from "./state";
import { TimePicker } from "./TimePicker";
import { WhoPicker } from "./WhoPicker";

interface FlowProps {
  state: BookingState;
  dispatch: Dispatch<BookingAction>;
}

const DEFAULT_HORIZON_DAYS = 14;

function slotTime(slot: Slot) {
  return { start: slot.start, end: slot.end, barberIds: slot.barber_ids, price: null };
}

function nearestTime(slot: NearestSlot) {
  return { start: slot.start, end: slot.end, barberIds: [slot.barber.id], price: slot.price };
}

function SlotSteps({ state, dispatch, barberId }: FlowProps & { barberId: number | null }) {
  const { serviceId, date } = state;
  if (serviceId === null) return null;
  return (
    <>
      <Step id="day" title="Выберите день">
        <DayPicker
          serviceId={serviceId}
          barberId={barberId}
          value={date}
          onChange={(day) => {
            dispatch({ type: "day", date: day });
          }}
        />
      </Step>
      {date !== null && (
        <Step id="time" title="Выберите время">
          <TimePicker
            serviceId={serviceId}
            barberId={barberId}
            date={date}
            today={state.today}
            value={state.time?.start ?? null}
            showFreeCount={barberId === null}
            onChange={(slot) => {
              dispatch({ type: "time", time: slotTime(slot) });
            }}
          />
        </Step>
      )}
    </>
  );
}

export function BarberFlow({ state, dispatch }: FlowProps) {
  const { barberId } = state;
  return (
    <>
      <BarberStep
        value={barberId}
        onChange={(id) => {
          dispatch({ type: "barber", barberId: id });
        }}
      />
      {barberId !== null && (
        <>
          <ServiceStep
            barberId={barberId}
            value={state.serviceId}
            onChange={(id) => {
              dispatch({ type: "service", serviceId: id });
            }}
          />
          <SlotSteps state={state} dispatch={dispatch} barberId={barberId} />
        </>
      )}
    </>
  );
}

export function AnyBarberFlow({ state, dispatch }: FlowProps) {
  const { time } = state;
  return (
    <>
      <ServiceStep
        barberId={null}
        value={state.serviceId}
        onChange={(id) => {
          dispatch({ type: "service", serviceId: id });
        }}
      />
      <SlotSteps state={state} dispatch={dispatch} barberId={null} />
      {time && (
        <Step id="who" title={`Кто свободен в ${formatTime(time.start)}`}>
          <WhoPicker
            barberIds={time.barberIds}
            value={state.barberId}
            onChange={(id) => {
              dispatch({ type: "barber", barberId: id });
            }}
          />
        </Step>
      )}
    </>
  );
}

export function NearestFlow({ state, dispatch }: FlowProps) {
  const shop = useShop();
  const { serviceId, range, time } = state;
  return (
    <>
      <ServiceStep
        barberId={null}
        value={serviceId}
        onChange={(id) => {
          dispatch({ type: "service", serviceId: id });
        }}
      />
      {serviceId !== null && (
        <>
          <Step id="range" title="Когда удобно">
            <RangePicker
              range={range}
              today={state.today}
              horizonDays={shop.data?.booking_horizon_days ?? DEFAULT_HORIZON_DAYS}
              onPreset={(preset) => {
                dispatch({ type: "preset", preset });
              }}
              onCustom={(from, to) => {
                dispatch({ type: "customRange", from, to });
              }}
              onPart={(part) => {
                dispatch({ type: "part", part });
              }}
            />
          </Step>
          <Step id="list" title="Свободные окна">
            <NearestList
              serviceId={serviceId}
              range={range}
              selected={time ? { start: time.start, barberId: state.barberId } : null}
              onPick={(slot) => {
                dispatch({ type: "time", time: nearestTime(slot) });
              }}
              onWiden={() => {
                dispatch({ type: "widen" });
              }}
            />
          </Step>
        </>
      )}
    </>
  );
}
