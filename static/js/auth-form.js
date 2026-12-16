// Shared by the login and register pages. The form's data-endpoint says where to post.

import { api, redirectIfLoggedIn } from "./api.js";
import { submitting } from "./forms.js";

const form = document.querySelector("form[data-endpoint]");

form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitting(form, async () => {
    await api(form.dataset.endpoint, {
      method: "POST",
      body: { email: form.elements.email.value, password: form.elements.password.value },
    });
    window.location.assign("/trips.html");
  });
});

redirectIfLoggedIn();
