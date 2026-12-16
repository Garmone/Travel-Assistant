// The trip form is the same on the list page (create) and the trip page (edit).

export const BUDGET_LABELS = { budget: "Budget", mid: "Mid-range", luxury: "Luxury" };

const TEXT_FIELDS = ["title", "destination", "budget", "interests", "notes"];
const DATE_FIELDS = ["start_date", "end_date"];

export function readTripForm(form) {
  const values = {};
  for (const name of TEXT_FIELDS) values[name] = form.elements[name].value;
  // An empty date is left out, so the API answers "This field is required."
  for (const name of DATE_FIELDS) values[name] = form.elements[name].value || undefined;
  const travellers = form.elements.travellers.value;
  values.travellers = travellers === "" ? undefined : Number(travellers);
  return values;
}

export function fillTripForm(form, trip) {
  for (const name of [...TEXT_FIELDS, ...DATE_FIELDS, "travellers"]) {
    form.elements[name].value = trip[name];
  }
}

// Only the fields that differ from the stored trip, for PATCH.
export function changedFields(form, trip) {
  const values = readTripForm(form);
  return Object.fromEntries(
    Object.entries(values).filter(([name, value]) => value !== undefined && value !== trip[name]),
  );
}

// "2027-03-12" -> "12 Mar 2027", without the time-zone shift `new Date("2027-03-12")` causes.
export function formatDate(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function tripLength(trip) {
  const days = (Date.parse(trip.end_date) - Date.parse(trip.start_date)) / 86_400_000 + 1;
  return days === 1 ? "1 day" : `${days} days`;
}

export function tripSummary(trip) {
  return `${trip.destination} · ${formatDate(trip.start_date)} – ${formatDate(trip.end_date)} · ${tripLength(trip)}`;
}
