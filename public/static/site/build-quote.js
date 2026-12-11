const quoteForm = document.getElementById("build-quote");
const quoteStatus = document.getElementById("quote-status");
const prefill = new URLSearchParams(location.search);
const service = quoteForm.elements.namedItem("service");
if ([...service.options].some(({value}) => value === prefill.get("service"))) {
  service.value = prefill.get("service");
}
const contact = quoteForm.dataset.contactEmail.trim();
if (/^[a-z0-9._+-]+@[a-z0-9.-]+\.[a-z]{2,}$/i.test(contact)) {
  quoteForm.hidden = false;
  document.getElementById("quote-unconfigured").hidden = true;
  document.getElementById("quote-attachment").hidden = false;
}
for (const name of ["design", "details"]) {
  const field = quoteForm.elements.namedItem(name);
  field.value = (prefill.get(name) ?? "").slice(0, field.maxLength);
}
quoteForm.querySelector("button[type=submit]").disabled = quoteForm.hidden;

quoteForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const fields = new FormData(quoteForm);
  const design = fields.get("design").trim();
  const destination = fields.get("destination")?.trim();
  if (quoteForm.hidden || !design || !destination) {
    quoteStatus.textContent = "Enter the design and shipping destination.";
    return;
  }

  const subject = encodeURIComponent("PhysIDE build quote");
  const body = encodeURIComponent([
    "Please quote the following build:",
    "",
    "Service: " + fields.get("service"),
    "Design: " + design,
    "Quantity: " + fields.get("quantity"),
    "Shipping country and postal code: " + destination,
    "Details: " + (fields.get("details").trim() || "None"),
  ].join("\r\n"));

  quoteStatus.textContent = "If an email draft doesn’t open, email the site’s quote contact.";
  window.location.href = "mailto:" + contact + "?subject=" + subject + "&body=" + body;
});
