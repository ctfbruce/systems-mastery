"""One ephemeral, tool-free Codex CLI invocation per interview action."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import threading
import time


DEFAULT_MODEL = 'Default model'
MAX_REPLY = 64 * 1024
TIMEOUT = 90
_SLOT = threading.BoundedSemaphore(1)
_ENV = dict(HOME='/home/cli', CODEX_HOME='/home/cli/.codex', PATH='/bin',
            TERM='dumb', LANG='C.UTF-8')
_BWRAP = '/usr/bin/bwrap'
_LIMITS = '/usr/bin/prlimit'
_DISABLED = ('shell_tool', 'unified_exec', 'apps', 'plugins', 'hooks', 'multi_agent',
             'image_generation', 'computer_use', 'browser_use', 'memories', 'code_mode_host')


class Unavailable(Exception):
    """Safe to display. Never forward raw CLI diagnostics or credential paths."""


def _native(path):
    if not path.is_file() or not os.access(path, os.X_OK):
        return False
    with path.open('rb') as f:
        return f.read(4) == b'\x7fELF'


def _binary():
    override = os.environ.get('MASTERY_CODEX_BIN')
    installed = shutil.which('codex')
    desktop = Path('/usr/lib/chatgpt/resources/codex')
    candidates = [Path(override)] if override else ([Path(installed)] if installed else []) + [desktop]
    for path in candidates:
        if not path.is_absolute():
            continue
        if _native(path):
            return path.resolve()
        # The official npm launcher is JavaScript. Mount only its native payload.
        if path.is_file() and path.resolve().name == 'codex.js':
            package = path.resolve().parents[1]
            arch = {'x86_64':'x64', 'aarch64':'arm64'}.get(platform.machine())
            vendor = f'vendor/{platform.machine()}-unknown-linux-musl/codex/codex'
            sibling = f'codex-linux-{arch}'
            for root in (package, package/'node_modules'/'@openai'/sibling, package.parent/sibling):
                binary = root/vendor
                if _native(binary):
                    return binary.resolve()
    return None


def installation():
    """Detect locally. No network, credential parsing or CLI process on page load."""
    try:
        auth = Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'auth.json'
        if (not auth.is_absolute() or not auth.is_file() or not os.access(auth, os.R_OK)
                or not all(os.access(p, os.X_OK) for p in (_BWRAP, _LIMITS))):
            return None
        binary = _binary()
        if binary:
            return binary, auth
    except (OSError, RuntimeError):
        pass
    return None


def response_schema(tools):
    # An action describes a request to the controller. It never grants the CLI
    # a shell or any of the controller's capabilities.
    options = []
    for name, description, params in tools:
        options.append(dict(type='object', description=description, additionalProperties=False,
                            properties=dict(name=dict(type='string', enum=[name]), arguments=params),
                            required=['name', 'arguments']))
    return dict(type='object', properties=dict(action=dict(anyOf=options)),
                required=['action'], additionalProperties=False)


def _command(binary, auth, schema, model):
    # Provide the native binary with network for inference, a private home,
    # its login cache read-only and system trust/DNS configuration. In
    # particular, never mount the repository, learner profile or host shell.
    args = [_LIMITS, '--core=0', '--fsize=1048576', '--', _BWRAP, '--unshare-all',
            '--unshare-user', '--disable-userns', '--share-net', '--die-with-parent',
            '--new-session', '--cap-drop', 'ALL', '--dev', '/dev', '--proc', '/proc',
            '--size', '16777216', '--tmpfs', '/tmp', '--size', '33554432', '--tmpfs', '/home',
            '--dir', _ENV['CODEX_HOME'], '--dir', '/work', '--chdir', '/work',
            '--ro-bind', str(auth), _ENV['CODEX_HOME']+'/auth.json',
            '--ro-bind', str(binary), '/bin/codex', '--ro-bind', str(schema), '/schema.json']
    for entry in ('/etc/ssl/certs/ca-certificates.crt', '/etc/resolv.conf', '/etc/hosts', '/etc/codex'):
        if Path(entry).exists():
            args.extend(['--ro-bind', entry, entry])
    args.extend(['--remount-ro', '/', '--', '/bin/codex', 'exec', '--ephemeral',
                 '--ignore-user-config', '--skip-git-repo-check', '--sandbox', 'read-only',
                 '-c', 'approval_policy="never"', '-c', 'web_search="disabled"',
                 '--color', 'never', '--output-schema', '/schema.json'])
    for feature in _DISABLED:
        args.extend(['--disable', feature])
    if model != DEFAULT_MODEL:
        args.append('--model='+model)
    return args + ['-']


def invoke(model, encoded, tools, cancelled):
    installed = installation()
    if not installed:
        raise Unavailable('Codex CLI is unavailable. Check the installation and run codex login.')
    if not _SLOT.acquire(blocking=False):
        raise Unavailable('Another Codex interview turn is running. Resume after it finishes.')
    try:
        with tempfile.TemporaryDirectory(prefix='mastery-codex-') as tmp:
            schema = Path(tmp)/'response.json'
            schema.write_text(json.dumps(response_schema(tools)), encoding='utf-8')
            command = _command(*installed, schema, model)
            with tempfile.TemporaryFile(dir=tmp) as source, tempfile.TemporaryFile(dir=tmp) as reply:
                source.write(encoded)
                source.seek(0)
                if cancelled():
                    raise Unavailable('Codex interview paused.')
                # stdout contains only the final structured message. stderr can
                # echo the prompt and must never reach logs or the browser.
                with subprocess.Popen(command, cwd=tmp, env=_ENV, stdin=source, stdout=reply,
                                      stderr=subprocess.DEVNULL) as proc:
                    deadline = time.monotonic() + TIMEOUT
                    try:
                        while proc.poll() is None:
                            left = deadline - time.monotonic()
                            if left <= 0:
                                raise Unavailable('Codex timed out. Resume to retry or finish locally.')
                            try:
                                proc.wait(timeout=min(left, 0.4))
                            except subprocess.TimeoutExpired:
                                if cancelled():
                                    raise Unavailable('Codex interview paused.')
                    finally:
                        if proc.poll() is None:
                            # Killing the supervisor tears down the private PID namespace.
                            proc.kill()
                if proc.returncode:
                    raise Unavailable('Codex could not finish. Check codex login status, CLI version, model access and usage limits. Resume or finish locally.')
                reply.seek(0)
                data = reply.read(MAX_REPLY + 1)
                if len(data) > MAX_REPLY:
                    raise Unavailable('Codex returned too much text. Resume or finish locally.')
                obj = json.loads(data)
                if (not isinstance(obj, dict) or set(obj) != {'action'}
                        or not isinstance(obj['action'], dict)
                        or set(obj['action']) != {'name', 'arguments'}):
                    raise ValueError()
                return obj['action']['name'], obj['action']['arguments']
    except (ValueError, RecursionError):
        raise Unavailable('Codex returned an invalid action. Resume or finish locally.') from None
    except (OSError, subprocess.SubprocessError):
        raise Unavailable('Could not start isolated Codex CLI. Check the CLI and Bubblewrap installation.') from None
    finally:
        _SLOT.release()
