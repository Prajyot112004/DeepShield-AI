import { getAnalysisDetail } from "./api.js";
import { showToast, formatDate, formatBytes, copyToClipboard, setSafeText, escapeHtml } from "./utils.js";

document.addEventListener("DOMContentLoaded", async () => {
  const urlParams = new URLSearchParams(window.location.search);
  const analysisId = urlParams.get("id");

  const loadingEl = document.getElementById("results-loading");
  const contentEl = document.getElementById("results-content");
  const errorEl = document.getElementById("results-error");

  if (!analysisId) {
    if (loadingEl) loadingEl.style.display = "none";
    if (errorEl) {
      errorEl.style.display = "block";
      setSafeText("error-message", "No Analysis ID specified in URL. Please start a new scan.");
    }
    return;
  }

  try {
    const data = await getAnalysisDetail(analysisId);
    renderResults(data);
    if (loadingEl) loadingEl.style.display = "none";
    if (contentEl) contentEl.style.display = "block";
  } catch (err) {
    if (loadingEl) loadingEl.style.display = "none";
    if (errorEl) {
      errorEl.style.display = "block";
      setSafeText("error-message", err.message || "Failed to load forensic analysis.");
    }
  }

  function renderResults(data) {
    const { file, neural, forensics, analysis_id, created_at, gradcam_url, report_url } = data;
    const primary = neural.primary;
    const secondary = neural.secondary;

    // 1. Report Metadata & Header
    setSafeText("report-id-text", analysis_id);
    setSafeText("report-date-text", formatDate(created_at));
    setSafeText("file-name-text", file.name);
    setSafeText("file-meta-text", `${formatBytes(file.size_bytes)} • ${file.width} x ${file.height} px • ${file.mime_type}`);
    setSafeText("file-hash-text", file.sha256);

    // Setup Copy Buttons
    const copyHashBtn = document.getElementById("btn-copy-hash");
    if (copyHashBtn) {
      copyHashBtn.addEventListener("click", () => copyToClipboard(file.sha256, copyHashBtn));
    }
    const copyIdBtn = document.getElementById("btn-copy-id");
    if (copyIdBtn) {
      copyIdBtn.addEventListener("click", () => copyToClipboard(analysis_id, copyIdBtn));
    }

    // PDF Download Link
    const downloadReportBtn = document.getElementById("btn-download-pdf");
    if (downloadReportBtn && report_url) {
      downloadReportBtn.setAttribute("href", report_url);
    }

    // 2. Primary Classification Verdict
    const verdictBanner = document.getElementById("verdict-banner");
    const verdictTitle = document.getElementById("verdict-title");
    const verdictSubtitle = document.getElementById("verdict-subtitle");
    const verdictBadge = document.getElementById("verdict-badge");

    const pred = primary.prediction.toLowerCase();
    if (pred === "fake") {
      if (verdictBadge) verdictBadge.className = "badge badge-fake";
      setSafeText("verdict-badge", "Deepfake Detected");
      if (verdictTitle) verdictTitle.innerHTML = `<span style="color: var(--color-fake);">High Manipulation Probability</span>`;
      if (verdictSubtitle) verdictSubtitle.textContent = `Primary XceptionNet detector flagged structural facial manipulation characteristics (${(primary.fake_probability * 100).toFixed(1)}% fake score).`;
    } else if (pred === "real") {
      if (verdictBadge) verdictBadge.className = "badge badge-real";
      setSafeText("verdict-badge", "Authentic Characteristics");
      if (verdictTitle) verdictTitle.innerHTML = `<span style="color: var(--color-real);">Authentic Indicators Predominant</span>`;
      if (verdictSubtitle) verdictSubtitle.textContent = `Primary XceptionNet detector found patterns consistent with authentic photography (${(primary.real_probability * 100).toFixed(1)}% authenticity score).`;
    } else {
      if (verdictBadge) verdictBadge.className = "badge badge-inconclusive";
      setSafeText("verdict-badge", "Inconclusive / Borderline");
      if (verdictTitle) verdictTitle.innerHTML = `<span style="color: var(--color-inconclusive);">Ambiguous Model Boundary</span>`;
      if (verdictSubtitle) verdictSubtitle.textContent = `Prediction falls within the calibrated margin of uncertainty (${(primary.fake_probability * 100).toFixed(1)}% fake score). Preserves safety against false accusations.`;
    }

    // 3. Primary Detector Details
    setSafeText("primary-model-name", primary.model);
    setSafeText("primary-model-version", primary.version);
    setSafeText("primary-pred-val", primary.prediction.toUpperCase());
    setSafeText("primary-fake-pct", `${(primary.fake_probability * 100).toFixed(1)}%`);
    setSafeText("primary-real-pct", `${(primary.real_probability * 100).toFixed(1)}%`);

    const primaryGaugeFill = document.getElementById("primary-gauge-fill");
    if (primaryGaugeFill) {
      const pct = (primary.fake_probability * 100).toFixed(1);
      primaryGaugeFill.style.width = `${pct}%`;
      primaryGaugeFill.className = `gauge-fill gauge-fill-${pred}`;
    }

    // 4. Secondary Detector Details
    const secondaryCard = document.getElementById("secondary-card");
    if (secondary && secondaryCard) {
      secondaryCard.style.display = "block";
      setSafeText("secondary-model-name", secondary.model);
      setSafeText("secondary-pred-val", secondary.prediction.toUpperCase());
      setSafeText("secondary-fake-pct", `${(secondary.fake_probability * 100).toFixed(1)}%`);

      const secondaryGaugeFill = document.getElementById("secondary-gauge-fill");
      if (secondaryGaugeFill) {
        const s_pred = secondary.prediction.toLowerCase();
        secondaryGaugeFill.style.width = `${(secondary.fake_probability * 100).toFixed(1)}%`;
        secondaryGaugeFill.className = `gauge-fill gauge-fill-${s_pred}`;
      }

      // Agreement Status
      const agreementBadge = document.getElementById("agreement-badge");
      if (agreementBadge) {
        if (neural.agreement === true) {
          agreementBadge.className = "badge badge-real";
          agreementBadge.textContent = "Models Agree";
        } else {
          agreementBadge.className = "badge badge-inconclusive";
          agreementBadge.textContent = "Models Disagree";
        }
      }
    } else if (secondaryCard) {
      secondaryCard.style.display = "none";
    }

    // 5. Grad-CAM Visualization
    const gradcamWrapper = document.getElementById("gradcam-wrapper");
    const gradcamImg = document.getElementById("gradcam-img");
    if (gradcam_url && gradcamImg) {
      gradcamImg.src = gradcam_url;
      gradcamWrapper.style.display = "block";
    } else if (gradcamWrapper) {
      gradcamWrapper.style.display = "none";
    }

    // 6. Forensic Metadata Findings
    const findingsList = document.getElementById("findings-list");
    if (findingsList) {
      findingsList.innerHTML = "";
      if (forensics.findings && forensics.findings.length > 0) {
        forensics.findings.forEach((f) => {
          const card = document.createElement("div");
          card.className = `finding-card severity-${escapeHtml(f.severity)}`;
          card.innerHTML = `
            <div class="finding-title">
              <span>${escapeHtml(f.title)}</span>
              <span class="badge badge-info" style="font-size: 0.7rem;">${escapeHtml(f.severity.toUpperCase())}</span>
            </div>
            <div class="finding-desc">${escapeHtml(f.description)}</div>
            ${f.evidence ? `<div class="finding-evidence">Observation: ${escapeHtml(f.evidence)}</div>` : ""}
          `;
          findingsList.appendChild(card);
        });
      } else {
        findingsList.innerHTML = `<p class="text-muted">No anomalous metadata or compression markers discovered.</p>`;
      }
    }

    // 7. Verify shortcut link
    const verifyShortcut = document.getElementById("link-verify-shortcut");
    if (verifyShortcut) {
      verifyShortcut.href = `/verify.html?id=${encodeURIComponent(analysis_id)}`;
    }
  }
});
