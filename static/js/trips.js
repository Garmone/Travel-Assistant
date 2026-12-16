import { api, logout, requireUser } from "./api.js";
import { submitting } from "./forms.js";
import { readTripForm, tripSummary } from "./trip-form.js";

const list = document.getElementById("trip-list");
const emptyState = document.getElementById("empty-state");
const form = document.getElementById("trip-form");

function renderTrips(trips) {
  list.replaceChildren(
    ...trips.map((trip) => {
      const item = document.createElement("li");
      item.className = "trip-card";
      const link = document.createElement("a");
      link.href = `/trip.html?id=${trip.id}`;
      link.textContent = trip.title;
      const summary = document.createElement("p");
      summary.className = "muted";
      summary.textContent = tripSummary(trip);
      const heading = document.createElement("h2");
      heading.append(link);
      item.append(heading, summary);
      return item;
    }),
  );
  list.hidden = trips.length === 0;
  emptyState.hidden = trips.length > 0;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitting(form, async () => {
    const trip = await api("/api/trips", { method: "POST", body: readTripForm(form) });
    window.location.assign(`/trip.html?id=${trip.id}`);
  });
});

const user = await requireUser();
document.getElementById("user-email").textContent = user.email;
document.getElementById("logout").addEventListener("click", logout);
renderTrips(await api("/api/trips"));
document.body.removeAttribute("aria-busy");
