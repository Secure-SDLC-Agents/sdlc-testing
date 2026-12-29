/** Settings from the environment. A wrong value stops the start. */
export function readConfig(environment) {
  const port = Number(environment.PORT ?? 8080);
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("PORT must be a number from 1 to 65535");
  const largestBody = Number(environment.LARGEST_BODY ?? 10_000);
  if (!Number.isInteger(largestBody) || largestBody < 100) throw new Error("LARGEST_BODY must be a number of at least 100");
  const peopleFile = environment.PEOPLE_FILE;
  if (!peopleFile) throw new Error("PEOPLE_FILE must name the file with the people");
  return { port, largestBody, peopleFile };
}
