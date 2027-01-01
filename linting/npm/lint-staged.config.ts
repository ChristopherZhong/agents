import type { Configuration } from "lint-staged";

const config: Configuration = {
  "*.md": ["npx prettier --write", "npx markdownlint-cli2"],
  "*.{json,jsonc,yml,yaml,ts}": "npx prettier --write",
};

export default config;
