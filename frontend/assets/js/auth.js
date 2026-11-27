// CampusConnect Cognito Hosted UI Authentication (OAuth2 Authorization Code + PKCE)
import { CONFIG, getBasePath, initConfig } from "./config.js";

const STORAGE_KEYS = {
  ACCESS_TOKEN: "cc_access_token",
  ID_TOKEN: "cc_id_token",
  REFRESH_TOKEN: "cc_refresh_token",
  EXPIRES_AT: "cc_expires_at",
  USER_PROFILE: "cc_user_profile",
  PKCE_VERIFIER: "cc_pkce_verifier",
  OAUTH_STATE: "cc_oauth_state",
};

function base64UrlEncode(buffer) {
  return btoa(String.fromCharCode(...new Uint8Array(buffer)))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
}

async function generatePkcePair() {
  const array = new Uint8Array(32);
  window.crypto.getRandomValues(array);
  const verifier = base64UrlEncode(array);
  const digest = await window.crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  const challenge = base64UrlEncode(digest);
  return { verifier, challenge };
}

function getRedirectUri() {
  const origin = window.location.origin;
  const path = window.location.pathname;
  const rootPrefix = path.includes("/frontend/") ? "/frontend" : "";
  return `${origin}${rootPrefix}/login.html`;
}

function getLogoutUri() {
  const origin = window.location.origin;
  const path = window.location.pathname;
  const rootPrefix = path.includes("/frontend/") ? "/frontend" : "";
  return `${origin}${rootPrefix}/index.html`;
}

export async function startLogin(isSignup = false) {
  await initConfig();
  if (!CONFIG.COGNITO_CLIENT_ID || !CONFIG.COGNITO_DOMAIN) {
    const missing = [
      !CONFIG.COGNITO_CLIENT_ID && "COGNITO_CLIENT_ID",
      !CONFIG.COGNITO_DOMAIN && "COGNITO_DOMAIN",
    ].filter(Boolean).join(", ");
    throw new Error(`Cognito not configured (missing: ${missing}). Check Vercel env vars and redeploy.`);
  }
  const { verifier, challenge } = await generatePkcePair();
  const state = base64UrlEncode(window.crypto.getRandomValues(new Uint8Array(16)));
  sessionStorage.setItem(STORAGE_KEYS.PKCE_VERIFIER, verifier);
  sessionStorage.setItem(STORAGE_KEYS.OAUTH_STATE, state);

  const endpoint = isSignup ? "signup" : "login";
  const params = new URLSearchParams({
    response_type: "code",
    client_id: CONFIG.COGNITO_CLIENT_ID,
    redirect_uri: getRedirectUri(),
    scope: CONFIG.OAUTH_SCOPES,
    code_challenge_method: "S256",
    code_challenge: challenge,
    state,
  });
  window.location.href = `${CONFIG.COGNITO_DOMAIN}/${endpoint}?${params.toString()}`;
}

export async function handleOAuthCallback(code, returnedState) {
  await initConfig();
  const expectedState = sessionStorage.getItem(STORAGE_KEYS.OAUTH_STATE);
  const verifier = sessionStorage.getItem(STORAGE_KEYS.PKCE_VERIFIER);
  if (!verifier || (expectedState && returnedState !== expectedState)) {
    throw new Error("Invalid OAuth state or missing PKCE verifier. Please try signing in again.");
  }

  const body = new URLSearchParams({
    grant_type: "authorization_code",
    client_id: CONFIG.COGNITO_CLIENT_ID,
    code,
    redirect_uri: getRedirectUri(),
    code_verifier: verifier,
  });

  const resp = await fetch(`${CONFIG.COGNITO_DOMAIN}/oauth2/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });
  if (!resp.ok) {
    throw new Error("Failed to exchange authorization code for tokens.");
  }

  const tokens = await resp.json();
  saveTokens(tokens);
  sessionStorage.removeItem(STORAGE_KEYS.PKCE_VERIFIER);
  sessionStorage.removeItem(STORAGE_KEYS.OAUTH_STATE);
  return tokens;
}

export function saveTokens(tokens) {
  if (tokens.access_token) localStorage.setItem(STORAGE_KEYS.ACCESS_TOKEN, tokens.access_token);
  if (tokens.id_token) localStorage.setItem(STORAGE_KEYS.ID_TOKEN, tokens.id_token);
  if (tokens.refresh_token) localStorage.setItem(STORAGE_KEYS.REFRESH_TOKEN, tokens.refresh_token);
  const expiresIn = Number(tokens.expires_in || 3600);
  localStorage.setItem(STORAGE_KEYS.EXPIRES_AT, String(Date.now() + expiresIn * 1000));
}

export function getAuthToken() {
  const token = localStorage.getItem(STORAGE_KEYS.ID_TOKEN) || localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN);
  const expiresAt = Number(localStorage.getItem(STORAGE_KEYS.EXPIRES_AT) || 0);
  if (!token || (expiresAt && Date.now() > expiresAt)) {
    return null;
  }
  return token;
}

export function decodeJwtPayload(token) {
  try {
    const payload = token.split(".")[1];
    const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(atob(normalized));
  } catch {
    return null;
  }
}

export function getCachedProfile() {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.USER_PROFILE);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setCachedProfile(profile) {
  localStorage.setItem(STORAGE_KEYS.USER_PROFILE, JSON.stringify(profile));
}

export function getCurrentUser() {
  const token = getAuthToken();
  if (!token) return null;
  const cached = getCachedProfile();
  if (cached) return cached;

  const claims = decodeJwtPayload(token);
  if (!claims) return null;
  const groups = Array.isArray(claims["cognito:groups"]) ? claims["cognito:groups"] : ["STUDENT"];
  let role = "STUDENT";
  if (groups.includes("ADMIN")) role = "ADMIN";
  else if (groups.includes("ORGANIZER")) role = "ORGANIZER";

  return {
    user_id: claims.sub,
    email: claims.email || "",
    name: claims.name || claims.email || "Campus User",
    role,
  };
}

export function loginAsLocalDev({ role = "STUDENT", name, email, department = "Computer Science" } = {}) {
  const upperRole = role.toUpperCase();
  const groupsMap = {
    ADMIN: ["ADMIN", "ORGANIZER", "STUDENT"],
    ORGANIZER: ["ORGANIZER", "STUDENT"],
    STUDENT: ["STUDENT"],
  };
  const sub = `local-${upperRole.toLowerCase()}-001`;
  const header = base64UrlEncode(new TextEncoder().encode(JSON.stringify({ alg: "none", typ: "JWT" })));
  const payload = base64UrlEncode(
    new TextEncoder().encode(
      JSON.stringify({
        sub,
        email: email || `${upperRole.toLowerCase()}@campusconnect.local`,
        name: name || `Local ${upperRole.charAt(0) + upperRole.slice(1).toLowerCase()}`,
        "cognito:groups": groupsMap[upperRole] || ["STUDENT"],
        "custom:department": department,
        "custom:student_id": `STU_${upperRole}`,
      })
    )
  );
  const token = `${header}.${payload}.local`;
  saveTokens({ id_token: token, access_token: token, expires_in: 86400 });
  localStorage.removeItem(STORAGE_KEYS.USER_PROFILE);
  return token;
}

export function isAuthenticated() {
  return Boolean(getAuthToken());
}

export function clearSession() {
  Object.values(STORAGE_KEYS).forEach((k) => {
    localStorage.removeItem(k);
    sessionStorage.removeItem(k);
  });
}

export function logout() {
  clearSession();
  if (CONFIG.COGNITO_CLIENT_ID && !CONFIG.COGNITO_CLIENT_ID.includes("YOUR_")) {
    const params = new URLSearchParams({
      client_id: CONFIG.COGNITO_CLIENT_ID,
      logout_uri: getLogoutUri(),
    });
    window.location.href = `${CONFIG.COGNITO_DOMAIN}/logout?${params.toString()}`;
  } else {
    window.location.href = `${getBasePath()}/index.html`;
  }
}

export function requireAuth(allowedRoles = []) {
  const user = getCurrentUser();
  if (!user) {
    window.location.href = `${getBasePath()}/login.html?next=${encodeURIComponent(window.location.href)}`;
    return null;
  }
  if (allowedRoles.length > 0 && !allowedRoles.includes(user.role)) {
    window.location.href = `${getBasePath()}/index.html`;
    return null;
  }
  return user;
}
