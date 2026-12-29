#!/bin/bash
set -eu
B="/Applications/Blender.app/Contents/MacOS/Blender"
A="$HOME/.agents/skills/blender-asset-qa/scripts"
mkdir -p _qa
for mode in random wire; do
  "$B" -b "$1" --python-exit-code 1 -P "$A/review_shots.py" -- --objects "${@:2}" --mode "$mode" --views front right top three_quarter --res 320 --out "$PWD/_qa/$mode.png"
done
