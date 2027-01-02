document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("directInquiryForm");
  if (!form) return;

  const resultBox = document.getElementById("inquiryResult");
  const submitBtn = document.getElementById("submitInquiryBtn");
  const dateInput = document.getElementById("inqDate");

  // Default minimum date to today (local time)
  if (dateInput) {
    const now = new Date();
    dateInput.min = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  }

  function escapeText(str) {
    const div = document.createElement("div");
    div.textContent = str || "";
    return div.innerHTML;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const venueId = Number(form.dataset.venueId);
    const payload = {
      venue_id: venueId,
      full_name: form.full_name.value.trim(),
      phone: form.phone.value.trim(),
      email: form.email.value.trim(),
      event_date: form.event_date.value,
      guest_count: form.guest_count.value,
      message: form.message.value.trim(),
    };

    submitBtn.disabled = true;
    const origText = submitBtn.textContent;
    submitBtn.textContent = "Sending...";

    try {
      const res = await fetch("/api/inquiries", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (!res.ok) {
        resultBox.className = "alert alert-danger mt-3 mb-0 small";
        resultBox.textContent = data.error || "Could not submit inquiry.";
        return;
      }

      let waHtml = "";
      if (data.whatsapp_url && data.whatsapp_url.startsWith("https://wa.me/")) {
        waHtml = `<div class="mt-2"><a href="${escapeText(data.whatsapp_url)}" target="_blank" rel="noopener" class="btn btn-sm btn-success w-100">Also Send on WhatsApp</a></div>`;
      }

      resultBox.className = "alert alert-success mt-3 mb-0 small";
      resultBox.innerHTML = `<strong>Sent!</strong> ${escapeText(data.message)}${waHtml}`;
      form.message.value = "";
    } catch {
      resultBox.className = "alert alert-danger mt-3 mb-0 small";
      resultBox.textContent = "Network error while sending inquiry. Please try again.";
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = origText;
    }
  });
});