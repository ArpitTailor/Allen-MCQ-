const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

const STORAGE_KEYS = {
  TOKEN: "ak_mcq_token",
  CLIENT_ID: "ak_mcq_client_id",
  USER: "ak_mcq_user",
  OFFLINE_QUESTIONS: "ak_mcq_offline_questions_v1",
  OFFLINE_EXPLANATIONS: "ak_mcq_offline_explanations_v1",
};

function getClientId() {
  let cid = localStorage.getItem(STORAGE_KEYS.CLIENT_ID);
  if (!cid) {
    cid = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}_${Math.random().toString(36).slice(2, 10)}`);
    localStorage.setItem(STORAGE_KEYS.CLIENT_ID, cid);
  }
  return cid;
}

export function getAuthToken() {
  return localStorage.getItem(STORAGE_KEYS.TOKEN) || "";
}

export function setAuthSession(token, user) {
  if (token) localStorage.setItem(STORAGE_KEYS.TOKEN, token);
  if (user) localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem(STORAGE_KEYS.TOKEN);
  localStorage.removeItem(STORAGE_KEYS.USER);
}

export function getSavedUser() {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.USER);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function cacheQuestionsOffline(questions) {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.OFFLINE_QUESTIONS);
    const existing = raw ? JSON.parse(raw) : {};
    for (const q of questions) {
      if (q?.question_uid) existing[q.question_uid] = q;
    }
    const keys = Object.keys(existing);
    if (keys.length > 250) {
      for (const k of keys.slice(0, keys.length - 250)) {
        delete existing[k];
      }
    }
    localStorage.setItem(STORAGE_KEYS.OFFLINE_QUESTIONS, JSON.stringify(existing));
  } catch {
    // ignore storage quota errors
  }
}

export function getOfflineCachedQuestions() {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.OFFLINE_QUESTIONS);
    return raw ? Object.values(JSON.parse(raw)) : [];
  } catch {
    return [];
  }
}

export function cacheExplanationOffline(questionUid, payload) {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.OFFLINE_EXPLANATIONS);
    const existing = raw ? JSON.parse(raw) : {};
    existing[questionUid] = payload;
    localStorage.setItem(STORAGE_KEYS.OFFLINE_EXPLANATIONS, JSON.stringify(existing));
  } catch {
    // ignore storage quota errors
  }
}

export function getOfflineExplanation(questionUid) {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.OFFLINE_EXPLANATIONS);
    const existing = raw ? JSON.parse(raw) : {};
    return existing[questionUid] || null;
  } catch {
    return null;
  }
}

async function request(path, options = {}) {
  const headers = {
    "X-Client-Id": getClientId(),
    ...(options.headers || {}),
  };

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const token = getAuthToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || `Request failed with status ${res.status}`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request("/health"),

  ensureGuestSession: async () => {
    const saved = getSavedUser();
    if (getAuthToken() && saved) return { user: saved, access_token: getAuthToken() };
    const data = await request("/auth/guest", {
      method: "POST",
      body: JSON.stringify({ guest_id: saved?.user_id || null }),
    });
    setAuthSession(data.access_token, data.user);
    return data;
  },

  register: async (payload) => {
    const data = await request("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setAuthSession(data.access_token, data.user);
    return data;
  },

  login: async (payload) => {
    const data = await request("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setAuthSession(data.access_token, data.user);
    return data;
  },

  uploadPdf: (file, autoProcess = true) => {
    const form = new FormData();
    form.append("file", file);
    form.append("auto_process", String(autoProcess));
    return request("/pdf/upload", { method: "POST", body: form });
  },

  processPdf: (payload = {}) =>
    request("/pdf/process", { method: "POST", body: JSON.stringify(payload) }),

  pdfStatus: (documentId = "") =>
    request(documentId ? `/pdf/status/${documentId}` : "/pdf/status"),

  getTopics: (category = "all") =>
    request(`/topics?category=${encodeURIComponent(category)}`),

  getFolders: () => request("/folders"),

  getChapters: () => request("/chapters"),

  generateBatch: (payload) =>
    request("/mcq/generate", { method: "POST", body: JSON.stringify(payload) }),

  getQuestions: async (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") {
        query.set(k, String(v));
      }
    });
    const data = await request(`/mcq/questions?${query.toString()}`);
    if (data.questions?.length) {
      cacheQuestionsOffline(data.questions);
    }
    return data;
  },

  submitAnswer: async (payload) => {
    const data = await request("/mcq/answer", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    if (payload.question_uid && data.explanation) {
      cacheExplanationOffline(payload.question_uid, data);
    }
    return data;
  },

  getExplanation: async (questionUid) => {
    try {
      const data = await request(`/mcq/explanation?question_uid=${encodeURIComponent(questionUid)}`);
      cacheExplanationOffline(questionUid, data);
      return data;
    } catch (err) {
      const cached = getOfflineExplanation(questionUid);
      if (cached) return cached;
      throw err;
    }
  },

  submitTest: (payload) =>
    request("/mcq/submit", { method: "POST", body: JSON.stringify(payload) }),

  getResults: (attemptId = "") =>
    request(attemptId ? `/mcq/results?attempt_id=${encodeURIComponent(attemptId)}` : "/mcq/results"),

  getProgress: () => request("/user/progress"),

  getHistory: (limit = 25) => request(`/user/history?limit=${limit}`),

  getPractised: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") {
        query.set(k, String(v));
      }
    });
    return request(`/user/practised?${query.toString()}`);
  },
};

