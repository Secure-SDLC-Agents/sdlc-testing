import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { createApi } from "./api.js";
import { readConfig } from "./config.js";
import { createListener } from "./http.js";
import { createLoans } from "./loans.js";
import { readPeople } from "./people.js";
import { createSignIn } from "./signin.js";

const { port, largestBody, peopleFile } = readConfig(process.env);
const signIn = createSignIn(readPeople(readFileSync(peopleFile, "utf8")));
createServer(createListener(createApi({ loans: createLoans(), signIn }), largestBody)).listen(port);
