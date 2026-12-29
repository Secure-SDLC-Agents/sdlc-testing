import { createServer } from "node:http";
import { createApi } from "./api.js";
import { readConfig } from "./config.js";
import { createLoans } from "./loans.js";
import { createSignIn } from "./signin.js";

const { port, largestBody } = readConfig(process.env);
const api = createApi({ loans: createLoans(), signIn: createSignIn() });

createServer(async (request, response) => {
  const send = ({ status, body }) => response.writeHead(status, { "content-type": "application/json" }).end(JSON.stringify(body));
  try {
    let text = "";
    for await (const part of request) {
      text += part;
      if (text.length > largestBody) return send({ status: 413, body: { error: "too large" } });
    }
    const token = request.headers.authorization?.replace(/^Bearer /, "");
    send(api.handle({ method: request.method, path: request.url, token, body: text ? JSON.parse(text) : undefined }));
  } catch (error) {
    send(error instanceof SyntaxError ? { status: 400, body: { error: "no JSON" } } : { status: 500, body: { error: "something went wrong" } });
  }
}).listen(port);
