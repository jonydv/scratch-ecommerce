/** Speed and size budgets of docs/plan/09-design-system.md, in compressed bytes. */

const KB = 1024;
const atMost = (maxNumericValue) => ["error", { maxNumericValue }];

module.exports = {
  ci: {
    collect: {
      startServerCommand: "node scripts/serve-standalone.mjs",
      startServerReadyPattern: "Ready",
      url: ["http://127.0.0.1:3100/"],
      numberOfRuns: 3,
    },
    assert: {
      assertions: {
        "categories:accessibility": ["error", { minScore: 1 }],
        "categories:performance": ["error", { minScore: 0.9 }],
        "resource-summary:script:size": atMost(170 * KB),
        "resource-summary:stylesheet:size": atMost(30 * KB),
        "resource-summary:font:size": atMost(60 * KB),
        "resource-summary:total:size": atMost(900 * KB),
      },
    },
    upload: { target: "filesystem", outputDir: ".lighthouseci/report" },
  },
};
