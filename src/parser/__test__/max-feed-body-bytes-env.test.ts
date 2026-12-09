import { vi } from "vitest";

describe("PARSER_MAX_FEED_BODY_BYTES env", () => {
  const originalEnv = process.env.PARSER_MAX_FEED_BODY_BYTES;
  const originalLogLevel = process.env.PARTYTIME_LOG;

  afterEach(() => {
    vi.resetModules();
    if (originalEnv === undefined) {
      delete process.env.PARSER_MAX_FEED_BODY_BYTES;
    } else {
      process.env.PARSER_MAX_FEED_BODY_BYTES = originalEnv;
    }
    if (originalLogLevel === undefined) {
      delete process.env.PARTYTIME_LOG;
    } else {
      process.env.PARTYTIME_LOG = originalLogLevel;
    }
  });

  it("applies limit from env when options omit maxFeedBodyBytes", async () => {
    vi.resetModules();
    process.env.PARTYTIME_LOG = "silent";
    process.env.PARSER_MAX_FEED_BODY_BYTES = "2500";
    const { parseFeed } = await import("../../index");
    const prefix = `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>`;
    const suffix = `</title></channel></rss>`;
    const fixed = Buffer.byteLength(prefix, "utf8") + Buffer.byteLength(suffix, "utf8");
    const xmlTooLarge = prefix + "x".repeat(3000 - fixed) + suffix;
    expect(Buffer.byteLength(xmlTooLarge, "utf8")).toBe(3000);
    expect(parseFeed(xmlTooLarge)).toBeNull();

    const xmlOk = prefix + "y".repeat(2000 - fixed) + suffix;
    expect(Buffer.byteLength(xmlOk, "utf8")).toBe(2000);
    expect(parseFeed(xmlOk)).not.toBeNull();
  });

  it("ParserOptions.maxFeedBodyBytes overrides env", async () => {
    vi.resetModules();
    process.env.PARTYTIME_LOG = "silent";
    process.env.PARSER_MAX_FEED_BODY_BYTES = "1500";
    const { parseFeed } = await import("../../index");
    const prefix = `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>`;
    const suffix = `</title></channel></rss>`;
    const fixed = Buffer.byteLength(prefix, "utf8") + Buffer.byteLength(suffix, "utf8");
    const xml = prefix + "z".repeat(4000 - fixed) + suffix;
    expect(Buffer.byteLength(xml, "utf8")).toBe(4000);
    expect(parseFeed(xml, { maxFeedBodyBytes: 8000 })).not.toBeNull();
  });

  it("throws when PARSER_MAX_FEED_BODY_BYTES is invalid", async () => {
    vi.resetModules();
    process.env.PARSER_MAX_FEED_BODY_BYTES = "not-a-number";
    await expect(import("../../config")).rejects.toThrow(/PARSER_MAX_FEED_BODY_BYTES/);
  });
});
