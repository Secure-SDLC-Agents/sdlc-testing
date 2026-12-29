import { createServer } from "node:http";
import { createApi } from "./api.js";
import { readConfig } from "./config.js";
import { createListener } from "./http.js";
import { createLoans } from "./loans.js";
import { createSignIn } from "./signin.js";

const { port, largestBody } = readConfig(process.env);
createServer(createListener(createApi({ loans: createLoans(), signIn: createSignIn() }), largestBody)).listen(port);
