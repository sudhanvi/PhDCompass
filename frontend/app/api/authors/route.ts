const BASE = "https://api.openalex.org";
const AUTHOR_FIELDS = "id,display_name,orcid,works_count,cited_by_count,last_known_institutions,topics";

type OpenAlexInstitution = { id?: string; display_name?: string; country_code?: string; ror?: string; type?: string; };
type OpenAlexTopic = { id?: string; display_name?: string; score?: number };
type OpenAlexAuthor = { id?: string; display_name?: string; orcid?: string | null; works_count?: number; cited_by_count?: number; last_known_institutions?: OpenAlexInstitution[] | null; topics?: OpenAlexTopic[] | null; };

function normalizeAuthor(author: OpenAlexAuthor) {
  const institutions = author.last_known_institutions ?? [];
  return {
    openalex_id: author.id ?? null,
    full_name: author.display_name ?? "Unknown author",
    orcid: author.orcid ?? null,
    works_count: author.works_count ?? 0,
    cited_by_count: author.cited_by_count ?? 0,
    country_code: institutions.find((item) => item.country_code)?.country_code ?? null,
    institutions: institutions.map((item) => ({ openalex_id: item.id ?? null, name: item.display_name ?? null, country_code: item.country_code ?? null, ror: item.ror ?? null, type: item.type ?? null })),
    research_topics: (author.topics ?? []).slice(0, 8).map((topic) => ({ openalex_id: topic.id ?? null, name: topic.display_name ?? null, score: topic.score ?? null })),
    profile_url: author.id ?? null,
    source: "OpenAlex",
    recruitment_status: "unknown",
    recruitment_note: "OpenAlex does not provide verified PhD recruitment status.",
  };
}

async function requestOpenAlex(path: string, params: Record<string, string>) {
  const apiKey = process.env.OPENALEX_API_KEY;
  if (!apiKey) throw new Error("OPENALEX_API_KEY is not configured. Add your OpenAlex API key to the server environment.");
  const query = new URLSearchParams({ ...params, api_key: apiKey });
  if (process.env.OPENALEX_MAILTO) query.set("mailto", process.env.OPENALEX_MAILTO);
  const response = await fetch(`${BASE}/${path}?${query.toString()}`, { headers: { "User-Agent": "PhDCompass/0.4 (academic researcher discovery)" }, signal: AbortSignal.timeout(12000), next: { revalidate: 3600 } });
  if (!response.ok) { if (response.status === 404) throw new Error("NOT_FOUND"); throw new Error(`OpenAlex request failed with status ${response.status}`); }
  return response.json();
}

export async function GET(request: Request) {
  const input = new URL(request.url).searchParams;
  const search = (input.get("search") ?? "").trim();
  const countryCode = (input.get("country_code") ?? "").trim().toUpperCase();
  const perPage = Number(input.get("per_page") ?? "20");
  if (search.length < 2 || search.length > 120) return Response.json({ detail: "Search must contain between 2 and 120 characters." }, { status: 400 });
  if (!Number.isInteger(perPage) || perPage < 1 || perPage > 25) return Response.json({ detail: "per_page must be between 1 and 25." }, { status: 400 });
  if (countryCode && !/^[A-Z]{2}$/.test(countryCode)) return Response.json({ detail: "Use a two-letter country code, such as GB, US, IN or AU." }, { status: 400 });

  // Prefer the FastAPI service: it fetches OpenAlex and persists every returned researcher.
  const backend = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || new URL(request.url).origin;
  if (backend) {
    try {
      const params = new URLSearchParams({ search, per_page: String(perPage) });
      if (countryCode) params.set("country_code", countryCode);
      const response = await fetch(`${backend}/api/v1/discovery/openalex/authors?${params}`, { cache: "no-store", signal: AbortSignal.timeout(20000) });
      const body = await response.json().catch(() => ({}));
      return Response.json(body, { status: response.status });
    } catch (error) {
      console.error("PhDCompass backend discovery failed:", error);
      return Response.json({ detail: "Could not reach the PhDCompass API. Check NEXT_PUBLIC_API_URL and backend health." }, { status: 502 });
    }
  }

  try {
    const params: Record<string, string> = { search, "per-page": String(perPage), select: AUTHOR_FIELDS };
    if (countryCode) params.filter = `last_known_institutions.country_code:${countryCode}`;
    const data = await requestOpenAlex("authors", params) as { results?: OpenAlexAuthor[]; meta?: { count?: number } };
    const authors = data.results ?? [];
    return Response.json({ source: "OpenAlex", count: authors.length, total_count: data.meta?.count ?? null, results: authors.map(normalizeAuthor), notice: "Live OpenAlex discovery. Connect the PhDCompass backend to persist search results." });
  } catch (error) {
    console.error("OpenAlex author search failed:", error);
    const message = error instanceof Error ? error.message : "";
    return Response.json({ detail: message.includes("OPENALEX_API_KEY") ? message : "OpenAlex is temporarily unavailable. Please try again." }, { status: message.includes("OPENALEX_API_KEY") ? 503 : 502 });
  }
}
