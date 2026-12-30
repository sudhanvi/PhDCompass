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

  // In a Vercel Services deployment, the public origin routes /api/v1/* to FastAPI.
  // NEXT_PUBLIC_API_URL remains available as an override for local or split deployments.
  const backend = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || new URL(request.url).origin;

  try {
    const response = await fetch(
      `${backend}/api/v1/discovery/openalex/authors/${encodeURIComponent(authorId)}?works_limit=${worksLimit}`,
      { cache: "no-store", signal: AbortSignal.timeout(20000) },
    );
    const body = await response.json().catch(() => ({}));
    return Response.json(body, { status: response.status });
  } catch (error) {
    console.error("PhDCompass backend profile request failed:", error);
    return Response.json(
      { detail: "Could not reach the PhDCompass API. Check the Vercel Services deployment and backend logs." },
      { status: 502 },
    );
  }
}
