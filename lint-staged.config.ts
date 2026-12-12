import type { Configuration } from "lint-staged";

const config: Configuration = {
  "*.md": ["bun run prettier --write", "bun run markdownlint-cli2"],
  "*.{json,jsonc,yml,yaml,ts}": "bun run prettier --write",
};

export default config;
