import { AppErrorException, fromUnknown, parseHttpError } from "./errors";

export type Country = "IL" | "US" | "EU" | "CN" | "AUTO";

export type SourceLink = {
  id: string;
  name: string;
  category: string;
  url: string;
  official: boolean;
  notes: string;
  status: "live" | "deeplink" | "unavailable" | "paid";
};

export type DatasetHit = {
  dataset: string;
  label: string;
  records: Record<string, unknown>[];
  error?: string | null;
};

export type VehicleReport = {
  query: string;
  normalized: string;
  query_type: string;
  country: string;
  vehicle: Record<string, unknown> | null;
  registry_source: string | null;
  datasets: DatasetHit[];
  sources: SourceLink[];
  flags: { level: string; title: string; detail: string; action?: string }[];
  prompt: string;
  limitations: string[];
  fetched_at: string;
  stats?: {
    model_count?: number | null;
    model_year_count?: number | null;
    public_model_count?: number | null;
    is_public_fleet?: boolean | null;
    public_kind?: string | null;
    ownership_summary?: {
      timeline?: { from?: unknown; type?: unknown }[];
      had_lease?: boolean;
      had_rental?: boolean;
      had_dealer?: boolean;
    };
  };
  buyer_fields?: BuyerField[];
  buyer_summary?: BuyerSummary | null;
  similar_cars?: SimilarCar[];
  image?: VehicleImage | null;
  version?: string;
};

export type GuideLink = { name: string; url: string };
export type FieldGuide = { title: string; body: string; links: GuideLink[] };
export type BuyerField = {
  key: string;
  label: string;
  value?: string | null;
  found: boolean;
  group: "key" | "dry";
  guide?: FieldGuide | null;
};
export type MagazineCard = {
  title: string;
  summary: string;
  known_issues: string[];
  url: string;
  year_url?: string | null;
  source: string;
  fetched: boolean;
};
export type SimilarCar = {
  make: string;
  model: string;
  year?: number | null;
  fuel?: string | null;
  color?: string | null;
  category?: string | null;
  magazine_url?: string | null;
};
export type VehicleImage = {
  url: string;
  source: string;
  credit: string;
  matched_color: boolean;
};
export type BuyerSummary = {
  headline: string;
  blurb?: string;
  found: string[];
  missing: string[];
  risk_score: number;
  risk_label: string;
  test_days?: number | null;
  magazine?: MagazineCard | null;
  forum_url?: string | null;
  forum_name: string;
  ideas: string[];
  price_story?: string;
  insurance_story?: string;
  price_title?: string;
  yad2_url?: string | null;
  mot_price_url?: string | null;
  insurance_url?: string | null;
  levi_site_url?: string | null;
  levi_play_url?: string | null;
  levi_ios_url?: string | null;
};

export type LlmSettings = {
  provider: string;
  api_key: string;
  model: string;
  base_url: string;
};

function isApiDown(err: unknown): boolean {
  if (!(err instanceof AppErrorException)) {
    return err instanceof TypeError || /failed to fetch|econnrefused/i.test(String(err));
  }
  const e = err.appError;
  return (
    e.statusCode === 503 ||
    /8787|ה-API לא רץ|API לא רץ|econnrefused/i.test(`${e.title} ${e.message} ${e.raw || ""}`)
  );
}

async function apiJson<T>(url: string, init?: RequestInit): Promise<T> {
  const tries = /\/api\/(lookup|health|version)/.test(url) ? 5 : 1;
  let last: unknown;
  for (let i = 0; i < tries; i++) {
    try {
      const r = await fetch(url, init);
      if (!r.ok) throw new AppErrorException(await parseHttpError(r, url));
      return (await r.json()) as T;
    } catch (err) {
      last = err instanceof AppErrorException ? err : new AppErrorException(fromUnknown(err, url));
      if (i < tries - 1 && isApiDown(last)) {
        await new Promise((ok) => setTimeout(ok, 700 * (i + 1)));
        continue;
      }
      throw last;
    }
  }
  throw last;
}

export async function lookupVehicle(body: {
  query: string;
  country: Country;
  eu_country?: string;
  language: string;
}): Promise<VehicleReport> {
  return apiJson<VehicleReport>("/api/lookup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function chatVehicle(body: {
  query: string;
  country: Country;
  eu_country?: string;
  language: string;
  message: string;
  history: { role: string; content: string }[];
  settings: LlmSettings;
}): Promise<{ reply: string; prompt: string }> {
  return apiJson("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function fetchProviders(): Promise<
  Record<string, { label: string; default_model: string; auth: string }>
> {
  return apiJson("/api/providers");
}

const SETTINGS_KEY = "autoscope.settings";

export function loadSettings(): LlmSettings {
  try {
    return {
      provider: "openai",
      api_key: "",
      model: "",
      base_url: "",
      ...JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}"),
    };
  } catch {
    return { provider: "openai", api_key: "", model: "", base_url: "" };
  }
}

export function saveSettings(s: LlmSettings) {
  localStorage.setItem(SETTINGS_KEY, JSON.stringify(s));
}

export type AppVersion = {
  version: string;
  repo: string;
  git_available: boolean;
  is_repo: boolean;
  branch: string;
  local_sha: string | null;
  remote_sha: string | null;
  behind: number;
  update_available: boolean;
};

export function fetchVersion(): Promise<AppVersion> {
  return apiJson("/api/version");
}

export function runUpdate(): Promise<AppVersion & { ok: boolean; message: string; log?: string }> {
  return apiJson("/api/update", { method: "POST" });
}

export function runRestart(): Promise<{ ok: boolean; message: string }> {
  return apiJson("/api/restart", { method: "POST" });
}
