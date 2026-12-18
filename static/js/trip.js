import { api, logout, requireUser } from "./api.js";
import { submitting } from "./forms.js";
import { setUpItineraries } from "./itinerary.js";
import { BUDGET_LABELS, changedFields, fillTripForm, tripSummary } from "./trip-form.js";

const view = document.getElementById("trip-view");
const editSection = document.getElementById("trip-edit");
const form = document.getElementById("trip-form");
const editButton = document.getElementById("edit-trip");
const status = document.getElementById("status");

const tripId = Number(new URLSearchParams(window.location.search).get("id"));
let trip = null;

function showNotFound() {
  document.getElementById("trip-content").hidden = true;
  document.getElementById("not-found").hidden = false;
  document.title = "Trip not found · Travel Assistant";
}

function renderTrip() {
  document.title = `${trip.title} · Travel Assistant`;
  document.getElementById("trip-title").textContent = trip.title;
  document.getElementById("trip-summary").textContent = tripSummary(trip);
  document.getElementById("trip-travellers").textContent = trip.travellers;
  document.getElementById("trip-budget").textContent = BUDGET_LABELS[trip.budget];
  document.getElementById("trip-interests").textContent = trip.interests || "—";
  document.getElementById("trip-notes").textContent = trip.notes || "—";
}

function openEditor() {
  fillTripForm(form, trip);
  view.hidden = true;
  editSection.hidden = false;
  form.elements.title.focus();
}

function closeEditor() {
  editSection.hidden = true;
  view.hidden = false;
  editButton.focus();
}

editButton.addEventListener("click", openEditor);
document.getElementById("cancel-edit").addEventListener("click", closeEditor);

form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitting(form, async () => {
    const changes = changedFields(form, trip);
    if (Object.keys(changes).length > 0) {
      trip = await api(`/api/trips/${trip.id}`, { method: "PATCH", body: changes });
      renderTrip();
      status.textContent = "Trip saved.";
    }
    closeEditor();
  });
});

document.getElementById("delete-trip").addEventListener("click", async () => {
  if (!window.confirm(`Delete "${trip.title}" and all its itineraries? This can't be undone.`)) {
    return;
  }
  try {
    await api(`/api/trips/${trip.id}`, { method: "DELETE" });
    window.location.assign("/trips.html");
  } catch (error) {
    status.textContent = error.message;
  }
});

const user = await requireUser();
document.getElementById("user-email").textContent = user.email;
document.getElementById("logout").addEventListener("click", logout);

if (!Number.isInteger(tripId) || tripId <= 0) {
  showNotFound();
} else {
  try {
    trip = await api(`/api/trips/${tripId}`);
    renderTrip();
    await setUpItineraries(trip.id);
  } catch (error) {
    if (error.status !== 404) throw error;
    showNotFound();
  }
}
document.body.removeAttribute("aria-busy");
