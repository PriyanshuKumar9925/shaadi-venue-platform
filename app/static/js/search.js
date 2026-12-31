let currentPage = 1;

function getCompareList() {
  try {
    return JSON.parse(localStorage.getItem("compareVenues") || "[]");
  } catch {
    return [];
  }
}

function toggleCompare(venueId) {
  let list = getCompareList();
  if (list.includes(venueId)) {
    list = list.filter((id) => id !== venueId);
  } else if (list.length < 4) {
    list.push(venueId);
  } else {
    alert("You can compare up to 4 venues at a time.");
    return;
  }
  localStorage.setItem("compareVenues", JSON.stringify(list));
  updateCompareBadge();
  fetchVenues(currentPage);
}

function updateCompareBadge() {
  const el = document.getElementById("compareCount");
  if (el) el.textContent = getCompareList().length;
}

function buildQueryParams(page) {
  const params = new URLSearchParams();
  const q = document.getElementById("filterQ").value.trim();
  const city = document.getElementById("filterCity").value.trim();
  const guests = document.getElementById("filterGuests").value.trim();
  const minBudget = document.getElementById("filterMinBudget").value.trim();
  const maxBudget = document.getElementById("filterMaxBudget").value.trim();
  const venueType = document.getElementById("filterType").value;
  const sort = document.getElementById("filterSort").value;

  if (q) params.set("q", q);
  if (city) params.set("city", city);
  if (guests) params.set("guests", guests);
  if (minBudget) params.set("min_budget", minBudget);
  if (maxBudget) params.set("max_budget", maxBudget);
  if (venueType) params.set("venue_type", venueType);
  if (sort) params.set("sort", sort);

  if (document.getElementById("filterAC").checked) params.set("has_ac", "true");
  if (document.getElementById("filterCatering").checked) params.set("has_catering", "true");
  if (document.getElementById("filterDecoration").checked) params.set("has_decoration", "true");

  const minParking = document.getElementById("filterParking").value.trim();
  const minRooms = document.getElementById("filterRooms").value.trim();
  if (minParking) params.set("min_parking", minParking);
  if (minRooms) params.set("min_rooms", minRooms);

  const facilities = Array.from(document.querySelectorAll("input[name='facFilter']:checked")).map(
    (cb) => cb.value
  );
  if (facilities.length) params.set("facilities", facilities.join(","));

  params.set("page", page);
  return params.toString();
}

function tierBadge(tier) {
  if (tier === "premium_plus") return `<span class="badge bg-warning text-dark">PREMIUM+</span>`;
  if (tier === "premium") return `<span class="badge bg-primary">PREMIUM</span>`;
  return `<span class="badge bg-secondary">STANDARD</span>`;
}

async function fetchVenues(page = 1) {
  currentPage = page;
  const grid = document.getElementById("resultsGrid");
  const countEl = document.getElementById("resultsCount");
  grid.innerHTML = `<div class="col-12 text-center py-4 text-muted">Searching venues...</div>`;

  const res = await fetch(`/api/venues/search?${buildQueryParams(page)}`);
  const data = await res.json();
  const compareList = getCompareList();

  countEl.textContent = `${data.pagination.total} venue(s) found`;

  if (!data.venues.length) {
    grid.innerHTML = `<div class="col-12"><div class="card p-5 text-center text-muted">No matching venues found. Try loosening your filters.</div></div>`;
    renderPagination(data.pagination);
    return;
  }

  grid.innerHTML = data.venues
    .map((v) => {
      const img =
        v.cover_image ||
        "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?auto=format&fit=crop&w=800&q=70";
      const isAdded = compareList.includes(v.id);
      const budgetLabel =
        data.guests_used > 0 ? `Est. for ${data.guests_used} guests` : `Starting rental`;

      return `
      <div class="col-md-6 col-lg-4">
        <div class="card h-100 overflow-hidden">
          <img src="${img}" alt="${v.name}" style="height: 190px; object-fit: cover;">
          <div class="card-body d-flex flex-column">
            <div class="d-flex justify-content-between align-items-start mb-1">
              <h5 class="card-title mb-0">${v.name}</h5>
              ${tierBadge(v.listing_tier)}
            </div>
            <p class="text-muted small mb-2">${v.city}, ${v.state} · ${v.venue_type.toUpperCase()}</p>
            <div class="small mb-2">
              <strong>Capacity:</strong> ${v.min_guests}–${v.max_guests} guests<br>
              <strong>${budgetLabel}:</strong> ₹${Number(v.estimated_budget).toLocaleString("en-IN")}
            </div>
            <div class="mt-auto d-flex gap-2">
              <a href="/venues/${v.id}" class="btn btn-sm btn-navy flex-grow-1">View Details</a>
              <button class="btn btn-sm ${isAdded ? "btn-success" : "btn-outline-warning"}" onclick="toggleCompare(${v.id})">
                ${isAdded ? "Added" : "Compare"}
              </button>
            </div>
          </div>
        </div>
      </div>`;
    })
    .join("");

  renderPagination(data.pagination);
}

function renderPagination(p) {
  const nav = document.getElementById("paginationBar");
  if (!nav || p.pages <= 1) {
    if (nav) nav.innerHTML = "";
    return;
  }
  let html = "";
  if (p.has_prev) {
    html += `<li class="page-item"><button class="page-link" onclick="fetchVenues(${p.page - 1})">Prev</button></li>`;
  }
  for (let i = 1; i <= p.pages; i++) {
    html += `<li class="page-item ${i === p.page ? "active" : ""}"><button class="page-link" onclick="fetchVenues(${i})">${i}</button></li>`;
  }
  if (p.has_next) {
    html += `<li class="page-item"><button class="page-link" onclick="fetchVenues(${p.page + 1})">Next</button></li>`;
  }
  nav.innerHTML = html;
}

document.addEventListener("DOMContentLoaded", () => {
  updateCompareBadge();
  fetchVenues(1);

  document.getElementById("searchFilterForm").addEventListener("submit", (e) => {
    e.preventDefault();
    fetchVenues(1);
  });

  document.getElementById("resetFiltersBtn").addEventListener("click", () => {
    document.getElementById("searchFilterForm").reset();
    fetchVenues(1);
  });
});