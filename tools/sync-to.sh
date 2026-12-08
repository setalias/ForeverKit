#!/bin/sh
# Copies the kit into an addon checkout as that addon ships it:
#   Libs/LibStub, Libs/ForeverKit (the .lua files and media)
# and records this commit in Libs/ForeverKit/SOURCE, which the addon's CI checks its copy against
# (tools/check-kit.sh there). Commit and push here first, so SOURCE names a pushed commit.
# Usage: tools/sync-to.sh ../packyerbags
set -eu
TO=${1:?usage: tools/sync-to.sh <addon checkout>}
TO=$(cd "$TO" && pwd) # absolute, before the cd below
cd "$(dirname "$0")/.."
if [ "$TO" = "$(pwd)" ]; then
  echo "give the addon checkout, not this one" >&2
  exit 1
fi
if [ -n "$(git status --porcelain -- '*.lua' media LibStub)" ]; then
  echo "commit ForeverKit first: SOURCE must name a commit" >&2
  exit 1
fi
rm -rf "$TO/Libs/LibStub" "$TO/Libs/ForeverKit"
mkdir -p "$TO/Libs/ForeverKit"
cp -r LibStub "$TO/Libs/"
cp ./*.lua "$TO/Libs/ForeverKit/"
cp -r media "$TO/Libs/ForeverKit/"
git rev-parse HEAD > "$TO/Libs/ForeverKit/SOURCE"
echo "synced ForeverKit $(git rev-parse --short HEAD) into $TO"
