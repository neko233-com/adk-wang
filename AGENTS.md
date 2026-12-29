# adk-wang agent guidance

- Read [the repository skill](.agents/skills/adk-wang/SKILL.md) before changing or consuming this library. It contains API routing, bounds, and validation commands.
- Follow Wang canonical `const` / `var`, `@Test`, PascalCase names and exact import paths where the current compiler supports them.
- Prefer local incremental checks; reuse the configured shared dependency cache. Keep logs, temporary fixtures and generated build data out of commits.
- Update the skill when public APIs, failure semantics, dependencies, or verification commands change.
- Library code performs no network I/O, logs no prompts/tool results/credentials and stores no API keys. Keep the core transport-agnostic.

<!-- wang-cwang-policy:v2 -->
## Native dependency policy

- Default validation and final acceptance for every official Wang library/feature require the compiler-shipped verified target providers. Do not rely on user-installed external archives, native libraries or C toolchains for official features.
- Never silently set `CWANG=1` or retry using a hosted toolchain after a stock failure. Report unsupported targets and actual gaps honestly.
- Keep exact pins in `wang.lock` and do not broaden runtime/platform claims beyond actual evidence.
<!-- /wang-cwang-policy:v2 -->
