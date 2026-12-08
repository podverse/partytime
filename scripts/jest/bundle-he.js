const path = require("path");
const { buildSync } = require("esbuild");

// he ships only as an ES module. Tests load this CommonJS bundle in its place; Node loads
// the real package.
function bundleHe() {
  buildSync({
    entryPoints: [require.resolve("he")],
    bundle: true,
    format: "cjs",
    platform: "node",
    outfile: path.join(__dirname, "../../.jest/he.js"),
    logLevel: "error",
  });
}

module.exports = async function setup() {
  bundleHe();
};
