function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text || "";
  return div.innerHTML;
}

document.addEventListener("DOMContentLoaded", () => {
  const widget = document.getElementById("availabilityWidget");
  if (!widget) return;

  const venueId = Number(widget.dataset.venueId);
  const isAuthenticated = widget.dataset.authenticated === "true";
  const userRole = widget.dataset.role || "";

  const dateInput = document.getElementById("availDate");
  const sessionSelect = document.getElementById("availSession");
  const guestsInput = document.getElementById("availGuests");
  const notesInput = document.getElementById("bookingNotes");
  const checkBtn = document.getElementById("checkAvailBtn");
  const bookBtn = document.getElementById("requestBookingBtn");
  const resultBox = document.getElementById("availResult");
  const calGrid = document.getElementById("miniCalendarGrid");
  const calTitle = document.getElementById("miniCalendarTitle");
  const prevMonthBtn = document.getElementById("prevMonthBtn");
  const nextMonthBtn = document.getElementById("nextMonthBtn");

  // Default minimum date to today (YYYY-MM-DD in local time)
  const now = new Date();
  const todayStr = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  if (dateInput) dateInput.min = todayStr;

  let calYear = now.getFullYear();
  let calMonth = now.getMonth() + 1;

  function showMessage(type, htmlContent) {
    resultBox.className = `alert alert-${type} mt-3 mb-0 small`;
    resultBox.innerHTML = htmlContent;
  }

  async function loadMiniCalendar() {
    if (!calGrid) return;
    calGrid.innerHTML = `<div class="text-muted small py-2 text-center" style="grid-column: span 7;">Loading...</div>`;
    const res = await fetch(`/api/venues/${venueId}/availability/calendar?year=${calYear}&month=${calMonth}`);
    if (!res.ok) {
      calGrid.innerHTML = `<div class="text-danger small py-2 text-center" style="grid-column: span 7;">Unable to load calendar.</div>`;
      return;
    }
    const data = await res.json();
    calTitle.textContent = `${data.month_name} ${data.year}`;

    let html = "";
    // Blank cells before first weekday (Mon=0 .. Sun=6)
    for (let i = 0; i < data.first_weekday; i++) {
      html += `<div></div>`;
    }

    for (const d of data.days) {
      let cls = "bg-success-subtle text-success border-success-subtle";
      let title = "Available (Morning & Evening)";
      if (d.is_past) {
        cls = "bg-light text-muted opacity-50";
        title = "Past date";
      } else if (d.status === "unavailable") {
        cls = "bg-danger-subtle text-danger border-danger-subtle";
        title = `Unavailable (M: ${d.morning}, E: ${d.evening})`;
      } else if (d.status === "partial") {
        cls = "bg-warning-subtle text-dark border-warning-subtle";
        title = `Partially available (M: ${d.morning}, E: ${d.evening})`;
      }
      const disabled = d.is_past ? "disabled" : "";
      html += `<button type="button" class="btn btn-sm p-1 border rounded text-center ${cls}" data-date="${d.date}" title="${title}" ${disabled}>${d.day}</button>`;
    }

    calGrid.innerHTML = html;
    calGrid.querySelectorAll("button[data-date]").forEach((btn) => {
      btn.addEventListener("click", () => {
        dateInput.value = btn.dataset.date;
        runAvailabilityCheck();
      });
    });
  }

  async function runAvailabilityCheck() {
    const selectedDate = dateInput.value;
    if (!selectedDate) {
      showMessage("warning", "Please pick an event date first.");
      if (bookBtn) bookBtn.classList.add("d-none");
      return;
    }

    const params = new URLSearchParams({
      date: selectedDate,
      session: sessionSelect.value,
      guests: guestsInput.value || "0",
    });

    const res = await fetch(`/api/venues/${venueId}/availability?${params.toString()}`);
    const data = await res.json();

    if (!res.ok) {
      showMessage("danger", escapeHtml(data.error || "Could not check availability."));
      if (bookBtn) bookBtn.classList.add("d-none");
      return;
    }

    const budgetText = data.estimated_budget
      ? `<div class="mt-1"><strong>Est. Total:</strong> ₹${Number(data.estimated_budget).toLocaleString("en-IN")}</div>`
      : "";
    const capNote =
      data.capacity_ok && data.capacity_message
        ? `<div class="mt-1 text-warning-emphasis">${escapeHtml(data.capacity_message)}</div>`
        : "";

    if (data.available) {
      showMessage("success", `<strong>Available!</strong> ${escapeHtml(data.reason)}${budgetText}${capNote}`);
      if (bookBtn && isAuthenticated && userRole === "customer") {
        bookBtn.classList.remove("d-none");
      } else if (bookBtn) {
        bookBtn.classList.add("d-none");
      }
    } else {
      showMessage("danger", `<strong>Not Available:</strong> ${escapeHtml(data.reason)}${budgetText}`);
      if (bookBtn) bookBtn.classList.add("d-none");
    }
  }

  if (checkBtn) checkBtn.addEventListener("click", runAvailabilityCheck);

  if (bookBtn) {
    bookBtn.addEventListener("click", async () => {
      const guestCount = parseInt(guestsInput.value || "0", 10);
      if (!dateInput.value || guestCount <= 0) {
        showMessage("warning", "Enter a valid event date and guest count (> 0) to request a booking.");
        return;
      }

      bookBtn.disabled = true;
      const res = await fetch("/api/bookings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          venue_id: venueId,
          event_date: dateInput.value,
          session: sessionSelect.value,
          guest_count: guestCount,
          notes: notesInput ? notesInput.value.trim() : "",
        }),
      });
      const data = await res.json();
      bookBtn.disabled = false;

      if (!res.ok) {
        showMessage("danger", escapeHtml(data.error || "Booking failed."));
        return;
      }

      showMessage(
        "success",
        `<strong>Reserved!</strong> ${escapeHtml(data.message)} Status: <code>${escapeHtml(data.booking.status)}</code>.`
      );
      bookBtn.classList.add("d-none");
      loadMiniCalendar();
    });
  }

  if (prevMonthBtn) {
    prevMonthBtn.addEventListener("click", () => {
      calMonth -= 1;
      if (calMonth < 1) {
        calMonth = 12;
        calYear -= 1;
      }
      loadMiniCalendar();
    });
  }

  if (nextMonthBtn) {
    nextMonthBtn.addEventListener("click", () => {
      calMonth += 1;
      if (calMonth > 12) {
        calMonth = 1;
        calYear += 1;
      }
      loadMiniCalendar();
    });
  }

  loadMiniCalendar();
});