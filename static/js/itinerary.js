// Generating, showing and deleting a trip's itineraries on the trip page.
// The stream format is in docs/design/itinerary-streaming.md.

import { api, ApiError, errorFrom } from "./api.js";
import { clearErrors, showErrors } from "./forms.js";

const form = document.getElementById("generate-form");
const button = form.querySelector('button[type="submit"]');
const status = document.getElementById("generate-status");
const output = document.getElementById("itinerary-output");
const versionList = document.getElementById("versions");
const noVersions = document.getElementById("no-versions");

let tripId = null;
let shownId = null; // the saved version on screen, if any

export async function setUpItineraries(id) {
  tripId = id;
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    generate();
  });
  const versions = await loadVersions();
  if (versions.length > 0) show(versions[0]);
}

async function generate() {
  clearErrors(form);
  button.disabled = true;
  output.hidden = false;
  output.textContent = "";
  output.setAttribute("aria-busy", "true");
  status.textContent = "Generating…";
  shownId = null;

  try {
    const response = await startGeneration(form.elements.instructions.value);
    const ending = await readEvents(response, (text) => {
      output.textContent += text;
    });
    if (ending?.type === "done") {
      shownId = ending.data.itinerary_id;
      status.textContent = "Saved.";
      await loadVersions();
    } else if (ending?.type === "error") {
      status.textContent = `${ending.data.message} This itinerary was not saved.`;
    } else {
      status.textContent = "Connection lost. The itinerary was not saved.";
    }
  } catch (error) {
    if (!(error instanceof ApiError)) {
      status.textContent = "Connection lost. The itinerary was not saved.";
    } else if (error.status === 422) {
      status.textContent = "";
      showErrors(form, error);
    } else if (error.status === 401) {
      window.location.assign("/login.html");
    } else {
      status.textContent = error.message;
    }
  } finally {
    button.disabled = false;
    output.removeAttribute("aria-busy");
  }
}

// `api()` reads the whole body as JSON, so the stream needs its own fetch.
// Errors before the stream starts (busy, model down, not found) come back as normal JSON.
async function startGeneration(instructions) {
  let response;
  try {
    response = await fetch(`/api/trips/${tripId}/itineraries`, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ instructions }),
    });
  } catch {
    throw new ApiError(0, "network_error", "Could not reach the server. Check your connection.");
  }
  if (!response.ok) throw await errorFrom(response);
  return response;
}

// Reads Server-Sent Events: each one is "event: <type>\ndata: <json>" followed by a blank line.
// Calls onToken for each token's text and returns the final `done` or `error` event, or null
// if the stream ended without one.
async function readEvents(response, onToken) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let ending = null;

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let end = buffer.indexOf("\n\n");
    while (end !== -1) {
      const event = parseEvent(buffer.slice(0, end));
      buffer = buffer.slice(end + 2);
      if (event.type === "token") onToken(event.data.text);
      else ending = event;
      end = buffer.indexOf("\n\n");
    }
  }
  return ending;
}

function parseEvent(block) {
  let type = "message";
  let data = "";
  for (const line of block.split("\n")) {
    if (line.startsWith("event: ")) type = line.slice(7);
    else if (line.startsWith("data: ")) data += line.slice(6);
  }
  return { type, data: JSON.parse(data) };
}

function show(version) {
  shownId = version.id;
  output.hidden = false;
  output.textContent = version.content;
  status.textContent = "";
}

function versionLabel(version) {
  const created = new Date(version.created_at).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
  return version.instructions ? `${created} · ${version.instructions}` : created;
}

async function loadVersions() {
  const versions = await api(`/api/trips/${tripId}/itineraries`);
  versionList.replaceChildren(...versions.map(versionItem));
  noVersions.hidden = versions.length > 0;
  return versions;
}

function versionItem(version) {
  const label = versionLabel(version);
  const item = document.createElement("li");
  item.className = "version";

  const text = document.createElement("span");
  text.textContent = label;

  const viewButton = document.createElement("button");
  viewButton.type = "button";
  viewButton.className = "button-secondary";
  viewButton.textContent = "View";
  viewButton.setAttribute("aria-label", `View itinerary from ${label}`);
  viewButton.addEventListener("click", () => {
    show(version);
    output.focus();
  });

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.className = "button-danger";
  deleteButton.textContent = "Delete";
  deleteButton.setAttribute("aria-label", `Delete itinerary from ${label}`);
  deleteButton.addEventListener("click", () => remove(version));

  const actions = document.createElement("div");
  actions.className = "version-actions";
  actions.append(viewButton, deleteButton);
  item.append(text, actions);
  return item;
}

async function remove(version) {
  if (!window.confirm("Delete this itinerary? This can't be undone.")) return;
  try {
    await api(`/api/trips/${tripId}/itineraries/${version.id}`, { method: "DELETE" });
    if (shownId === version.id) {
      output.textContent = "";
      output.hidden = true;
      shownId = null;
    }
    await loadVersions();
    status.textContent = "Itinerary deleted.";
  } catch (error) {
    status.textContent = error.message;
  }
}
