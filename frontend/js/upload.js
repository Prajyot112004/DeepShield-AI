import { uploadAndAnalyze } from "./api.js";
import { showToast, formatBytes } from "./utils.js";

let selectedFile = null;
let currentPreviewUrl = null;

document.addEventListener("DOMContentLoaded", () => {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  const previewContainer = document.getElementById("preview-container");
  const previewImg = document.getElementById("preview-img");
  const previewName = document.getElementById("preview-name");
  const previewMeta = document.getElementById("preview-meta");
  const removeFileBtn = document.getElementById("btn-remove-file");
  const startAnalysisBtn = document.getElementById("btn-start-analysis");
  const resnetToggle = document.getElementById("toggle-resnet");
  const gradcamToggle = document.getElementById("toggle-gradcam");

  const progressSection = document.getElementById("progress-section");
  const progressMessage = document.getElementById("progress-message");
  const steps = [
    document.getElementById("step-1"),
    document.getElementById("step-2"),
    document.getElementById("step-3"),
    document.getElementById("step-4"),
  ];

  if (!dropzone || !fileInput) return;

  // Dropzone click triggers hidden file input
  dropzone.addEventListener("click", () => fileInput.click());

  // Drag-and-drop events
  ["dragenter", "dragover"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.add("dragover");
    });
  });

  ["dragleave", "drop"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.remove("dragover");
    });
  });

  dropzone.addEventListener("drop", (e) => {
    const dt = e.dataTransfer;
    const files = dt.files;
    if (files && files.length > 0) {
      handleFileSelected(files[0]);
    }
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFileSelected(e.target.files[0]);
    }
  });

  if (removeFileBtn) {
    removeFileBtn.addEventListener("click", () => {
      clearSelectedFile();
    });
  }

  function handleFileSelected(file) {
    // Validate format
    const validTypes = ["image/jpeg", "image/png", "image/webp"];
    if (!validTypes.includes(file.type) && !/\.(jpg|jpeg|png|webp)$/i.test(file.name)) {
      showToast("Unsupported file type. Please upload a JPEG, PNG, or WEBP image.", "error");
      return;
    }

    // Validate size (15 MB)
    if (file.size > 15 * 1024 * 1024) {
      showToast("File exceeds maximum allowed size of 15MB.", "error");
      return;
    }

    selectedFile = file;

    // Revoke previous object URL if any
    if (currentPreviewUrl) {
      URL.revokeObjectURL(currentPreviewUrl);
    }
    currentPreviewUrl = URL.createObjectURL(file);

    // Update Preview DOM
    if (previewImg) previewImg.src = currentPreviewUrl;
    if (previewName) previewName.textContent = file.name;
    if (previewMeta) previewMeta.textContent = `${formatBytes(file.size)} • ${file.type || "Image"}`;

    if (dropzone) dropzone.style.display = "none";
    if (previewContainer) previewContainer.style.display = "block";
    if (startAnalysisBtn) startAnalysisBtn.disabled = false;
  }

  function clearSelectedFile() {
    selectedFile = null;
    fileInput.value = "";
    if (currentPreviewUrl) {
      URL.revokeObjectURL(currentPreviewUrl);
      currentPreviewUrl = null;
    }
    if (previewContainer) previewContainer.style.display = "none";
    if (dropzone) dropzone.style.display = "block";
    if (startAnalysisBtn) startAnalysisBtn.disabled = true;
  }

  // Handle Scan Submission
  if (startAnalysisBtn) {
    startAnalysisBtn.addEventListener("click", async () => {
      if (!selectedFile) {
        showToast("Please choose an image to analyze first.", "error");
        return;
      }

      startAnalysisBtn.disabled = true;
      if (progressSection) progressSection.style.display = "block";
      progressSection.scrollIntoView({ behavior: "smooth" });

      const runResnet = resnetToggle ? resnetToggle.checked : true;
      const genGradcam = gradcamToggle ? gradcamToggle.checked : true;

      try {
        // Step 1: Uploading & Pre-Decode SHA-256 Hashing
        setStep(0, "Uploading image & calculating pre-decode SHA-256 digest...");

        // Fire API request
        const analysisPromise = uploadAndAnalyze(selectedFile, runResnet, genGradcam);

        // Step 2 & 3: Progressive simulation stages while request executes
        setTimeout(() => {
          setStep(1, "Running primary XceptionNet & ResNet-18 neural inference...");
        }, 800);

        setTimeout(() => {
          setStep(2, "Extracting forensic metadata, EXIF, and noise heuristics...");
        }, 1600);

        setTimeout(() => {
          setStep(3, "Synthesizing Grad-CAM attributions & PDF certificate...");
        }, 2400);

        const result = await analysisPromise;

        // Success: transition directly to results
        showToast("Analysis completed successfully!", "success");
        setTimeout(() => {
          window.location.href = `/results.html?id=${result.analysis_id}`;
        }, 600);

      } catch (err) {
        showToast(err.message || "Analysis request failed", "error", 6000);
        startAnalysisBtn.disabled = false;
        if (progressSection) progressSection.style.display = "none";
      }
    });
  }

  function setStep(index, message) {
    if (progressMessage) progressMessage.textContent = message;
    steps.forEach((step, i) => {
      if (!step) return;
      if (i < index) {
        step.className = "step-item completed";
      } else if (i === index) {
        step.className = "step-item active";
      } else {
        step.className = "step-item";
      }
    });
  }
});
