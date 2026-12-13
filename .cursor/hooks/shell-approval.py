#!/usr/bin/env python3
"""Ask before a shell command that pushes, merges, or publishes.

Cursor runs this on beforeShellExecution. Stdin is a JSON object with
"command". Stdout is {"permission":"ask","user_message":...,"agent_message":...}
or {"permission":"allow"}. A command that does not match is allowed. A payload
that is not JSON is allowed, so a harness change does not stop every command.

OpenCode cannot run this script. opencode_config() is the same policy as
permission patterns. Patterns cannot see the current git branch.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys

PROTECTED_BRANCHES = frozenset({"main", "master", "develop", "staging"})

VERSION_REF = re.compile(r"^v?\d+\.\d+\.\d+")
SYNC_SCRIPT = re.compile(r"^sync-.+-to-.+\.sh$")

PUBLISHERS = frozenset({"npm", "pnpm", "yarn", "bun"})
NPM_VALUE_FLAGS = frozenset(
    {
        "--prefix",
        "-C",
        "--userconfig",
        "--globalconfig",
        "--cache",
        "--registry",
        "-w",
        "--workspace",
        "--include",
        "--omit",
        "--loglevel",
        "--script-shell",
        "--foreground-scripts",
    }
)

GIT_GLOBAL_VALUES = frozenset(
    {
        "-C",
        "-c",
        "--git-dir",
        "--work-tree",
        "--namespace",
        "--super-prefix",
        "--config-env",
    }
)
GIT_GLOBAL_BOOLS = frozenset(
    {
        "-p",
        "--paginate",
        "-P",
        "--no-pager",
        "--bare",
        "--no-replace-objects",
        "--literal-pathspecs",
        "--glob-pathspecs",
        "--noglob-pathspecs",
        "--icase-pathspecs",
        "--no-optional-locks",
    }
)

PUSH_VALUE_FLAGS = frozenset(
    {
        "--exec",
        "--receive-pack",
        "--repo",
        "-o",
        "--push-option",
        "--recurse-submodules",
    }
)

# Last matching OpenCode rule wins. Ask rules come first. A dry run is allow
# and is listed after every ask, so it wins when both match.
ASK_PATTERNS = (
    "git push *--force*",
    "git push -*f *",
    "git push * -f*",
    "git push *--no-verify*",
    "git push *--delete*",
    "git push * :*",
    "git push *--all*",
    "git push *--mirror*",
    "git push *--tags*",
    "git push *--follow-tags*",
    "git push * refs/tags/*",
    "git push * tag *",
    "git push * v*.*.*",
    "git push * main *",
    "git push main *",
    "git push *:main *",
    "git push *refs/heads/main *",
    "git push * develop *",
    "git push develop *",
    "git push *:develop *",
    "git push *refs/heads/develop *",
    "git push * staging *",
    "git push staging *",
    "git push *:staging *",
    "git push *refs/heads/staging *",
    "git push * master *",
    "git push master *",
    "git push *:master *",
    "git push *refs/heads/master *",
    "git push *'main'*",
    'git push *"main"*',
    "git push *'develop'*",
    'git push *"develop"*',
    "git push *'staging'*",
    'git push *"staging"*',
    "git push *'master'*",
    'git push *"master"*',
    "git * push * main *",
    "git * push * develop *",
    "git * push * staging *",
    "git * push * master *",
    "git * push *--force*",
    "git * push *--no-verify*",
    "git * push *--delete*",
    "git * push *--tags*",
    "git * push *--follow-tags*",
    "git * push *:main *",
    "git * push *:develop *",
    "git * push *:staging *",
    "git * push *:master *",
    "gh pr merge *",
    "gh * pr merge *",
    "gh release create *",
    "gh * release create *",
    "npm publish *",
    "pnpm publish *",
    "yarn publish *",
    "bun publish *",
    "*sync-*-to-*.sh*",
    "git worktree remove *",
    "git * worktree remove *",
)

ALLOW_PATTERNS = (
    "git push *--dry-run*",
    "npm publish --dry-run *",
    "npm *--dry-run* publish *",
    "pnpm publish --dry-run *",
    "pnpm *--dry-run* publish *",
    "yarn publish --dry-run *",
    "bun publish --dry-run *",
)


def opencode_config():
    rules = [{"action": "shell", "resource": pattern, "effect": "ask"} for pattern in ASK_PATTERNS]
    rules.extend(
        {"action": "shell", "resource": pattern, "effect": "allow"} for pattern in ALLOW_PATTERNS
    )
    return {"$schema": "https://opencode.ai/config.json", "permissions": rules}


def render_opencode_config():
    return json.dumps(opencode_config(), indent=2) + "\n"


def wild_match(pattern, text):
    def rec(pattern_index, text_index):
        if pattern_index == len(pattern):
            return text_index == len(text)
        if pattern[pattern_index] == "*":
            for next_index in range(text_index, len(text) + 1):
                if rec(pattern_index + 1, next_index):
                    return True
            return False
        if text_index == len(text):
            return False
        if pattern[pattern_index] in ("?", text[text_index]):
            return rec(pattern_index + 1, text_index + 1)
        return False

    return rec(0, 0)


def shell_match(pattern, text):
    if wild_match(pattern, text):
        return True
    if pattern.endswith(" *"):
        return wild_match(pattern[:-2], text)
    return False


def opencode_effect(command):
    effect = "allow"
    for segment in split_segments(command):
        segment_effect = "allow"
        for pattern, rule_effect in _opencode_rules():
            if shell_match(pattern, segment):
                segment_effect = rule_effect
        if segment_effect == "ask":
            effect = "ask"
    return effect


def _opencode_rules():
    for pattern in ASK_PATTERNS:
        yield pattern, "ask"
    for pattern in ALLOW_PATTERNS:
        yield pattern, "allow"


def decide(command, branch):
    """Return (permission, reason). branch is the checkout name, or None."""
    for segment in split_segments(command):
        reason = classify_segment(segment, branch)
        if reason is not None:
            return "ask", reason
    return "allow", None


def needs_current_branch(command):
    for segment in split_segments(command):
        argv = strip_wrappers(tokenize(segment))
        if not argv or os.path.basename(argv[0]) != "git":
            continue
        subcommand, rest = git_command(argv)
        if subcommand != "push":
            continue
        flags, positionals = parse_push_args(rest)
        if flags["dry_run"] or flags["all"] or flags["mirror"] or flags["tags"]:
            continue
        _remote, refs = split_remote(positionals)
        if flags["delete"] and refs:
            continue
        if not refs:
            return True
        if any(kind == "head" for kind, _name in refs):
            return True
    return False


def classify_segment(segment, branch):
    argv = strip_wrappers(tokenize(segment))
    if not argv:
        return None
    if sync_script(argv):
        return "This runs a publish sync script."
    base = os.path.basename(argv[0])
    if base == "git":
        return classify_git(argv, branch)
    if base in ("gh", "gh.exe"):
        return classify_gh(argv)
    if base in PUBLISHERS:
        return classify_publish(argv)
    return None


def sync_script(argv):
    """True when the command executes a publish sync script, not when it only names one."""
    shells = {"bash", "sh", "zsh", "dash"}
    if SYNC_SCRIPT.match(os.path.basename(argv[0])):
        return True
    if os.path.basename(argv[0]) not in shells:
        return False
    for token in argv[1:]:
        if token.startswith("-"):
            continue
        if SYNC_SCRIPT.match(os.path.basename(token)):
            return True
    return False


def classify_git(argv, branch):
    subcommand, rest = git_command(argv)
    if subcommand == "worktree" and rest and rest[0] == "remove":
        return "This removes a git worktree."
    if subcommand != "push":
        return None
    flags, positionals = parse_push_args(rest)
    if flags["dry_run"]:
        return None
    _remote, refs = split_remote(positionals)
    protected = []
    deleted_protected = []
    deleted = flags["delete"]
    tag = flags["tags"]
    uses_head = False
    for kind, name in refs:
        if kind == "head":
            uses_head = True
            continue
        if kind == "tag":
            tag = True
            continue
        if kind == "delete":
            deleted = True
            branch_name = short_branch(name)
            if branch_name in PROTECTED_BRANCHES:
                deleted_protected.append(branch_name)
            continue
        if kind == "branch" and name in PROTECTED_BRANCHES:
            protected.append(name)
    if uses_head or not refs:
        if branch in PROTECTED_BRANCHES:
            protected.append(branch)
        elif uses_head and branch is None and not flags["all"] and not flags["mirror"]:
            return "This push uses HEAD, and the current branch could not be read."
        elif not refs and branch is None and not flags["all"] and not flags["mirror"] and not tag and not deleted:
            return "This push does not name a branch, and the current branch could not be read."
    if flags["all"]:
        return "This pushes every branch, including protected branches."
    if flags["mirror"]:
        return "This mirror-pushes the repository."
    if deleted_protected:
        return "This deletes the protected branch %s." % deleted_protected[0]
    if protected and flags["force"]:
        return "This force-pushes the protected branch %s." % protected[0]
    if protected:
        if flags["no_verify"]:
            return "This pushes the protected branch %s with --no-verify." % protected[0]
        return "This pushes the protected branch %s." % protected[0]
    if flags["force"]:
        return "This is a force push."
    if deleted:
        return "This deletes a remote ref."
    if tag:
        return "This pushes a tag."
    if flags["no_verify"]:
        return "This push uses --no-verify, which skips the git hook."
    return None


def classify_gh(argv):
    tokens = argv[1:]
    for index in range(len(tokens) - 1):
        if tokens[index] == "pr" and tokens[index + 1] == "merge":
            return "This merges a pull request."
        if tokens[index] == "release" and tokens[index + 1] == "create":
            return "This creates a GitHub release."
    return None


def classify_publish(argv):
    if "--dry-run" in argv:
        return None
    index = 1
    while index < len(argv):
        arg = argv[index]
        if arg == "--":
            index += 1
            break
        if arg in NPM_VALUE_FLAGS:
            index += 2
            continue
        if arg.startswith("-"):
            index += 1
            continue
        break
    if index < len(argv) and argv[index] == "publish":
        return "This publishes an npm package."
    return None


def git_command(argv):
    index = 1
    while index < len(argv):
        arg = argv[index]
        if arg == "--":
            index += 1
            break
        option_name = arg.split("=", 1)[0]
        if arg in GIT_GLOBAL_VALUES:
            index += 2
            continue
        if option_name in GIT_GLOBAL_VALUES:
            index += 1
            continue
        if arg in GIT_GLOBAL_BOOLS:
            index += 1
            continue
        if arg.startswith("-") and not arg.startswith("--") and all(char in "pP" for char in arg[1:]):
            index += 1
            continue
        break
    if index >= len(argv):
        return None, []
    return argv[index], argv[index + 1 :]


def parse_push_args(args):
    flags = {
        "force": False,
        "delete": False,
        "tags": False,
        "dry_run": False,
        "no_verify": False,
        "all": False,
        "mirror": False,
    }
    positionals = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--":
            positionals.extend(args[index + 1 :])
            break
        if arg in ("--force", "--force-with-lease") or arg.startswith("--force=") or arg.startswith("--force-with-lease"):
            flags["force"] = True
            index += 1
            continue
        if arg in ("--delete",) or arg.startswith("--delete="):
            flags["delete"] = True
            if arg.startswith("--delete="):
                positionals.append(arg.split("=", 1)[1])
            index += 1
            continue
        if arg in ("--tags", "--follow-tags"):
            flags["tags"] = True
            index += 1
            continue
        if arg in ("--dry-run",):
            flags["dry_run"] = True
            index += 1
            continue
        if arg == "--no-verify":
            flags["no_verify"] = True
            index += 1
            continue
        if arg == "--all":
            flags["all"] = True
            index += 1
            continue
        if arg == "--mirror":
            flags["mirror"] = True
            index += 1
            continue
        if arg in PUSH_VALUE_FLAGS:
            index += 2
            continue
        if arg.startswith("--") and "=" in arg:
            index += 1
            continue
        if arg.startswith("--"):
            index += 1
            continue
        if arg.startswith("-") and arg != "-":
            value_taken = False
            for char in arg[1:]:
                if char == "f":
                    flags["force"] = True
                elif char == "n":
                    flags["dry_run"] = True
                elif char == "o" and not value_taken:
                    value_taken = True
                    index += 1
            index += 1
            continue
        positionals.append(arg)
        index += 1
    return flags, positionals


def split_remote(positionals):
    if not positionals:
        return None, []
    if is_refspec(positionals[0]):
        return None, expand_refs(positionals)
    return positionals[0], expand_refs(positionals[1:])


def is_refspec(token):
    if token.startswith("+") or token.startswith("refs/") or ":" in token:
        return True
    return token in ("HEAD", "@", "tag")


def expand_refs(tokens):
    refs = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "tag" and index + 1 < len(tokens):
            refs.append(("tag", tokens[index + 1]))
            index += 2
            continue
        refs.append(classify_ref(token))
        index += 1
    return refs


def classify_ref(refspec):
    spec = refspec[1:] if refspec.startswith("+") else refspec
    if spec.startswith(":"):
        return ("delete", spec[1:])
    if ":" in spec:
        _source, dest = spec.split(":", 1)
        if dest == "":
            return ("delete", _source)
        return classify_one(dest)
    return classify_one(spec)


def classify_one(ref):
    if ref in ("HEAD", "@"):
        return ("head", None)
    if ref.startswith("refs/tags/"):
        return ("tag", ref)
    if ref.startswith("refs/heads/"):
        return ("branch", ref[len("refs/heads/") :])
    if ref.startswith("refs/"):
        return ("other", ref)
    if VERSION_REF.match(ref):
        return ("tag", ref)
    return ("branch", ref)


def short_branch(name):
    if name.startswith("refs/heads/"):
        return name[len("refs/heads/") :]
    if name.startswith("refs/tags/"):
        return None
    return name


def strip_wrappers(argv):
    index = 0
    while index < len(argv):
        token = argv[index]
        if token in ("sudo", "command", "time", "nice", "nohup"):
            index += 1
            while index < len(argv) and argv[index].startswith("-"):
                flag = argv[index]
                index += 1
                if flag in ("-u", "-g") and index < len(argv):
                    index += 1
            continue
        if token == "env":
            index += 1
            while index < len(argv) and argv[index].startswith("-"):
                index += 1
            while index < len(argv) and "=" in argv[index] and not argv[index].startswith("-"):
                index += 1
            continue
        if (
            "=" in token
            and not token.startswith("-")
            and "/" not in token
            and not token.startswith(".")
        ):
            index += 1
            continue
        break
    return argv[index:]


def split_segments(command):
    segments = []
    buf = []
    index = 0
    quote = None
    while index < len(command):
        char = command[index]
        if quote is not None:
            buf.append(char)
            if char == "\\" and quote == '"' and index + 1 < len(command):
                buf.append(command[index + 1])
                index += 2
                continue
            if char == quote:
                quote = None
            index += 1
            continue
        if char in ('"', "'"):
            quote = char
            buf.append(char)
            index += 1
            continue
        if char == "\\" and index + 1 < len(command):
            buf.append(command[index + 1])
            index += 2
            continue
        if command.startswith("&&", index) or command.startswith("||", index):
            segments.append("".join(buf))
            buf = []
            index += 2
            continue
        if char in ";\n|&":
            segments.append("".join(buf))
            buf = []
            index += 1
            continue
        buf.append(char)
        index += 1
    segments.append("".join(buf))
    return [segment.strip() for segment in segments if segment.strip()]


def tokenize(segment):
    tokens = []
    buf = []
    index = 0
    quote = None
    while index < len(segment):
        char = segment[index]
        if quote is not None:
            if char == "\\" and quote == '"' and index + 1 < len(segment):
                buf.append(segment[index + 1])
                index += 2
                continue
            if char == quote:
                quote = None
                index += 1
                continue
            buf.append(char)
            index += 1
            continue
        if char in ('"', "'"):
            quote = char
            index += 1
            continue
        if char == "\\" and index + 1 < len(segment):
            buf.append(segment[index + 1])
            index += 2
            continue
        if char.isspace():
            if buf:
                tokens.append("".join(buf))
                buf = []
            index += 1
            continue
        buf.append(char)
        index += 1
    if buf:
        tokens.append("".join(buf))
    return tokens


def read_branch(cwd):
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=cwd or None,
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    name = result.stdout.strip()
    if name == "" or name == "HEAD":
        return None
    return name


def respond(permission, reason):
    if permission == "ask":
        payload = {
            "permission": "ask",
            "user_message": reason,
            "agent_message": reason,
        }
    else:
        payload = {"permission": "allow"}
    sys.stdout.write(json.dumps(payload))
    sys.stdout.write("\n")


def main():
    raw = sys.stdin.read()
    command = ""
    cwd = None
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        respond("allow", None)
        return 0
    if isinstance(payload, dict):
        value = payload.get("command")
        if isinstance(value, str):
            command = value
        cwd_value = payload.get("cwd")
        if isinstance(cwd_value, str) and cwd_value != "":
            cwd = cwd_value
    branch = None
    if command and needs_current_branch(command):
        branch = read_branch(cwd)
    permission, reason = decide(command, branch)
    respond(permission, reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
