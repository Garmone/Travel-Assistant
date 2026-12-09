// Shared by the login and register pages. The form's data-endpoint says where to post.

import { api, redirectIfLoggedIn } from "./api.js";

const form = document.querySelector("form[data-endpoint]");
const formError = document.getElementById("form-error");
const submitButton = form.querySelector('button[type="submit"]');

function clearErrors() {
  formError.textContent = "";
  for (const input of form.querySelectorAll("input")) {
    input.removeAttribute("aria-invalid");
    document.getElementById(`${input.name}-error`).textContent = "";
  }
}

function showErrors(error) {
  let firstInvalid = null;
  for (const { field, message } of error.fields) {
    const input = form.elements[field];
    if (!input) continue;
    input.setAttribute("aria-invalid", "true");
    document.getElementById(`${field}-error`).textContent = message;
    firstInvalid ??= input;
  }
  if (firstInvalid) {
    firstInvalid.focus();
  } else {
    formError.textContent = error.message;
    formError.focus();
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearErrors();
  submitButton.disabled = true;
  try {
    await api(form.dataset.endpoint, {
      method: "POST",
      body: { email: form.elements.email.value, password: form.elements.password.value },
    });
    window.location.assign("/trips.html");
  } catch (error) {
    showErrors(error);
  } finally {
    submitButton.disabled = false;
  }
});

redirectIfLoggedIn();
