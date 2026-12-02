import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ['17-almalinux', '21-almalinux', '24-almalinux', '25-almalinux', 'latest']


class PipelineTest(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / '.scratch'
        scratch.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ['build-all.sh', 'docker-entrypoint.sh', '.dockerignore', '.github', *VARIANTS]:
            src, dst = ROOT / name, self.root / name
            shutil.copytree(src, dst) if src.is_dir() else shutil.copy(src, dst)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        subprocess.run(['git', '-C', str(self.root), 'add', '.'], check=True)
        mock = self.root / 'bin'
        mock.mkdir()
        docker = mock / 'docker'
        docker.write_text('''#!/bin/sh
printf '%s\\n' "$*" >> "$LOG"
case "$*" in *"${FAIL_MATCH:-never-match}"*) exit 42;; esac
if [ "$1 $2" = 'image inspect' ]; then
    for arg do base=$arg; done
    if [ "${CHANGED_BASE:-}" = "$base" ]; then DIGEST=changed; fi
    printf '%s@sha256:%s\\n' "$base" "${DIGEST:-abc}"
fi
''')
        docker.chmod(0o755)
        self.env = dict(os.environ, PATH=f'{mock}:{os.environ["PATH"]}',
                        LOG=str(self.root / 'docker.log'),
                        GITHUB_OUTPUT=str(self.root / 'output'), GITHUB_EVENT_NAME='schedule')

    def run_script(self, script, *args, **env):
        (self.root / 'output').write_text('')
        (self.root / 'docker.log').write_text('')
        return subprocess.run(['sh', script, *args], cwd=self.root,
                              env=dict(self.env, **env), capture_output=True)

    def gate(self, **env):
        result = self.run_script('.github/check-inputs.sh', **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return (self.root / 'output').read_text().strip()

    def test_gate_tracks_bases_sources_and_events(self):
        (self.root / '.digest').write_text('abc')
        self.assertEqual(self.gate(), 'build_needed=true')
        shutil.copy(self.root / '.published-inputs.current', self.root / '.published-inputs')
        self.assertEqual(self.gate(), 'build_needed=false')
        self.assertEqual(self.gate(GITHUB_EVENT_NAME='push'), 'build_needed=true')
        for variant in VARIANTS:
            self.assertEqual(self.gate(CHANGED_BASE=f"tackleza/graalvm:{variant}"), "build_needed=true")
            published = (self.root / ".published-inputs").read_bytes()
            self.assertNotEqual(self.run_script('.github/check-inputs.sh', FAIL_MATCH=f'pull tackleza/graalvm:{variant}').returncode, 0)
            self.assertEqual((self.root / ".published-inputs").read_bytes(), published)
            self.assertEqual((self.root / "output").read_text(), "")
            path = self.root / variant / 'Dockerfile'
            original = path.read_text()
            path.write_text(original.replace(f'graalvm:{variant}', f'graalvm:{variant}-changed'))
            self.assertEqual(self.gate(), 'build_needed=true')
            path.write_text(original)
        self.assertEqual(self.gate(DIGEST='changed'), 'build_needed=true')
        with (self.root / 'docker-entrypoint.sh').open('a') as f:
            f.write('\n# changed\n')
        self.assertEqual(self.gate(), 'build_needed=true')

    def test_build_verify_and_push_failures(self):
        for failure in ['build', 'run', 'push']:
            result = self.run_script('build-all.sh', FAIL_MATCH=failure)
            self.assertNotEqual(result.returncode, 0)
            calls = (self.root / 'docker.log').read_text().splitlines()
            if failure in ['build', 'run']:
                self.assertFalse(any(call.startswith('push ') for call in calls))
            self.assertEqual(sum(call.startswith(failure + ' ') for call in calls), 1)
        result = self.run_script('build-all.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len((self.root / 'docker.log').read_text().splitlines()), 15)
        self.assertEqual(self.run_script('build-all.sh', '--build-only', IMAGE_REPOSITORY='local/test').returncode, 0)
        self.assertNotIn('push ', (self.root / 'docker.log').read_text())
        self.assertEqual(self.run_script('build-all.sh', IMAGE_REPOSITORY='local/test').returncode, 2)
        self.assertEqual(self.run_script('build-all.sh', '--bad').returncode, 2)


if __name__ == '__main__':
    unittest.main()
