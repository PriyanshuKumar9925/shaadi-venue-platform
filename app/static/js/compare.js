function getCompareList() {
  try {
    return JSON.parse(localStorage.getItem("compareVenues") || "[]");
  } catch {
    return [];
  }
}

function removeVenue(id) {
  const updated = getCompareList().filter((item) => item !== id);
  localStorage.setItem("compareVenues", JSON.stringify(updated));
  loadComparison();
}

function clearComparison() {
  localStorage.removeItem("compareVenues");
  loadComparison();
}

function yesNo(val) {
  return val
    ? `<span class="badge bg-success">Yes</span>`
    : `<span class="badge bg-secondary">No</span>`;
}

async function loadComparison() {
  const container = document.getElementById("compareContainer");
  const ids = getCompareList();

  if (!ids.length) {
    container.innerHTML = `
      <div class="card p-5 text-center">
        <h5 class="mb-2">No venues selected for comparison</h5>
        <p class="text-muted mb-3">Select 2 to 4 venues from the search page to compare them side by side.</p>
        <a href="/" class="btn btn-gold mx-auto" style="width: fit-content;">Browse Venues</a>
      </div>`;
    return;
  }

  container.innerHTML = `<div class="text-center py-4 text-muted">Loading comparison table...</div>`;
  const res = await fetch(`/api/venues/compare?ids=${ids.join(",")}`);
  const data = await res.json();
  const venues = data.venues || [];

  if (!venues.length) {
    clearComparison();
    return;
  }

  const headerCells = venues
    .map(
      (v) => `
      <th class="text-center" style="min-width: 220px;">
        <div class="fw-bold mb-1">${v.name}</div>
        <div class="small text-muted mb-2">${v.city}, ${v.state}</div>
        <div class="d-flex justify-content-center gap-1">
          <a href="/venues/${v.id}" class="btn btn-sm btn-navy">View</a>
          <button class="btn btn-sm btn-outline-danger" onclick="removeVenue(${v.id})">Remove</button>
        </div>
      </th>`
    )
    .join("");

  const rows = [
    ["Rental Price", (v) => `₹${Number(v.rental_price).toLocaleString("en-IN")}`],
    ["Veg Plate Price", (v) => `₹${Number(v.veg_plate_price).toLocaleString("en-IN")}`],
    ["Guest Capacity", (v) => `${v.min_guests} – ${v.max_guests}`],
    ["Space Type", (v) => v.venue_type.toUpperCase()],
    ["Parking", (v) => `${v.parking_capacity} vehicles`],
    ["Rooms", (v) => `${v.rooms_count} rooms`],
    ["AC Available", (v) => yesNo(v.has_ac)],
    ["Catering", (v) => yesNo(v.has_catering)],
    ["Decoration", (v) => yesNo(v.has_decoration)],
    ["Location", (v) => v.address],
    ["Facilities", (v) => (v.facilities.length ? v.facilities.join(", ") : "—")],
  ];

  const bodyRows = rows
    .map(
      ([label, fn]) => `
      <tr>
        <th class="bg-light">${label}</th>
        ${venues.map((v) => `<td class="text-center">${fn(v)}</td>`).join("")}
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <div class="card p-3">
      <div class="table-responsive">
        <table class="table table-bordered align-middle mb-0">
          <thead>
            <tr>
              <th style="min-width: 160px;">Feature</th>
              ${headerCells}
            </tr>
          </thead>
          <tbody>${bodyRows}</tbody>
        </table>
      </div>
    </div>`;
}

document.addEventListener("DOMContentLoaded", () => {
  loadComparison();
  document.getElementById("clearCompareBtn").addEventListener("click", clearComparison);
});