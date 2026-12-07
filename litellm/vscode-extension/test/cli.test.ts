import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { delimiter, join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cliToken } from "../src/cli";

describe.skipIf(process.platform === "win32")("CLI process", () => {
  let dir: string;
  beforeEach(async () => {
    dir = await mkdtemp(join(tmpdir(), "lite-helper-"));
    vi.stubEnv("PATH", dir + delimiter + process.env.PATH);
  });
  afterEach(async () => {
    vi.unstubAllEnvs();
    await rm(dir, { recursive: true, force: true });
  });

  const helper = (script: string) => writeFile(join(dir, "lite"), "#!/bin/sh\n" + script, { mode: 0o700 });
  const run = (signal = new AbortController().signal) => cliToken("https://gateway.example/prefix", signal);

  it("passes the exact gateway and token command", async () => {
    await helper('test "$#" = 4 && test "$1" = --base-url && test "$2" = https://gateway.example/prefix && test "$3" = auth && test "$4" = print-token && echo credential');
    await expect(run()).resolves.toBe("credential");
  });
  it("discards diagnostics and partial output on failure", async () => {
    await helper("echo private-diagnostic >&2; echo partial-output; exit 1");
    await expect(run()).rejects.toThrow(/^LiteLLM CLI could not obtain a credential\..*login --pkce for this gateway\.$/);
  });
  it("refuses multiline output", async () => {
    await helper("echo diagnostic; echo credential");
    await expect(run()).rejects.toThrow(/^LiteLLM CLI returned an invalid credential\.$/);
  });
  it("cancels a running helper", async () => {
    await helper("exec sleep 30");
    const controller = new AbortController();
    const result = run(controller.signal);
    controller.abort();
    await expect(result).rejects.toMatchObject({ name: "AbortError" });
  });
  it("identifies a missing executable", async () => {
    vi.stubEnv("PATH", dir);
    await expect(run()).rejects.toThrow(/Install the LiteLLM CLI/);
  });
});
