import { logout, requireUser } from "./api.js";

const user = await requireUser();
document.getElementById("user-email").textContent = user.email;
document.getElementById("logout").addEventListener("click", logout);
document.body.removeAttribute("aria-busy");
