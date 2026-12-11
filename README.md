# Minecraft Creator Tools workspace

This repository is a phone-friendly cloud workspace for testing the official **Minecraft Creator Tools** published by Mojang.

## What the workflow does

The GitHub Actions workflow `.github/workflows/creator-tools.yml`:

1. Runs on GitHub's hosted Ubuntu runner.
2. Uses Node.js 22.
3. Runs the official `@minecraft/creator-tools` CLI through `npx`.
4. Prints the CLI help and available Creator Tools skills.

Run it manually from **Actions → Minecraft Creator Tools → Run workflow**.

## Bedrock 1.20.81 allowed block library

The repository includes `data/allowed_blocks_bedrock_1.20.81.json`, a catalogue of 1,078 vanilla Bedrock block identifiers with display names, categories, state-ID ranges, transparency, light emission, and bounding-box metadata.

- Target game: Minecraft Bedrock 1.20.81.
- Registry basis: PrismarineJS `minecraft-data` Bedrock 1.20.80 block registry, the matching content line for the 1.20.81 patch.
- The generator loads this catalogue before building and rejects any generator block that is not explicitly mapped to an identifier in the catalogue.
- Amulet's universal block names are kept separate from Bedrock's native identifiers in `generator_aliases`.
- A block identifier can have multiple states; the correct state still matters for doors, slabs, stairs, and similar blocks.

## Important limitations

- This workflow verifies that the official CLI can run in the cloud. It does not create a complete Bedrock world by itself.
- The Creator Tools MCP server is a local stdio process for a compatible AI client; a GitHub Actions run is not a persistent MCP connection to ChatGPT.
- Creating a distributable add-on and creating a complete `.mcworld` save are different tasks.
- Do not accept the Minecraft EULA automatically in CI. If a later project-generation step requires acceptance, the user must review and accept it themselves.

## Official project

- [Mojang/minecraft-creator-tools](https://github.com/Mojang/minecraft-creator-tools)
- [Creator Tools website](https://mctools.dev)


## Bedrock 1.20.81 allowed-block library

The repository includes `data/block_library/bedrock_1.20.81.json`, a machine-readable catalog of 1078 vanilla Bedrock block identifiers. Each entry includes its Bedrock identifier, numeric ID, display name, category, state-ID range, material and basic rendering metadata.

- Target game version: **Minecraft Bedrock 1.20.81**.
- Registry snapshot: **Bedrock 1.20.80**, the base release line for the 1.20.81 hotfix.
- Source: [PrismarineJS/minecraft-data](https://github.com/PrismarineJS/minecraft-data/tree/master/data/bedrock/1.20.80).
- Before a block is placed, `scripts/build_world.py` rejects identifiers outside this allowlist and round-trip checks each distinct used block against Amulet's Bedrock 1.20.81 palette.

The catalog is a vanilla identifier allowlist, not a guarantee that every block can be placed with default states in every context. Complex blocks may require explicit block states.


## OpenBlocks Elevator add-on

The generated **Castle Kingdom** world includes the Bedrock add-on **OpenBlocks Elevator (Bedrock) 1.0**, pinned to CurseForge file ID **5364857** (listed for Minecraft 1.20.80, used with this project's Bedrock 1.20.81 target). The build downloads the original .mcaddon, validates and unpacks its behavior/resource packs, copies them into the world, and activates both packs in the exported .mcworld.

- Source: https://www.curseforge.com/minecraft-bedrock/addons/openblocks-elevator-bedrock/files/5364857
- Elevator blocks are crafted using an ender pearl surrounded by wool.
- Place elevator blocks on matching X/Z coordinates on different floors; jump to travel up and sneak to travel down.
- The add-on is Overworld-only and does not require experimental toggles.
- The add-on is activated in the exported world; the build does not place elevator blocks into the castle yet.

## CastleVision graphics resource pack

The generated Castle Kingdom world includes **CastleVision - Medieval HD Textures**.

- Targets Minecraft Bedrock 1.20.81 and uses original 64x64 PNG replacements for stone, cobblestone, stone bricks, deepslate tiles, polished blackstone bricks, red bricks, oak planks, grass and smooth stone.
- Textures are generated deterministically by `scripts/generate_castlevision_textures.py` and overwrite matching vanilla texture paths; the build checks that all ten PNGs are valid, 64x64 and distinct before packaging.
- The pack retains the existing CastleVision distance/weather fog and water tint and is activated in the generated `.mcworld`.
- This is a vanilla-compatible HD texture and atmosphere pack, not a full shader. Bedrock 1.20.81 does not include the later stable Vibrant Visuals graphics mode, so dynamic deferred shadows and PBR lighting are not claimed.
- Source files: `resource_packs/CastleVision/` and `scripts/generate_castlevision_textures.py`.
