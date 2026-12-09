# Partytime Podcast Parser

[![NPM version](https://img.shields.io/npm/v/podverse-partytime.svg)](https://www.npmjs.com/package/podverse-partytime)

Podcast feed parser, originally extracted from podcast index - https://github.com/Podcastindex-org/aggregator/tree/master/partytime. It is up to you, the consumer of this package, to fetch the feed which needs to be parsed. When fetching the feed YOU SHOULD INCLUDE A PROPER USER-AGENT.

This package will also identify [new namespace elements](https://github.com/Podcastindex-org/podcast-namespace) and call out the "phases" implemented by the feed in a `pc20support` element.

By default, the root entry (`podverse-partytime`) produces warning/error log messages, and
`PARTYTIME_LOG` can set the root log level.

`parseFeed` rejects XML larger than **20 MiB** (UTF-8 byte length) by default and returns `null`.
Override with `maxFeedBodyBytes` in the second argument (integer bytes between 1000 and 50000000),
or set **`PARSER_MAX_FEED_BODY_BYTES`** in the environment for the root entry (same bounds).
Resolution order: `maxFeedBodyBytes` → env → default.

## Usage

```sh
npm install podverse-partytime
```

Requires **Node.js 22.12 or newer**. The package is CommonJS and depends on an ESM-only HTML entity
decoder, which needs `require()` of ES modules.

### Portable entry (React Native, browsers, servers)

```ts
import { parseFeed } from "podverse-partytime/core";
```

`podverse-partytime/core` returns the same `FeedObject` shape, but reads no environment variables
and imports no Node-only modules. Pass `maxFeedBodyBytes` per call when needed. Logs default to
`console` at `warn`, and callers can change behavior with
`setPartytimeLogLevel("silent" | "error" | "warn" | "info" | "debug" | "trace")` or
`setPartytimeLogger(sink)`.

The root entry (`podverse-partytime`) adds `checkFeedByUri` / `checkFeedByObject`, reads
`PARTYTIME_LOG` and `PARSER_MAX_FEED_BODY_BYTES`, configures `pino`, and requires Node.

### Typescript

```ts
import fetch from "node-fetch";
import pt from "podverse-partytime";

// Check CORS support
pt.checkFeedByUri("https://www.spreaker.com/show/3128218/episodes/feed").then(console.log);

fetch("http://mp3s.nashownotes.com/pc20rss.xml", {
  headers: {
    "user-agent": "partytime/example",
  },
})
  .then((resp) => resp.text())
  .then((xml) =>
    console.log(
      pt.checkFeedByObject({
        uri: "http://mp3s.nashownotes.com/pc20rss.xml",
        feedObject: pt.parseFeed(xml),
      })
    )
  );

// Parse Feed
fetch("http://mp3s.nashownotes.com/pc20rss.xml", {
  headers: {
    "user-agent": "partytime/example",
  },
})
  .then((resp) => resp.text())
  .then((xml) => console.log(pt.parseFeed(xml)));
```

### Javascript

```js
const fetch = require("node-fetch");
const pt = require("podverse-partytime");

// Check CORS support
pt.checkFeedByUri("https://www.spreaker.com/show/3128218/episodes/feed").then(console.log);

fetch("http://mp3s.nashownotes.com/pc20rss.xml")
  .then((resp) => resp.text())
  .then((xml) =>
    console.log(
      pt.checkFeedByObject({
        uri: "http://mp3s.nashownotes.com/pc20rss.xml",
        feedObject: pt.parseFeed(xml),
      })
    )
  );

// Parse Feed
fetch("http://mp3s.nashownotes.com/pc20rss.xml")
  .then((resp) => resp.text())
  .then((xml) => console.log(pt.parseFeed(xml)));
```

## Resources

- [RSS 2.0 at Harvard Law](https://cyber.harvard.edu/rss/rss.html)
- [W3C RSS](https://validator.w3.org/feed/docs/rss2.html)
- [A Podcaster’s Guide to RSS](https://help.apple.com/itc/podcasts_connect/#/itcb54353390)
- [1.0 Namespace Spec](https://github.com/Podcastindex-org/podcast-namespace/blob/main/docs/1.0.md)

### Sample Feeds

The sample feeds below were chosen for their varied nature. Including things like non-traditional titles, different publishers, and season usage.

- [Pod Save America](https://feeds.megaphone.fm/pod-save-america)
- [No Agenda](http://feed.nashownotes.com/rss.xml)
- [This Week in Tech](https://feeds.twit.tv/twit.xml)
- [Launched](https://feeds.fireside.fm/launched/rss)
- [Anatomy of Next](https://feeds.soundcloud.com/users/soundcloud:users:220400255/sounds.rss)
- [Thomas Ferris Nicolaisen's rants](http://feeds.tfnico.com/tfnicosrants)
- [Hip Hop Hangout Podcast](https://feeds.feedburner.com/HipHopHangoutPodcast)
- [Web 2.0](https://satoshi.blogs.com/raw/web20.xml)

## Development

Update dependencies (person enum and valid license list) via `npm run deps`.

## Publishing

A merge into `develop` publishes a `staging` prerelease. A merge commit into
`main` publishes the stable version. See
[scripts/publish/README.md](scripts/publish/README.md).

