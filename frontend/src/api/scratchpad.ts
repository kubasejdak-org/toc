import { request } from "./client";

export interface Scratchpad {
  body: string;
  updated_at: string | null;
  revision: string;
}

export const getScratchpad = () => request<Scratchpad>("/scratchpad");
export const saveScratchpad = (body: string, revision: string) =>
  request<Scratchpad>("/scratchpad", { method: "PUT", body: { body }, revision });
