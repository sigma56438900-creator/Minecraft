# Minecraft Creator Tools workspace

This repository is a phone-friendly cloud workspace for testing the official **Minecraft Creator Tools** published by Mojang.

## What the workflow does

The GitHub Actions workflow `.github/workflows/creator-tools.yml`:

1. Runs on GitHub's hosted Ubuntu runner.
2. Uses Node.js 22.
3. Runs the official `@minecraft/creator-tools` CLI through `npx`.
4. Prints the CLI help and available Creator Tools skills.

Run it manually from **Actions → Minecraft Creator Tools → Run workflow**.

## Important limitations

- This workflow verifies that the official CLI can run in the cloud. It does not create a complete Bedrock world by itself.
- The Creator Tools MCP server is a local stdio process for a compatible AI client; a GitHub Actions run is not a persistent MCP connection to ChatGPT.
- Creating a distributable add-on and creating a complete `.mcworld` save are different tasks.
- Do not accept the Minecraft EULA automatically in CI. If a later project-generation step requires acceptance, the user must review and accept it themselves.

## Official project

- [Mojang/minecraft-creator-tools](https://github.com/Mojang/minecraft-creator-tools)
- [Creator Tools website](https://mctools.dev)
