// CampusConnect Runtime Configuration
// Update COGNITO_DOMAIN and COGNITO_CLIENT_ID after deploying CloudFormation stack
const DEFAULT_COGNITO_CLIENT_ID = "69f9c6b3-ec50-470e-81e8-8a4f510f3689";

const isLocalHost = ["localhost", "127.0.0.1"].includes(window.location.hostname);
export const IS_LOCAL_DEV = isLocalHost && DEFAULT_COGNITO_CLIENT_ID.includes("YOUR_");

export const CONFIG = {
  APP_NAME: "CampusConnect",
  TAGLINE: "One Campus. Every Event. One Platform.",
  API_BASE_URL: window.CAMPUSCONNECT_API_URL || (IS_LOCAL_DEV ? "http://localhost:8000" : `${window.location.origin}/api`),
  COGNITO_DOMAIN: window.CAMPUSCONNECT_COGNITO_DOMAIN || "https://campusconnect-auth-dev.auth.ap-southeast-2.amazoncognito.com",
  COGNITO_CLIENT_ID: window.CAMPUSCONNECT_CLIENT_ID || DEFAULT_COGNITO_CLIENT_ID,
  OAUTH_SCOPES: "openid email profile",
};

export function getBasePath() {
  const path = window.location.pathname;
  if (path.includes("/student/") || path.includes("/organizer/") || path.includes("/admin/")) {
    return "..";
  }
  return ".";
}
