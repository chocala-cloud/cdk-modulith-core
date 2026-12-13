#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST="$ROOT/dist"
PYTHON_VERSION="$(cat "$ROOT/.python-version")"

rm -rf "$DIST"

for module_dir in "$ROOT"/modules/*/; do
  module="$(basename "$module_dir")"
  out="$DIST/$module"
  package="$out/package"
  mkdir -p "$package/modulith_core"

  # Only this module's [project] dependencies: --no-emit-workspace leaves out every module, this one included
  uv export --project "$ROOT" --package "modulith-core-$module" --frozen --no-default-groups --no-emit-workspace \
    --quiet --output-file "$out/requirements.txt"

  uv pip install \
    --requirements "$out/requirements.txt" \
    --target "$package" \
    --python-platform aarch64-manylinux2014 \
    --python "$PYTHON_VERSION" \
    --only-binary :all: \
    --no-installer-metadata \
    --no-compile-bytecode \
    --quiet

  # modulith_core is a namespace package: never ship a modulith_core/__init__.py
  # The module and every module it depends on: uv lists the workspace members as editable lines
  members="$(uv export --project "$ROOT" --package "modulith-core-$module" --frozen --no-default-groups --quiet \
    | sed -n 's|^-e \./modules/||p')"
  for member in $members; do
    cp -R "$ROOT/modules/$member/src/modulith_core/$member" "$package/modulith_core/"
  done
  find "$package/modulith_core" -name "__pycache__" -type d -prune -exec rm -rf {} +

  (cd "$package" && zip -qrX "$out/modulith_core_$module.zip" .)
done
