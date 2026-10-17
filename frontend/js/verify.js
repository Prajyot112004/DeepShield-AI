import { verifyFileIntegrity } from "./api.js";
import { showToast, setSafeText, escapeHtml } from "./utils.js";

let selectedVerifyFile = null;

document.addEventListener("DOMContentLoaded", () => {
  const urlParams = new URLSearchParams(window.location.search);
  const prefillId = urlParams.get("id");

  const reportIdInput = document.getElementById("verify-report-id");
  const dropzone = document.getElementById("verify-dropzone");
  const fileInput = document.getElementById("verify-file-input");
  const fileNameDisplay = document.getElementById("verify-file-name");
  const submitBtn = document.getElementById("btn-verify-submit");
  const resultCard = document.getElementById("verify-result-card");

  if (prefillId && reportIdInput) {
    reportIdInput.value = prefillId;
  }

  if (!dropzone || !fileInput) return;

  dropzone.addEventListener("click", () => fileInput.click());

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFile(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFile(e.target.files[0]);
    }
  });

  function handleFile(file) {
    selectedVerifyFile = file;
    if (fileNameDisplay) {
      fileNameDisplay.textContent = `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
      fileNameDisplay.style.color = "var(--accent-cyan)";
    }
    checkReady();
  }

  if (reportIdInput) {
    reportIdInput.addEventListener("input", checkReady);
  }

  function checkReady() {
    const hasId = reportIdInput && reportIdInput.value.trim().length > 0;
    const hasFile = selectedVerifyFile !== null;
    if (submitBtn) {
      submitBtn.disabled = !(hasId && hasFile);
    }
  }

  if (submitBtn) {
    submitBtn.addEventListener("click", async () => {
      const reportId = reportIdInput.value.trim();
      if (!reportId || !selectedVerifyFile) {
        showToast("Please provide both a Report ID and the image file.", "error");
        return;
      }

      submitBtn.disabled = true;
      submitBtn.innerHTML = `<span class="spinner"></span> Verifying Hashes...`;

      try {
        const response = await verifyFileIntegrity(reportId, selectedVerifyFile);
        renderVerificationResult(response);
      } catch (err) {
        showToast(err.message || "Verification failed.", "error");
      } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = `Verify Integrity Against Ledger`;
      }
    });
  }

  function renderVerificationResult(data) {
    if (!resultCard) return;
    resultCard.style.display = "block";
    resultCard.scrollIntoView({ behavior: "smooth" });

    const banner = document.getElementById("result-banner");
    const title = document.getElementById("result-title");
    const desc = document.getElementById("result-desc");

    setSafeText("res-submitted-hash", data.submitted_sha256);
    setSafeText("res-recorded-hash", data.recorded_sha256 || "N/A");
    setSafeText("res-report-id", data.analysis_id);

    if (data.matched) {
      banner.className = "glass-panel";
      banner.style.borderLeft = "5px solid var(--color-real)";
      banner.style.background = "rgba(16, 185, 129, 0.08)";

      title.innerHTML = `<span style="color: var(--color-real); font-weight: 700; font-size: 1.2rem;">✓ Cryptographic Match Confirmed</span>`;
      desc.textContent = data.verification;
    } else {
      banner.className = "glass-panel";
      banner.style.borderLeft = "5px solid var(--color-fake)";
      banner.style.background = "rgba(239, 68, 68, 0.08)";

      title.innerHTML = `<span style="color: var(--color-fake); font-weight: 700; font-size: 1.2rem;">⚠ SHA-256 Digest Mismatch</span>`;
      desc.textContent = data.verification;
    }
  }
});
