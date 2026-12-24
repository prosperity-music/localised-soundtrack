export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const cors = {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
    };
    if (request.method === "OPTIONS") return new Response(null, { headers: cors });

    if (url.pathname === "/login") {
      if (!env.GITHUB_CLIENT_ID) {
        return new Response("GITHUB_CLIENT_ID secret not set on Worker.", { status: 500 });
      }
      const redirect = url.searchParams.get("redirect") || "";
      const cb = `${url.origin}/callback`;
      const gh = new URL("https://github.com/login/oauth/authorize");
      gh.searchParams.set("client_id", env.GITHUB_CLIENT_ID);
      gh.searchParams.set("redirect_uri", cb);
      gh.searchParams.set("scope", "public_repo");
      gh.searchParams.set("state", redirect);
      return Response.redirect(gh.toString(), 302);
    }

    if (url.pathname === "/callback") {
      const code = url.searchParams.get("code");
      const redirect = url.searchParams.get("state") || "/";
      if (!code) return new Response("Missing code", { status: 400 });
      const res = await fetch("https://github.com/login/oauth/access_token", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          client_id: env.GITHUB_CLIENT_ID,
          client_secret: env.GITHUB_CLIENT_SECRET,
          code,
        }),
      });
      const data = await res.json();
      if (!data.access_token) {
        return new Response(JSON.stringify(data), { status: 400, headers: { "Content-Type": "application/json" } });
      }
      const sep = redirect.includes("#") ? "&" : "#";
      const target = `${redirect}${sep}gh_token=${encodeURIComponent(data.access_token)}`;
      if (/^https?:\/\//i.test(redirect)) {
        return Response.redirect(target, 302);
      }
      return new Response(
        `<!doctype html><meta charset="utf-8"><body style="background:#0b0d12;color:#f3f5f8;font-family:sans-serif;padding:40px;text-align:center"><h3>GitHub Login Successful</h3><p>Chrome/Brave blocks redirects back to <code>file://</code>. Use <b>http://localhost:8765/</b> or your live HTTPS URL.</p></body>`,
        { headers: { "Content-Type": "text/html; charset=utf-8" } },
      );
    }

    return new Response("Localised Soundtrack OAuth Worker OK", { headers: cors });
  },
};
