// Showing API errors on forms. Each input `name` has a `<p id="{name}-error">` below it,
// and each form has a `<p class="form-error">` for errors that aren't about one field.

export function clearErrors(form) {
  form.querySelector(".form-error").textContent = "";
  for (const input of form.querySelectorAll("[name]")) {
    input.removeAttribute("aria-invalid");
    const message = document.getElementById(`${input.name}-error`);
    if (message) message.textContent = "";
  }
}

export function showErrors(form, error) {
  let firstInvalid = null;
  for (const { field, message } of error.fields ?? []) {
    const input = form.elements[field];
    const slot = document.getElementById(`${field}-error`);
    if (!input || !slot) continue;
    input.setAttribute("aria-invalid", "true");
    slot.textContent = message;
    firstInvalid ??= input;
  }
  if (firstInvalid) {
    firstInvalid.focus();
    return;
  }
  const formError = form.querySelector(".form-error");
  formError.textContent = error.message;
  formError.focus();
}

// Disable the submit button while `action` runs, and show any error it throws.
export async function submitting(form, action) {
  const button = form.querySelector('button[type="submit"]');
  clearErrors(form);
  button.disabled = true;
  try {
    await action();
  } catch (error) {
    showErrors(form, error);
  } finally {
    button.disabled = false;
  }
}
