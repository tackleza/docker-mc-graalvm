#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
: > .published-inputs.current
for variant in 17-almalinux 21-almalinux 24-almalinux 25-almalinux latest; do
    base=$(awk '$1 == "FROM" {print $2; exit}' "$variant/Dockerfile")
    test -n "$base"
    docker pull "$base"
    digest=$(docker image inspect --format '{{index .RepoDigests 0}}' "$base")
    case "$digest" in
        *@sha256:*) ;;
        *) echo "Invalid digest for $base: $digest" >&2; exit 1 ;;
    esac
    printf '%s %s %s\n' "$variant" "$base" "$digest" >> .published-inputs.current
done
# Include build scripts, entrypoint, Dockerfiles and workflow in scheduled checks.
git ls-files -z '*.sh' '*/Dockerfile' '.github/*' 'tests/*' '.dockerignore' | sort -z | xargs -0 sha256sum >> .published-inputs.current
if [ "${GITHUB_EVENT_NAME:-}" != schedule ] || ! cmp -s .published-inputs .published-inputs.current; then
    echo 'build_needed=true' >> "$GITHUB_OUTPUT"
else
    echo 'build_needed=false' >> "$GITHUB_OUTPUT"
fi
