export type PackAssetType = "text" | "audio" | "video";
export type PackStatus = "queued" | "sent" | "error";

export interface PackDelivery {
  id: string;
  ticker: string;
  companyName: string;
  assets: PackAssetType[];
  status: PackStatus;
  date: string;
  phone: string;
  trigger: "manual" | "auto";
}
