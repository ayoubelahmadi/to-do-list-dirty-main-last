#!/usr/bin/env bash
set -e

if [ -z "$1" ]; then
  echo "Usage: ./build.sh version=1.4.1"
  exit 1
fi

VERSION="${1#version=}"

if [ -z "$VERSION" ]; then
  echo "Version invalide. Utilise: ./build.sh version=1.4.1"
  exit 1
fi

echo "Build pour la version $VERSION"

echo "Vérification du code avec Ruff…"
pipenv run ruff check .

SETTINGS_FILE="todo/settings.py"

echo "Mise à jour de APP_VERSION dans $SETTINGS_FILE…"
sed -i "s/^APP_VERSION = \".*\"/APP_VERSION = \"$VERSION\"/" "$SETTINGS_FILE"

echo "Commit + tag Git…"
git add "$SETTINGS_FILE"
git commit -m "chore(release): $VERSION"
git tag "$VERSION"

ZIP_NAME="todolist-$VERSION.zip"
echo "Génération de l’archive $ZIP_NAME…"
git archive --format=zip "$VERSION" -o "$ZIP_NAME"

echo "Build terminé : $ZIP_NAME"
