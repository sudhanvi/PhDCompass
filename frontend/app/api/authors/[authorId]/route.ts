const BASE = "https://api.openalex.org";
const AUTHOR_FIELDS = "id,display_name,orcid,works_count,cited_by_count,last_known_institutions,topics";
const WORK_FIELDS = "id,title,publication_year,publication_date,doi,type,authorships,primary_location,cited_by_count";

type Institution = { id?: string; display_name?: string; country_code?: string; ror?: string; type?: string };
type Topic = { id?: string; display_name?: string; score?: number };
type Author = {
  id?: string; display_name?: string; orcid?: string | null; works_count?: number; cited_by_count?: number;
  last_known_institutions?: Institution[] | null; topics?: Topic[] | null;
};
type Work = {
  id?: string; title?: string; publication_year?: number | null; publication_date?: string | null;
  doi?: string | null; type?: string | null; cited_by_count?: number;
  authorships?: { author?: { display_name?: string } | null }[] | null;
  primary_location?: { landing_page_url?: string | null; source?: { display_name?: string | null } | null } | null;
};

function normalizeAuthor(author: Author) {
  const institutions = author.last_known_institutions ?? [];
  return {
    openalex_id: author.id ?? null, full_name: author.display_name ?? "Unknown author",
    orcid: author.orcid ?? null, works_count: author.works_count ?? 0, cited_by_count: author.cited_by_count ?? 0,
    country_code: institutions.find((item) => item.country_code)?.country_code ?? null,
    institutions: institutions.map((item) => ({
      openalex_id: item.id ?? null, name: item.display_name ?? null, country_code: item.country_code ?? null,
      ror: item.ror ?? null, type: item.type ?? null,
    })),
    research_topics: (author.topics ?? []).slice(0, 8).map((topic) => ({
      openalex_id: topic.id ?? null, name: topic.display_name ?? null, score: topic.score ?? null,
    })),
    profile_url: author.id ?? null, source: "OpenAlex", recruitment_status: "unknown",
    recruitment_note: "OpenAlex does not provide verified PhD recruitment status.",
  };
}

async function requestOpenAlex(path: string, params: Record<string, string>) {
  const apiKey = process.env.OPENALEX_API_KEY;
  if (!apiKey) throw new Error("OPENALEX_API_KEY is not configured.");
  const query = new URLSearchParams({ ...params, api_key: apiKey });
  if (process.env.OPENALEX_MAILTO) query.set("mailto", process.env.OPENALEX_MAILTO);
  const response = await fetch(`${BASE}/${path}?${query.toString()}`, {
    headers: { "User-Agent": "PhDCompass/0.3 (academic researcher discovery)" },
    signal: AbortSignal.timeout(12000),
    next: { revalidate: 3600 },
  });
  if (!response.ok) {
    if (response.status === 404) throw new Error("NOT_FOUND");
    throw new Error(`OpenAlex request failed with status ${response.status}`);
  }
  return response.json();
}

export async function GET(
  request: Request,
  context: { params: Promise<{ authorId: string }> },
) {
  const { authorId } = await context.params;
  if (!/^A[0-9]+$/.test(authorId)) {
    return Response.json({ detail: "Invalid OpenAlex author ID." }, { status: 400 });
  }
  const input = new URL(request.url).searchParams;
  const worksLimit = Number(input.get("works_limit") ?? "10");
  if (!Number.isInteger(worksLimit) || worksLimit < 1 || worksLimit > 25) {
    return Response.json({ detail: "works_limit must be between 1 and 25." }, { status: 400 });
  }

  try {
    const common = process.env.OPENALEX_MAILTO ? { mailto: process.env.OPENALEX_MAILTO } : {};
    const author = await requestOpenAlex(`authors/${authorId}`, { select: AUTHOR_FIELDS, ...common }) as Author;
    const worksData = await requestOpenAlex("works", {
      filter: `author.id:${authorId}`, sort: "publication_date:desc",
      "per-page": String(worksLimit), select: WORK_FIELDS, ...common,
    }) as { results?: Work[] };
    const works = worksData.results ?? [];
    return Response.json({
      researcher: normalizeAuthor(author),
      recent_works: works.map((work) => {
        const location = work.primary_location ?? {};
        return {
          openalex_id: work.id ?? null,
          title: work.title ?? "Untitled work",
          publication_year: work.publication_year ?? null,
          publication_date: work.publication_date ?? null,
          doi: work.doi ?? null,
          work_type: work.type ?? null,
          cited_by_count: work.cited_by_count ?? 0,
          venue: location.source?.display_name ?? null,
          landing_page_url: location.landing_page_url ?? null,
          authors: (work.authorships ?? []).slice(0, 8).map((item) => item.author?.display_name).filter((name): name is string => Boolean(name)),
        };
      }),
      works_count_returned: works.length,
      source: "OpenAlex",
      notice: "Recent indexed works are research signals, not evidence that this researcher is accepting PhD students.",
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "";
    if (message === "NOT_FOUND") return Response.json({ detail: "Researcher not found in OpenAlex." }, { status: 404 });
    console.error("OpenAlex researcher profile failed:", error);
    return Response.json(
      { detail: message.includes("OPENALEX_API_KEY") ? message : "OpenAlex is temporarily unavailable. Please try again." },
      { status: message.includes("OPENALEX_API_KEY") ? 503 : 502 },
    );
  }
}
