# mc-graalvm

| Repository | Link |
|-------------|------|
| GitHub | https://github.com/tackleza/docker-mc-graalvm |
| Docker Hub | https://hub.docker.com/r/tackleza/mc-graalvm |

A Minecraft-compatible Docker image powered by GraalVM, built on AlmaLinux. Pre-configured user `mc` (uid/gid 1000) with Git and nano for server management.

## Available Tags

| Tag | GraalVM Version | Description |
|-----|----------------|-------------|
| `17` | GraalVM CE 17 | Java 17 runtime |
| `21` | GraalVM CE 21 | Java 21 runtime |
| `24` | GraalVM CE 24 | Java 24 runtime |
| `25` | GraalVM CE 25 | Java 25 runtime |
| `latest` | GraalVM CE 25 | Same as `25` |

> **Note:** GraalVM versions 22 and 23 are End-of-Life and have been removed.

## Image Details

- **OS:** AlmaLinux
- **User:** `mc` (home `/home/mc`, UID auto-mapped to volume owner at startup)
- **Exposed port:** `25565` (Minecraft default)
- **Installed tools:** Git, nano

## Usage

### Start an interactive shell

```bash
docker run -it -p 25565:25565 tackleza/mc-graalvm bash
```

### Run with a startup script

```bash
docker run -it -p 25565:25565 tackleza/mc-graalvm bash your_start_script.sh
```

### Run a JAR file

```bash
docker run -it -p 25565:25565 tackleza/mc-graalvm java -jar your_jar.jar
```

### Run Paper/Minecraft server with a data volume

```bash
docker run -it \
  -v ./data:/home/mc \
  -p 25565:25565 \
  tackleza/mc-graalvm java -jar paper.jar
```

### Full example with memory limit and auto-restart

```bash
docker run -d \
  --restart=unless-stopped \
  -v ./data:/home/mc \
  -p 25565:25565 \
  tackleza/mc-graalvm java -Xmx4G -Xms2G -jar paper.jar
```

## Timezone

All supported tags include timezone data (`tzdata`) and default to **UTC**.
Set the `TZ` environment variable to a valid IANA timezone name to select another
zone. For Thailand, use `Asia/Bangkok` (UTC+07:00).

### Docker example: Bangkok / Thailand

```bash
docker run -d \
  --restart=unless-stopped \
  -e TZ=Asia/Bangkok \
  -v ./data:/home/mc \
  -p 25565:25565 \
  tackleza/mc-graalvm:25-almalinux java -Xmx4G -Xms2G -jar paper.jar
```

### Docker Compose example

```yaml
services:
  minecraft:
    image: tackleza/mc-graalvm:25-almalinux
    environment:
      TZ: Asia/Bangkok
    volumes:
      - ./data:/home/mc
    ports:
      - "25565:25565"
    command: ["java", "-Xmx4G", "-Xms2G", "-jar", "paper.jar"]
```

`TZ` sets the default timezone for OS tools and Java. An explicit Java option such
as `-Duser.timezone=UTC` overrides the JVM default; application-specific timezone
settings may also override it. Recreate the container after changing its `TZ`
environment variable.

## Important Notes

- **Mount your data to `/home/mc`** — always mount a volume to `./data:/home/mc` so your server world and configs persist.
- **Permission:** Automatically handled. The container detects the UID/GID of whoever owns the mounted `/home/mc` and remaps the `mc` user to match — works under any Linux user without manual `chown`. Override with `MC_UID`/`MC_GID` env vars if needed.
- **User:** **Do NOT specify `--user mc`** when running the container. The entrypoint script automatically remaps the `mc` user to match your mounted volume. Setting `--user` prevents the entrypoint from running as root and breaks the UID remapping.
- **Port:** The default exposed port is 25565. Remap with `-p 4826:25565` if you need a different host port.
- **Java version output:** By default, running the container without a command will just output the Java version. Override the command to launch your server.

## Installed Tools

| Tool | Purpose |
|------|---------|
| Git | Source code / plugin management |
| nano | Terminal text editor for config files |
