# Area naming rule (2026-11-29)

Applies to every audience-facing item: poster, slides, captions, tables, talk notes, README, write-ups.

1. **Training block.** The 4.5 km square used for training and cross-validation. Repo name `9t`. It is nine 1.5 km lidar tiles, 17TPF619593 to 17TPF622596 (x 619,500-624,000, y 4,593,000-4,597,500, EPSG:6346). Write "training block" (lower case in running text). On first use in any item, give the extent once: "nine tiles, 17TPF619593 to 17TPF622596".
2. **Tile 616591.** The test tile, lidar tile 17TPF616591, 1.5 km square, never seen in training. It sits inside the 613590 block. Write "Tile 616591".
3. **Never use** "Area A", "Tile B", "Tile A", "9t" or "613590" alone, or "Block 619593". They are relative or repo-internal names, or look like a single tile when they are not. 619593 is also a real tile ID.
4. **613590** is a second 4.5 km block of nine tiles, named after its southwest tile. If it must appear, write "the 613590 block".
5. **Repo paths do not change.** Folders and files keep `9t`, `613590`, `tile616591`. Older iteration docs and log entries keep the old names. Log entries are append-only.
6. A name must be fixed, not relative to another name. Never call one place "A" or "B".
