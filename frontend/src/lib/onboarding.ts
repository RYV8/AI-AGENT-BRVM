export const ONBOARDING_STORAGE_KEY = "brvm.onboarding.v2";
export const ONBOARDING_OPEN_EVENT = "brvm:onboarding:open";

export function hasSeenOnboarding() {
  if (typeof window === "undefined") return true;
  return window.localStorage.getItem(ONBOARDING_STORAGE_KEY) !== null;
}

export function markOnboardingSeen() {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(ONBOARDING_STORAGE_KEY, "1");
}

export function resetOnboarding() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(ONBOARDING_STORAGE_KEY);
}

export function openOnboarding() {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new Event(ONBOARDING_OPEN_EVENT));
}
