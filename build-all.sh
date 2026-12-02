#!/bin/sh
set -eu
if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [ "$1" != --build-only ]; }; then
    echo "Usage: $0 [--build-only]" >&2
    exit 2
fi
if [ -n "${IMAGE_REPOSITORY:-}" ] && [ "${1:-}" != --build-only ]; then
    echo "IMAGE_REPOSITORY requires --build-only" >&2
    exit 2
fi
cd "$(dirname "$0")"
repository=${IMAGE_REPOSITORY:-tackleza/mc-graalvm}
variants='17-almalinux 21-almalinux 24-almalinux 25-almalinux latest'
for variant in $variants; do
    docker build --pull -t "$repository:$variant" -f "$variant/Dockerfile" .
done
for variant in $variants; do
    docker run --rm "$repository:$variant" java -version
done
if [ "${1:-}" != --build-only ]; then
    for variant in $variants; do
        docker push "$repository:$variant"
    done
fi
