/** Turns an HTTP request into a call of the API, and its answer into an HTTP response. */
export function createListener(api, largestBody) {
  return async (request, response) => {
    const send = ({ status, body }) => response.writeHead(status, { "content-type": "application/json" }).end(JSON.stringify(body));
    try {
      const parts = [];
      let size = 0;
      for await (const part of request) {
        size += part.length;
        if (size > largestBody) return send({ status: 413, body: { error: "too large" } });
        parts.push(part);
      }
      const token = request.headers.authorization?.replace(/^Bearer /, "");
      const body = size ? JSON.parse(Buffer.concat(parts).toString("utf8")) : undefined;
      send(api.handle({ method: request.method, path: request.url, token, body }));
    } catch (error) {
      send(error instanceof SyntaxError ? { status: 400, body: { error: "no JSON" } } : { status: 500, body: { error: "something went wrong" } });
    }
  };
}
