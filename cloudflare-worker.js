const API = "https://www.easyscholar.cc/open/getPublicationRank";
const DEFAULT_ALLOWED_ORIGIN = "https://shzzzayys.github.io";

function corsHeaders(request, env) {
  const origin = request.headers.get("Origin") || "";
  const configured = env.ALLOWED_ORIGIN || DEFAULT_ALLOWED_ORIGIN;
  const allowedOrigins = new Set(
    configured
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean)
  );

  let allowOrigin = configured.split(",")[0].trim() || DEFAULT_ALLOWED_ORIGIN;
  if (
    allowedOrigins.has(origin) ||
    origin.startsWith("http://127.0.0.1:") ||
    origin.startsWith("http://localhost:")
  ) {
    allowOrigin = origin;
  }

  return {
    "Access-Control-Allow-Origin": allowOrigin,
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Max-Age": "86400",
  };
}

function jsonResponse(request, env, status, payload, extraHeaders = {}) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      ...corsHeaders(request, env),
      "Content-Type": "application/json; charset=utf-8",
      ...extraHeaders,
    },
  });
}

async function fetchRank(request, env, url) {
  const name = (url.searchParams.get("name") || "").trim();
  const key = (env.EASYSCHOLAR_KEY || url.searchParams.get("key") || "").trim();

  if (!name) {
    return jsonResponse(request, env, 400, {
      code: 400,
      msg: "缺少 name 参数（刊名）",
    });
  }

  if (!key) {
    return jsonResponse(request, env, 400, {
      code: 400,
      msg: "缺少 secret key（请设置 Cloudflare Worker Secret: EASYSCHOLAR_KEY）",
    });
  }

  const upstream = new URL(API);
  upstream.searchParams.set("secretKey", key);
  upstream.searchParams.set("publicationName", name);

  try {
    const cache = caches.default;
    const cacheKey = new Request(
      `https://journal-query-cache/rank?name=${encodeURIComponent(name.toLowerCase())}`
    );
    const cached = await cache.match(cacheKey);
    if (cached) {
      return new Response(cached.body, {
        status: cached.status,
        headers: {
          ...corsHeaders(request, env),
          "Content-Type": "application/json; charset=utf-8",
          "X-Cache": "HIT",
        },
      });
    }

    const upstreamRes = await fetch(upstream.toString(), {
      headers: { "User-Agent": "journalquery-worker" },
      cf: { cacheTtl: 86400, cacheEverything: true },
    });
    const body = await upstreamRes.text();
    const response = new Response(body, {
      status: upstreamRes.ok ? 200 : upstreamRes.status,
      headers: {
        ...corsHeaders(request, env),
        "Content-Type":
          upstreamRes.headers.get("Content-Type") || "application/json; charset=utf-8",
        "Cache-Control": "public, max-age=86400",
        "X-Cache": "MISS",
      },
    });

    if (upstreamRes.ok) {
      await cache.put(cacheKey, response.clone());
    }
    return response;
  } catch (error) {
    return jsonResponse(request, env, 502, {
      code: 502,
      msg: `上游请求失败: ${error.message}`,
    });
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === "OPTIONS") {
      return new Response(null, {
        status: 204,
        headers: corsHeaders(request, env),
      });
    }

    if (request.method !== "GET") {
      return jsonResponse(request, env, 405, {
        code: 405,
        msg: "method not allowed",
      });
    }

    if (url.pathname === "/") {
      return jsonResponse(request, env, 200, {
        code: 200,
        msg: "journal-query easyScholar proxy ok",
        usage: "/rank?name=Nature",
      });
    }

    if (url.pathname !== "/rank") {
      return jsonResponse(request, env, 404, {
        code: 404,
        msg: "not found, use /rank?name=...",
      });
    }

    return fetchRank(request, env, url);
  },
};
