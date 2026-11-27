// CampusConnect Runtime Configuration
// Dynamically fetches Cognito ID & Domain from backend /api/config (loaded from .env / Vercel env)

const isLocalHost = ["localhost", "127.0.0.1"].includes(window.location.hostname);

export const CONFIG = {
  APP_NAME: "CampusConnect",
  TAGLINE: "One Campus. Every Event. One Platform.",
  API_BASE_URL: window.CAMPUSCONNECT_API_URL || (isLocalHost ? "http://localhost:8000" : `${window.location.origin}/api`),
  COGNITO_DOMAIN: window.CAMPUSCONNECT_COGNITO_DOMAIN || "",
  COGNITO_CLIENT_ID: window.CAMPUSCONNECT_CLIENT_ID || "",
  OAUTH_SCOPES: "openid email profile",
  isLoaded: false,
};

export const IS_LOCAL_DEV = isLocalHost && !window.CAMPUSCONNECT_CLIENT_ID;

/**
 * Initializes runtime configuration by fetching environment variables from /api/config
 */
export async function initConfig() {
  if (CONFIG.isLoaded && CONFIG.COGNITO_CLIENT_ID && CONFIG.COGNITO_DOMAIN) return CONFIG;
  try {
    const res = await fetch(`${CONFIG.API_BASE_URL}/config`);
    if (res.ok) {
      const json = await res.json();
      if (json && json.data) {
        if (json.data.cognitoClientId) CONFIG.COGNITO_CLIENT_ID = json.data.cognitoClientId;
        if (json.data.cognitoDomain) CONFIG.COGNITO_DOMAIN = json.data.cognitoDomain;
      }
      if (CONFIG.COGNITO_CLIENT_ID && CONFIG.COGNITO_DOMAIN) {
        CONFIG.isLoaded = true;
      } else {
        console.error("/api/config missing fields:", json?.data);
      }
    } else {
      console.error("/api/config HTTP error:", res.status);
    }
  } catch (err) {
    console.warn("Could not fetch remote /config, using defaults", err);
  }
  return CONFIG;
}

// Auto-trigger config fetch in background
initConfig();

export function getBasePath() {
  const path = window.location.pathname;
  if (path.includes("/student/") || path.includes("/organizer/") || path.includes("/admin/")) {
    return "..";
  }
  return ".";
}
