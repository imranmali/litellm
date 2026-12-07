import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execute = promisify(execFile);

export async function cliToken(baseUrl: string, signal: AbortSignal): Promise<string> {
  signal.throwIfAborted();
  const timeout = AbortSignal.timeout(30_000);
  const result = await execute("lite", ["--base-url", baseUrl, "auth", "print-token"], {
    signal: AbortSignal.any([signal, timeout]),
    maxBuffer: 64 * 1024,
    windowsHide: true,
  }).catch((error: NodeJS.ErrnoException) => {
    signal.throwIfAborted();
    if (timeout.aborted) {
      throw new Error("LiteLLM CLI timed out obtaining a credential. Check the gateway connection and try again.");
    }
    if (error.code === "ENOENT") {
      throw new Error("Install the LiteLLM CLI and make lite available on the VS Code extension host's PATH.");
    }
    throw new Error("LiteLLM CLI could not obtain a credential. Run lite --base-url <gateway-url> login --pkce for this gateway.");
  });
  const token = result.stdout.replace(/\r?\n$/, "");
  if (!/^[A-Za-z0-9._~+/-]+=*$/.test(token)) {
    throw new Error("LiteLLM CLI returned an invalid credential.");
  }
  return token;
}
