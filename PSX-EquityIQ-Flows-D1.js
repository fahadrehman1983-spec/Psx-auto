const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, PUT, OPTIONS",
  "Access-Control-Allow-Headers": "Authorization, Content-Type",
};
const json = (data, status = 200) =>
  Response.json(data, { status, headers: { ...CORS, "Cache-Control": "no-store" } });

export default {
  async fetch(request, env) {
    try {
      const path = new URL(request.url).pathname;
      if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
      if (path === "/") return json({ status: "online", service: "PSX Equity IQ Flows API" });
      if (path === "/test-db") {
        await env.DB.prepare("SELECT 1").first();
        return json({ status: "success", database: "connected" });
      }
      if (path !== "/flows") return json({ error: "Endpoint not found" }, 404);
      if (!env.ADMIN_KEY || request.headers.get("Authorization") !== "Bearer " + env.ADMIN_KEY)
        return json({ error: "Wrong or missing key" }, 401);

      await env.DB.prepare(
        "CREATE TABLE IF NOT EXISTS flows (id INTEGER PRIMARY KEY, data TEXT NOT NULL, saved_at TEXT NOT NULL)"
      ).run();

      if (request.method === "GET") {
        const row = await env.DB.prepare("SELECT data, saved_at FROM flows WHERE id = 1").first();
        return row ? json(row) : json({ error: "Nothing saved yet" }, 404);
      }
      if (request.method === "PUT") {
        const data = await request.text();
        if (data.length > 900000) return json({ error: "Data too large" }, 413);
        JSON.parse(data); // reject anything that is not JSON
        const savedAt = new Date().toISOString();
        await env.DB.prepare(
          "INSERT OR REPLACE INTO flows (id, data, saved_at) VALUES (1, ?, ?)"
        ).bind(data, savedAt).run();
        return json({ status: "saved", saved_at: savedAt });
      }
      return json({ error: "Method not allowed" }, 405);
    } catch (error) {
      return json({ error: error.message }, 500);
    }
  },
};
