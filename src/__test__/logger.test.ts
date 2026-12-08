import { type Mock, type MockInstance, vi } from "vitest";

import { parseFeed, type PartytimeLogger, setPartytimeLogger, setPartytimeLogLevel } from "../core";

function createLoggerSpySink(): PartytimeLogger & {
  trace: Mock;
  debug: Mock;
  info: Mock;
  warn: Mock;
  error: Mock;
} {
  return {
    trace: vi.fn(),
    debug: vi.fn(),
    info: vi.fn(),
    warn: vi.fn(),
    error: vi.fn(),
  };
}

describe("portable logger controls", () => {
  let warnSpy: MockInstance<typeof console.warn> | undefined;

  afterEach(() => {
    setPartytimeLogger(null);
    setPartytimeLogLevel("warn");
    if (warnSpy) {
      warnSpy.mockRestore();
      warnSpy = undefined;
    }
  });

  it("routes invalid feed warnings to a custom sink", () => {
    const sink = createLoggerSpySink();

    setPartytimeLogger(sink);
    parseFeed("<rss");

    expect(sink.warn.mock.calls.some(([firstArg]) => firstArg === "invalid feed")).toBe(true);
  });

  it("silences console warns at silent level and restores warn level output", () => {
    setPartytimeLogger(null);
    setPartytimeLogLevel("silent");
    warnSpy = vi.spyOn(console, "warn").mockImplementation(() => undefined);

    parseFeed("<rss");
    expect(warnSpy).not.toHaveBeenCalled();

    setPartytimeLogLevel("warn");
    parseFeed("<rss");
    expect(warnSpy).toHaveBeenCalled();
  });
});
