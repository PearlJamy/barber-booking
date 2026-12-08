const LOCAL_DIGITS = 10;
const GROUPS = /^(\d{0,3})(\d{0,3})(\d{0,2})(\d{0,2})$/;
const SEPARATORS = ["", " ", "-", "-"];

/** Formats free phone input as "+7 999 123-45-67" while the user types. */
export function maskPhone(input: string): string {
  let digits = input.replace(/\D/g, "");
  if (/^[78]/.test(digits)) digits = digits.slice(1);
  digits = digits.slice(0, LOCAL_DIGITS);
  if (digits === "") return "";
  const groups = GROUPS.exec(digits)?.slice(1) ?? [];
  const local = groups
    .filter((group) => group !== "")
    .map((group, index) => `${SEPARATORS[index] ?? ""}${group}`)
    .join("");
  return `+7 ${local}`;
}
