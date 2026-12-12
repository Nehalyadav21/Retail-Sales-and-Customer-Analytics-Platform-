// Loads the dashboard payload from the FastAPI backend.
// Falls back to the bundled pipeline output when the API isn't running
// (and always uses it in the single-file demo build).
const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export async function loadSummary() {
  if (import.meta.env.MODE !== "demo") {
    try {
      const res = await fetch(`${API_BASE}/api/summary`);
      if (res.ok) return { data: await res.json(), source: "api" };
    } catch {
      /* fall through to bundled data */
    }
  }
  const data = (await import("./demoData.json")).default;
  return { data, source: "bundled" };
}
