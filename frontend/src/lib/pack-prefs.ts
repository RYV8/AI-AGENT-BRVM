import type { UserPreferences } from "@/lib/auth";

export type PackLevel = "debutant" | "intermediaire" | "expert";
export type PackStyle = "concis" | "narratif" | "analytique";

export interface PackPrefs {
  riskProfile: string;
  whatsappNumber: string | null;
  whatsappConfirmed: boolean;
  autoSend: boolean;
  audioDuration: number;
  videoDuration: number;
  level: PackLevel;
  style: PackStyle;
}

export const DEFAULT_PACK_PREFS: PackPrefs = {
  riskProfile: "equilibre",
  whatsappNumber: null,
  whatsappConfirmed: false,
  autoSend: false,
  audioDuration: 3,
  videoDuration: 90,
  level: "intermediaire",
  style: "concis",
};

function normalizeLevel(value: string | null | undefined): PackLevel {
  if (value === "debutant" || value === "intermediaire" || value === "expert") {
    return value;
  }
  return DEFAULT_PACK_PREFS.level;
}

function normalizeStyle(value: string | null | undefined): PackStyle {
  if (value === "concis" || value === "narratif" || value === "analytique") {
    return value;
  }
  return DEFAULT_PACK_PREFS.style;
}

export function packPrefsFromAuth(preferences: UserPreferences | null | undefined): PackPrefs {
  if (!preferences) {
    return DEFAULT_PACK_PREFS;
  }

  return {
    riskProfile: preferences.risk_profile || DEFAULT_PACK_PREFS.riskProfile,
    whatsappNumber: preferences.whatsapp_number,
    whatsappConfirmed: preferences.whatsapp_confirmed,
    autoSend: preferences.auto_send,
    audioDuration: preferences.audio_duration,
    videoDuration: preferences.video_duration,
    level: normalizeLevel(preferences.level),
    style: normalizeStyle(preferences.style),
  };
}

export function packPrefsToAuthPayload(prefs: Partial<PackPrefs>): Partial<UserPreferences> {
  const payload: Partial<UserPreferences> = {};

  if ("riskProfile" in prefs && prefs.riskProfile !== undefined) {
    payload.risk_profile = prefs.riskProfile;
  }
  if ("autoSend" in prefs && prefs.autoSend !== undefined) {
    payload.auto_send = prefs.autoSend;
  }
  if ("audioDuration" in prefs && prefs.audioDuration !== undefined) {
    payload.audio_duration = prefs.audioDuration;
  }
  if ("videoDuration" in prefs && prefs.videoDuration !== undefined) {
    payload.video_duration = prefs.videoDuration;
  }
  if ("level" in prefs && prefs.level !== undefined) {
    payload.level = prefs.level;
  }
  if ("style" in prefs && prefs.style !== undefined) {
    payload.style = prefs.style;
  }

  return payload;
}

export const LEVEL_LABELS: Record<PackLevel, string> = {
  debutant: "Debutant",
  intermediaire: "Intermediaire",
  expert: "Expert",
};

export const STYLE_LABELS: Record<PackStyle, string> = {
  concis: "Concis",
  narratif: "Narratif",
  analytique: "Analytique",
};
