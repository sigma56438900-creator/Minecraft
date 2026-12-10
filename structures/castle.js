// Generated with Mojang Minecraft Creator Tools buildstructure.
function build(api) {
  api.declareSize(41, 24, 41);

  // Stone foundation and courtyard.
  api.fill(0, 0, 0, 40, 0, 40, "stone_bricks");
  api.fill(2, 1, 2, 38, 1, 38, "smooth_stone");

  // Outer curtain wall.
  api.walls(4, 2, 4, 36, 8, 36, "stone_bricks");
  api.fill(4, 9, 4, 36, 9, 36, "stone_brick_slab");

  // Gate opening and portcullis frame.
  api.clear(18, 2, 4, 22, 5, 4);
  api.fill(17, 6, 4, 23, 7, 4, "stone_bricks");
  api.fill(18, 2, 4, 22, 2, 4, "dark_oak_fence");

  // Four square corner towers.
  const tower = (x1, z1) => {
    api.fill(x1, 2, z1, x1 + 6, 2, z1 + 6, "stone_bricks");
    api.walls(x1, 3, z1, x1 + 6, 14, z1 + 6, "stone_bricks");
    api.fill(x1, 15, z1, x1 + 6, 15, z1 + 6, "stone_brick_slab");
    api.fill(x1 + 1, 16, z1 + 1, x1 + 5, 16, z1 + 5, "deepslate_tiles");
    api.fill(x1 + 2, 17, z1 + 2, x1 + 4, 17, z1 + 4, "deepslate_tiles");
    api.set(x1 + 3, 18, z1 + 3, "lightning_rod");
    api.clear(x1 + 3, 6, z1, x1 + 3, 7, z1);
    api.clear(x1 + 3, 6, z1 + 6, x1 + 3, 7, z1 + 6);
  };
  tower(2, 2);
  tower(32, 2);
  tower(2, 32);
  tower(32, 32);

  // Main keep in the center.
  api.fill(13, 2, 13, 27, 2, 27, "polished_andesite");
  api.walls(13, 3, 13, 27, 13, 27, "stone_bricks");
  api.clear(19, 3, 13, 21, 6, 13);
  api.clear(19, 3, 27, 21, 6, 27);
  api.clear(13, 6, 19, 13, 8, 21);
  api.clear(27, 6, 19, 27, 8, 21);

  // Keep roof: stepped dark slate tiers.
  api.fill(11, 14, 11, 29, 14, 29, "deepslate_tiles");
  api.fill(13, 15, 13, 27, 15, 27, "deepslate_tiles");
  api.fill(15, 16, 15, 25, 16, 25, "deepslate_tiles");
  api.fill(17, 17, 17, 23, 17, 23, "deepslate_tiles");
  api.fill(19, 18, 19, 21, 18, 21, "deepslate_tiles");

  // Courtyard path and decorative lights.
  api.fill(19, 2, 5, 21, 2, 12, "polished_andesite");
  api.fill(19, 2, 28, 21, 2, 35, "polished_andesite");
  api.set(10, 3, 10, "lantern");
  api.set(30, 3, 10, "lantern");
  api.set(10, 3, 30, "lantern");
  api.set(30, 3, 30, "lantern");
  api.set(20, 3, 10, "lantern");
  api.set(20, 3, 30, "lantern");
}
