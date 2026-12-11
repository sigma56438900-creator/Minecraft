from __future__ import annotations

import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path

import amulet
from amulet.level.formats.leveldb_world import LevelDBFormat
from amulet.api.block import Block
from amulet_nbt import IntTag, StringTag

ROOT = Path(".")
WORLD = ROOT / "build" / "CastleKingdom"
OUT = ROOT / "dist" / "Castle_Kingdom.mcworld"

BLOCK_LIBRARY_PATH = ROOT / "data" / "allowed_blocks_bedrock_1.20.81.json"

def load_block_library():
    """Load the pinned vanilla Bedrock block catalogue and generator aliases."""
    with BLOCK_LIBRARY_PATH.open("r", encoding="utf-8") as file:
        library = json.load(file)
    if library.get("target_minecraft") != "Bedrock Edition 1.20.81":
        raise RuntimeError("Block library target version does not match Minecraft 1.20.81")
    block_ids = {entry["name"] for entry in library.get("blocks", [])}
    aliases = library.get("generator_aliases", {})
    if not block_ids or library.get("count") != len(block_ids):
        raise RuntimeError("Block library is empty or its recorded count is inconsistent")
    for universal_name, bedrock_name in aliases.items():
        if bedrock_name not in block_ids:
            raise RuntimeError(
                f"Invalid block-library alias: {universal_name} -> {bedrock_name}"
            )
    print(f"Loaded {len(block_ids)} allowed vanilla Bedrock block identifiers.")
    return block_ids, aliases

BEDROCK_BLOCK_IDS, GENERATOR_ALIASES = load_block_library()
ALLOWED_BLOCKS = BEDROCK_BLOCK_IDS

# Amulet dimension/version used by every block read and write.
DIM = "minecraft:overworld"
VERSION = ("bedrock", (1, 20, 81))

# Cache successful round-trip checks for this build only.
VALIDATED_BLOCKS = set()

def validate_block(level, block_name):
    """Resolve a generator alias to a Bedrock ID and round-trip it through Amulet."""
    bedrock_identifier = GENERATOR_ALIASES.get(
        block_name, f"minecraft:{block_name}"
    )
    if bedrock_identifier not in ALLOWED_BLOCKS:
        raise RuntimeError(
            f"Block is not in the Minecraft Bedrock 1.20.81 allowlist: "
            f"{bedrock_identifier} (generator name: {block_name})"
        )
    if block_name in VALIDATED_BLOCKS:
        return

    namespace, separator, identifier = bedrock_identifier.partition(":")
    if not separator or not namespace or not identifier:
        raise RuntimeError(f"Invalid namespaced block identifier: {bedrock_identifier}")

    expected = Block(namespace, identifier)
    probe = (0, 200, 0)
    level.set_version_block(*probe, DIM, VERSION, expected)
    actual, _ = level.get_version_block(*probe, DIM, VERSION)
    actual_name = getattr(actual, "namespaced_name", "")
    if actual_name != expected.namespaced_name:
        raise RuntimeError(
            f"Unsupported or incorrectly translated Bedrock 1.20.81 block: "
            f"{bedrock_identifier} -> {actual_name or actual!r}"
        )
    level.set_version_block(*probe, DIM, VERSION, Block("minecraft", "air"))
    VALIDATED_BLOCKS.add(block_name)

def fill(level, x1, y1, z1, x2, y2, z2, block_name):
    validate_block(level, block_name)
    bedrock_identifier = GENERATOR_ALIASES.get(block_name, f"minecraft:{block_name}")
    namespace, _, identifier = bedrock_identifier.partition(":")
    block = Block(namespace, identifier)
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                level.set_version_block(x, y, z, DIM, VERSION, block)

def walls(level, x1, y1, z1, x2, y2, z2, block_name):
    fill(level, x1, y1, z1, x2, y2, z1, block_name)
    fill(level, x1, y1, z2, x2, y2, z2, block_name)
    fill(level, x1, y1, z1, x1, y2, z2, block_name)
    fill(level, x2, y1, z1, x2, y2, z2, block_name)

def install_elevator_addon(world_path):
    """Install the pinned OpenBlocks Elevator Bedrock add-on into the generated world."""
    addon = ROOT / "assets" / "OpenBlocks_Elevator_1.0.mcaddon"
    if not addon.is_file() or addon.stat().st_size < 1000:
        raise RuntimeError("OpenBlocks Elevator add-on archive is missing or incomplete")

    staging = ROOT / "build" / "elevator_addon_unpack"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    def extract_pack_archive(archive_path, destination):
        with zipfile.ZipFile(archive_path) as archive:
            archive.extractall(destination)

    # A .mcaddon is a ZIP containing one or more .mcpack ZIPs.
    extract_pack_archive(addon, staging)
    # The outer archive normally contains nested .mcpack ZIP files.
    nested_packs = list(staging.rglob("*.mcpack"))
    for index, pack_file in enumerate(nested_packs):
        nested_target = staging / "unpacked_packs" / str(index)
        nested_target.mkdir(parents=True, exist_ok=True)
        extract_pack_archive(pack_file, nested_target)
    pack_roots = []
    for manifest_path in staging.rglob("manifest.json"):
        pack_roots.append(manifest_path.parent)

    # Also support a .mcaddon that contains a manifest directly.
    if not pack_roots:
        raise RuntimeError("No pack manifest.json found inside the elevator add-on")

    behavior_entries = []
    resource_entries = []
    installed = 0
    for index, pack_root in enumerate(pack_roots):
        manifest_path = pack_root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        header = manifest.get("header", {})
        pack_uuid = header.get("uuid")
        pack_version = header.get("version")
        modules = manifest.get("modules", [])
        if not pack_uuid or not pack_version or not modules:
            raise RuntimeError(f"Invalid add-on manifest: {manifest_path}")

        module_types = {module.get("type") for module in modules}
        if "data" in module_types:
            kind = "behavior"
            target = world_path / "behavior_packs" / f"OpenBlocks_Elevator_{index}"
            behavior_entries.append({"pack_id": pack_uuid, "version": pack_version})
        elif "resources" in module_types:
            kind = "resource"
            target = world_path / "resource_packs" / f"OpenBlocks_Elevator_{index}"
            resource_entries.append({"pack_id": pack_uuid, "version": pack_version})
        else:
            continue

        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(pack_root, target)
        installed += 1
        print(f"Installed OpenBlocks Elevator {kind} pack: {pack_uuid} {pack_version}")

    if not behavior_entries:
        raise RuntimeError("Elevator add-on has no behavior pack")
    if not resource_entries:
        raise RuntimeError("Elevator add-on has no resource pack")

    (world_path / "world_behavior_packs.json").write_text(
        json.dumps(behavior_entries, indent=2) + "\n", encoding="utf-8"
    )
    (world_path / "world_resource_packs.json").write_text(
        json.dumps(resource_entries, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Activated {installed} OpenBlocks Elevator pack(s) in the world.")

def install_graphics_resource_pack(world_path):
    """Install and activate the repository-owned CastleVision Bedrock resource pack."""
    source = ROOT / "resource_packs" / "CastleVision"
    manifest_path = source / "manifest.json"
    fog_path = source / "fogs" / "castle_fog.json"
    biome_path = source / "biomes_client.json"
    for required in (manifest_path, fog_path, biome_path):
        if not required.is_file():
            raise RuntimeError(f"CastleVision resource pack file is missing: {required}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    header = manifest.get("header", {})
    pack_uuid = header.get("uuid")
    pack_version = header.get("version")
    modules = manifest.get("modules", [])
    if not pack_uuid or not pack_version or not any(
        module.get("type") == "resources" for module in modules
    ):
        raise RuntimeError("CastleVision resource pack manifest is invalid")

    # Validate the generated HD block textures before copying the pack.
    texture_names = (
        "stone.png", "cobblestone.png", "stonebrick.png", "deepslate_tiles.png",
        "polished_blackstone_bricks.png", "bricks.png", "planks_oak.png",
        "grass_top.png", "grass_side.png", "smooth_stone.png",
    )
    texture_dir = source / "textures" / "blocks"
    texture_hashes = set()
    for texture_name in texture_names:
        texture_path = texture_dir / texture_name
        if not texture_path.is_file():
            raise RuntimeError(f"CastleVision texture is missing: {texture_path}")
        texture_bytes = texture_path.read_bytes()
        if len(texture_bytes) < 80 or texture_bytes[:8] != b"\\x89PNG\\r\\n\\x1a\\n":
            raise RuntimeError(f"CastleVision texture is not a valid PNG: {texture_path}")
        if texture_bytes[12:16] != b"IHDR":
            raise RuntimeError(f"CastleVision texture has no PNG IHDR: {texture_path}")
        width = int.from_bytes(texture_bytes[16:20], "big")
        height = int.from_bytes(texture_bytes[20:24], "big")
        if (width, height) != (64, 64):
            raise RuntimeError(
                f"CastleVision texture must be 64x64, got {width}x{height}: {texture_path}"
            )
        texture_hashes.add(hashlib.sha256(texture_bytes).hexdigest())
    if len(texture_hashes) != len(texture_names):
        raise RuntimeError("CastleVision HD textures must all be visually distinct files")

    # Parse every JSON asset before copying it into the world.
    json.loads(fog_path.read_text(encoding="utf-8"))
    biome_settings = json.loads(biome_path.read_text(encoding="utf-8"))
    if "biomes" not in biome_settings:
        raise RuntimeError("CastleVision biome settings are missing the biomes object")

    target = world_path / "resource_packs" / "CastleVision"
    if target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target)

    references_path = world_path / "world_resource_packs.json"
    if references_path.exists():
        references = json.loads(references_path.read_text(encoding="utf-8"))
    else:
        references = []
    if not isinstance(references, list):
        raise RuntimeError("world_resource_packs.json must contain a JSON array")
    references = [
        item for item in references
        if item.get("pack_id") != pack_uuid
    ]
    references.append({"pack_id": pack_uuid, "version": pack_version})
    references_path.write_text(
        json.dumps(references, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "Installed and activated CastleVision graphics resource pack "
        f"{pack_uuid} {pack_version}."
    )

def main():
    WORLD.parent.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if WORLD.exists():
        shutil.rmtree(WORLD)

    fmt = LevelDBFormat(str(WORLD))
    fmt.create_and_open("bedrock", (1, 20, 81), overwrite=True)
    fmt.level_name = "Castle Kingdom"
    root = fmt.root_tag.compound
    root["LevelName"] = StringTag("Castle Kingdom")
    root["SpawnX"] = IntTag(20)
    root["SpawnY"] = IntTag(65)
    root["SpawnZ"] = IntTag(-6)
    root["GameType"] = IntTag(1)
    root["Difficulty"] = IntTag(1)
    root["commandsEnabled"] = IntTag(1)
    fmt.save()
    fmt.close()

    level = amulet.load_level(str(WORLD))
    try:
        # A broad, level grass clearing surrounding the castle.
        fill(level, -24, 60, -24, 64, 60, 64, "bedrock")
        fill(level, -24, 61, -24, 64, 62, 64, "dirt")
        fill(level, -24, 63, -24, 64, 63, 64, "grass_block")

        # Castle courtyard and curtain wall.
        fill(level, 0, 64, 0, 40, 64, 40, "stonebrick")
        fill(level, 2, 65, 2, 38, 65, 38, "smooth_stone")
        walls(level, 4, 65, 4, 36, 71, 36, "stonebrick")
        fill(level, 4, 72, 4, 36, 72, 36, "stonebrick")
        fill(level, 18, 65, 4, 22, 68, 4, "air")
        fill(level, 17, 69, 4, 23, 70, 4, "stonebrick")
        fill(level, 18, 65, 4, 22, 65, 4, "dark_oak_fence")

        # Four corner towers.
        for tx, tz in ((2, 2), (32, 2), (2, 32), (32, 32)):
            fill(level, tx, 65, tz, tx + 6, 65, tz + 6, "stonebrick")
            walls(level, tx, 66, tz, tx + 6, 77, tz + 6, "stonebrick")
            fill(level, tx, 78, tz, tx + 6, 78, tz + 6, "stonebrick")
            fill(level, tx + 1, 79, tz + 1, tx + 5, 79, tz + 5, "deepslate_tiles")
            fill(level, tx + 2, 80, tz + 2, tx + 4, 80, tz + 4, "deepslate_tiles")
            fill(level, tx + 3, 81, tz + 3, tx + 3, 82, tz + 3, "lightning_rod")
            fill(level, tx + 3, 69, tz, tx + 3, 70, tz, "air")
            fill(level, tx + 3, 69, tz + 6, tx + 3, 70, tz + 6, "air")

        # Exterior upgrade: stronger medieval silhouette, dark roof caps and facade relief.
        # Keep the existing footprint and interior volume unchanged.
        for tx, tz in ((2, 2), (32, 2), (2, 32), (32, 32)):
            # Dark stone corner framing and battlements.
            for ox, oz in ((0, 0), (6, 0), (0, 6), (6, 6)):
                fill(level, tx + ox, 67, tz + oz, tx + ox, 77, tz + oz, "polished_blackstone_bricks")
            for ox in range(0, 7, 2):
                fill(level, tx + ox, 78, tz, tx + ox, 79, tz, "stonebrick")
                fill(level, tx + ox, 78, tz + 6, tx + ox, 79, tz + 6, "stonebrick")
            for oz in range(0, 7, 2):
                fill(level, tx, 78, tz + oz, tx, 79, tz + oz, "stonebrick")
                fill(level, tx + 6, 78, tz + oz, tx + 6, 79, tz + oz, "stonebrick")
            # Stepped dark roofs read as tall turret caps from a distance.
            fill(level, tx + 1, 79, tz + 1, tx + 5, 79, tz + 5, "polished_blackstone_bricks")
            fill(level, tx + 2, 80, tz + 2, tx + 4, 80, tz + 4, "polished_blackstone_bricks")
            fill(level, tx + 3, 81, tz + 3, tx + 3, 81, tz + 3, "polished_blackstone_bricks")
            fill(level, tx + 3, 82, tz + 3, tx + 3, 83, tz + 3, "lightning_rod")

        # Curtain-wall relief: dark base course, projecting vertical piers and crenellated parapet.
        for p in range(6, 35, 4):
            fill(level, p, 66, 4, p, 71, 4, "deepslate_bricks")
            fill(level, p, 66, 36, p, 71, 36, "deepslate_bricks")
            fill(level, 4, 66, p, 4, 71, p, "deepslate_bricks")
            fill(level, 36, 66, p, 36, 71, p, "deepslate_bricks")
        for p in range(5, 36, 2):
            if not 18 <= p <= 22:
                fill(level, p, 73, 4, p, 73, 4, "stonebrick")
                fill(level, p, 73, 36, p, 73, 36, "stonebrick")
                fill(level, 4, 73, p, 4, 73, p, "stonebrick")
                fill(level, 36, 73, p, 36, 73, p, "stonebrick")
        # Dark horizontal bands visually separate the curtain wall from its towers.
        for p in range(4, 37):
            fill(level, p, 65, 4, p, 65, 4, "polished_blackstone_bricks")
            fill(level, p, 65, 36, p, 65, 36, "polished_blackstone_bricks")
            fill(level, 4, 65, p, 4, 65, p, "polished_blackstone_bricks")
            fill(level, 36, 65, p, 36, 65, p, "polished_blackstone_bricks")

        # Main keep, doors and stepped roof.
        fill(level, 13, 65, 13, 27, 65, 27, "polished_andesite")
        walls(level, 13, 66, 13, 27, 76, 27, "stonebrick")
        fill(level, 19, 66, 13, 21, 69, 13, "air")
        fill(level, 19, 66, 27, 21, 69, 27, "air")
        fill(level, 13, 69, 19, 13, 71, 21, "air")
        fill(level, 27, 69, 19, 27, 71, 21, "air")
        fill(level, 11, 77, 11, 29, 77, 29, "deepslate_tiles")
        fill(level, 13, 78, 13, 27, 78, 27, "deepslate_tiles")
        fill(level, 15, 79, 15, 25, 79, 25, "deepslate_tiles")
        fill(level, 17, 80, 17, 23, 80, 23, "deepslate_tiles")
        fill(level, 19, 81, 19, 21, 81, 21, "deepslate_tiles")

        # Main keep facade: corner pilasters, belt courses and narrow glazed arrow windows.
        for px, pz in ((13, 13), (27, 13), (13, 27), (27, 27)):
            fill(level, px, 66, pz, px, 76, pz, "polished_blackstone_bricks")
        for p in range(14, 27):
            fill(level, p, 70, 13, p, 70, 13, "deepslate_bricks")
            fill(level, p, 75, 13, p, 75, 13, "deepslate_bricks")
            fill(level, p, 70, 27, p, 70, 27, "deepslate_bricks")
            fill(level, p, 75, 27, p, 75, 27, "deepslate_bricks")
            fill(level, 13, 70, p, 13, 70, p, "deepslate_bricks")
            fill(level, 13, 75, p, 13, 75, p, "deepslate_bricks")
            fill(level, 27, 70, p, 27, 70, p, "deepslate_bricks")
            fill(level, 27, 75, p, 27, 75, p, "deepslate_bricks")
        # Slim windows on all four outer faces; the openings are limited to the wall skin.
        for wx in (16, 24):
            fill(level, wx, 72, 13, wx, 73, 13, "air")
            fill(level, wx, 72, 27, wx, 73, 27, "air")
            fill(level, wx, 72, 13, wx, 73, 13, "glass_pane")
            fill(level, wx, 72, 27, wx, 73, 27, "glass_pane")
        for wz in (16, 24):
            fill(level, 13, 72, wz, 13, 73, wz, "air")
            fill(level, 27, 72, wz, 27, 73, wz, "air")
            fill(level, 13, 72, wz, 13, 73, wz, "glass_pane")
            fill(level, 27, 72, wz, 27, 73, wz, "glass_pane")
        # Gatehouse accents frame the entrance without narrowing its opening.
        for gx in (16, 17, 23, 24):
            fill(level, gx, 66, 4, gx, 70, 4, "deepslate_bricks")
        fill(level, 17, 71, 4, 23, 71, 4, "polished_blackstone_bricks")
        fill(level, 18, 72, 4, 22, 72, 4, "stonebrick")
        fill(level, 19, 73, 4, 21, 73, 4, "polished_blackstone_bricks")

        # Gate approach, paths and lanterns.
        fill(level, 19, 65, -8, 21, 65, 12, "polished_andesite")
        fill(level, 19, 65, 28, 21, 65, 48, "polished_andesite")
        for lx, lz in ((10, 10), (30, 10), (10, 30), (30, 30), (20, 10), (20, 30)):
            fill(level, lx, 66, lz, lx, 66, lz, "lantern")

        # Clear the spawn pad and set a safe arrival point in front of the gate.
        fill(level, 17, 64, -9, 23, 66, -3, "air")
        fill(level, 17, 64, -9, 23, 64, -3, "smooth_stone")
        level.save()
    finally:
        level.close()

    # Verify the save can be reopened and contains expected castle blocks.
    check = amulet.load_level(str(WORLD))
    try:
        block, _ = check.get_version_block(20, 65, 5, DIM, VERSION)
        assert getattr(block, "namespaced_name", "") == "minecraft:polished_andesite", block
        assert len(list(check.all_chunk_coords(DIM))) > 0
    finally:
        check.close()

    install_elevator_addon(WORLD)
    install_graphics_resource_pack(WORLD)

    if OUT.exists():
        OUT.unlink()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in WORLD.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(WORLD).as_posix())
    with zipfile.ZipFile(OUT) as zf:
        names = set(zf.namelist())
        assert "level.dat" in names and "levelname.txt" in names and any(n.startswith("db/") for n in names)
    print(f"Created and verified {OUT} ({OUT.stat().st_size} bytes)")
    print(
        f"Block library: {len(ALLOWED_BLOCKS)} Bedrock identifiers "
        f"(target 1.20.81; registry snapshot 1.20.80)"
    )
    print(f"Validated blocks used by this build: {len(VALIDATED_BLOCKS)}")
    print("Spawn: 20, 65, -6; castle center: 20, 65, 20")

if __name__ == "__main__":
    main()
