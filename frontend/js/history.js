import { getAnalysesHistory, deleteAnalysis } from "./api.js";
import { showToast, formatDate, formatBytes, escapeHtml } from "./utils.js";

let currentSkip = 0;
const limit = 15;
let currentStatus = null;

document.addEventListener("DOMContentLoaded", () => {
  const tableBody = document.getElementById("history-table-body");
  const filterStatus = document.getElementById("filter-status");
  const prevBtn = document.getElementById("btn-prev-page");
  const nextBtn = document.getElementById("btn-next-page");
  const pageIndicator = document.getElementById("page-indicator");
  const emptyState = document.getElementById("history-empty");

  if (!tableBody) return;

  loadHistory();

  if (filterStatus) {
    filterStatus.addEventListener("change", (e) => {
      currentStatus = e.target.value || null;
      currentSkip = 0;
      loadHistory();
    });
  }

  if (prevBtn) {
    prevBtn.addEventListener("click", () => {
      if (currentSkip >= limit) {
        currentSkip -= limit;
        loadHistory();
      }
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener("click", () => {
      currentSkip += limit;
      loadHistory();
    });
  }

  async function loadHistory() {
    tableBody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding: 2rem;"><span class="spinner"></span> Loading analysis history...</td></tr>`;

    try {
      const data = await getAnalysesHistory(currentSkip, limit, currentStatus);
      renderTable(data);
    } catch (err) {
      showToast(err.message || "Failed to load history", "error");
      tableBody.innerHTML = `<tr><td colspan="6" style="text-align:center; color: var(--color-fake); padding: 2rem;">Error loading history records.</td></tr>`;
    }
  }

  function renderTable(data) {
    tableBody.innerHTML = "";
    const items = data.items || [];
    const total = data.total || 0;

    if (items.length === 0) {
      if (emptyState) emptyState.style.display = "block";
      if (pageIndicator) pageIndicator.textContent = "0 of 0";
      if (prevBtn) prevBtn.disabled = true;
      if (nextBtn) nextBtn.disabled = true;
      return;
    }

    if (emptyState) emptyState.style.display = "none";

    const currentPage = Math.floor(currentSkip / limit) + 1;
    const totalPages = Math.ceil(total / limit) || 1;
    if (pageIndicator) pageIndicator.textContent = `Page ${currentPage} of ${totalPages} (${total} total)`;

    if (prevBtn) prevBtn.disabled = currentSkip === 0;
    if (nextBtn) nextBtn.disabled = currentSkip + limit >= total;

    items.forEach((item) => {
      const tr = document.createElement("tr");

      const pred = (item.primary_prediction || "inconclusive").toLowerCase();
      let badgeClass = "badge-inconclusive";
      if (pred === "fake") badgeClass = "badge-fake";
      if (pred === "real") badgeClass = "badge-real";

      const probText = item.primary_fake_probability !== null && item.primary_fake_probability !== undefined
        ? `${(item.primary_fake_probability * 100).toFixed(1)}% Fake`
        : "N/A";

      tr.innerHTML = `
        <td>
          <div style="font-weight: 600;">${escapeHtml(item.original_filename)}</div>
          <div style="font-size: 0.75rem; color: var(--text-muted); font-family: var(--font-family-mono);">${item.id.substring(0, 8)}...</div>
        </td>
        <td>${formatDate(item.created_at)}</td>
        <td>
          <span class="badge ${badgeClass}">${escapeHtml(item.primary_prediction || "N/A")}</span>
          <div style="font-size: 0.75rem; color: var(--text-secondary); margin-top: 2px;">${probText}</div>
        </td>
        <td>
          <div style="font-size: 0.82rem;">${item.secondary_prediction ? escapeHtml(item.secondary_prediction.toUpperCase()) : "Not run"}</div>
          ${item.model_agreement !== null && item.model_agreement !== undefined ? `
            <div style="font-size: 0.72rem; color: ${item.model_agreement ? 'var(--color-real)' : 'var(--color-inconclusive)'};">
              ${item.model_agreement ? '✓ Agreed' : '⚠ Disagreed'}
            </div>
          ` : ""}
        </td>
        <td style="font-family: var(--font-family-mono); font-size: 0.75rem;">
          ${item.sha256.substring(0, 16)}...
        </td>
        <td>
          <div style="display: flex; gap: 0.4rem;">
            <a href="/results.html?id=${encodeURIComponent(item.id)}" class="btn btn-secondary btn-sm" title="View Full Report">View</a>
            <a href="/api/v1/analyses/${encodeURIComponent(item.id)}/report" class="btn btn-secondary btn-sm" title="Download PDF Certificate">PDF</a>
            <button class="btn btn-danger btn-sm btn-delete-row" data-id="${escapeHtml(item.id)}" title="Delete Scan">Delete</button>
          </div>
        </td>
      `;

      // Attach Delete Listener
      const delBtn = tr.querySelector(".btn-delete-row");
      if (delBtn) {
        delBtn.addEventListener("click", async () => {
          if (confirm(`Are you sure you want to delete analysis record ${item.id.substring(0, 8)}? This will remove all associated visual files.`)) {
            try {
              await deleteAnalysis(item.id);
              showToast("Analysis deleted successfully.", "success");
              loadHistory();
            } catch (e) {
              showToast(e.message || "Failed to delete record", "error");
            }
          }
        });
      }

      tableBody.appendChild(tr);
    });
  }
});
