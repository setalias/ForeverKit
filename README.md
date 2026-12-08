# ForeverKit

The shared kit behind setalias's WoW: Forever addons (BagsNasty, PackYerBags, TransmuteReminder,
PanicProtocol). It is not an addon of its own: each addon ships a copy in `Libs/ForeverKit`, and
LibStub keeps only the newest copy loaded.

This repository is the master copy. Never edit the kit inside an addon.

## Files

| File | Job |
| --- | --- |
| `Kit.lua` | Loads first. Secret-value guards, money, events, the log, window spots, menus. |
| `Items.lua` | Bag, item and character reads across API generations. |
| `Settings.lua` | The settings window and its widgets (`Kit.NewSettings`). |
| `TextWindow.lua` | A copyable text window (`Kit.NewTextWindow`). |
| `Minimap.lua` | The minimap button (`Kit.NewMinimapButton`). |
| `media/` | The kit's textures. |
| `LibStub/` | The library version stub (public domain), shipped beside the kit. |

Load order in an addon's TOC: `Libs\LibStub\LibStub.lua`, `Libs\ForeverKit\Kit.lua`, then the
other kit files.

## Changing the kit

1. Edit here. Raise `MINOR` in `Kit.lua` on every change, so the newest copy wins in game.
2. Never remove or change the meaning of a function an addon uses; add a new one instead. Players
   run addons of different ages side by side, and all of them get the newest kit.
3. Commit and push to `main`.
4. For each addon that should get it: `tools/sync-to.sh ../<addon>`, then commit there. The script
   writes the commit into `Libs/ForeverKit/SOURCE`.

Each addon's CI runs `tools/check-kit.sh` (copy it from here), which compares its copy with the
commit in `SOURCE`. Add `Libs/ForeverKit/SOURCE` to the addon's `.pkgmeta` ignore list.

The kit's tests run in PackYerBags (`tests/run.lua` there loads the kit through a mock client).

## License

MIT. See [LICENSE](LICENSE).
