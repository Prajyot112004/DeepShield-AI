/**
 * DeepShield AI - API Communication Module
 */

export async function uploadAndAnalyze(file, runResnet = true, generateGradcam = true) {
  const form = new FormData();
  form.append("file", file);
  form.append("run_resnet", String(runResnet));
  form.append("generate_gradcam", String(generateGradcam));

  const response = await fetch("/api/v1/analyses", {
    method: "POST",
    body: form,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Analysis failed (${response.status})`);
  }

  return response.json();
}

export async function getAnalysisDetail(analysisId) {
  const response = await fetch(`/api/v1/analyses/${encodeURIComponent(analysisId)}`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to fetch analysis (${response.status})`);
  }
  return response.json();
}

export async function getAnalysesHistory(skip = 0, limit = 20, status = null) {
  let url = `/api/v1/analyses?skip=${skip}&limit=${limit}`;
  if (status) {
    url += `&status=${encodeURIComponent(status)}`;
  }

  const response = await fetch(url);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to fetch history (${response.status})`);
  }
  return response.json();
}

export async function verifyFileIntegrity(analysisId, file) {
  const form = new FormData();
  form.append("analysis_id", analysisId);
  form.append("file", file);

  const response = await fetch("/api/v1/verifications", {
    method: "POST",
    body: form,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Verification failed (${response.status})`);
  }
  return response.json();
}

export async function deleteAnalysis(analysisId) {
  const response = await fetch(`/api/v1/analyses/${encodeURIComponent(analysisId)}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Delete failed (${response.status})`);
  }
  return response.json();
}
