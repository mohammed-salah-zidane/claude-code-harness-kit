"""Shared by every guard on shell commands: how a command is read, and the rules that hold in every project.

This file is the same in each copy of the setup; `sync-setup` keeps it so. A project's own rules stay in that project's
guard. A rule here refuses a command that throws work away, goes around a git hook, starts the Chrome app or writes the
Mac's own language settings.
"""
import re

SEG = r"[^\n;&|]*"
RULES = [
    # git takes any unique prefix of a long option, so --no-veri is --no-verify
    (rf"\bgit\b{SEG}\bpush\b{SEG}--no-ver(i(fy?)?)?\b", "git push --no-verify skips the push guard"),
    (rf"\bgit\b{SEG}\bpush\b{SEG}(\s--force(-with-lease|-if-includes)?\b|\s-[a-zA-Z]*f[a-zA-Z]*(?=\s|$)|\s['\"]?\+[\w./-]+)",
     "a forced push rewrites what others may have"),
    (rf"\bgit\b{SEG}\breset\b{SEG}--hard\b", "git reset --hard throws away work; commit it on a branch or stash it"),
    (rf"\bgit\b{SEG}\bclean\b{SEG}(\s-[a-zA-Z]*f|\s--force\b)", "git clean -f deletes untracked files"),
    (rf"\bgit\b{SEG}\bstash\s+(drop|clear)\b", "dropping a stash loses work"),
    (r"\bgh\s+repo\s+(delete|archive|rename)\b", "deleting, archiving or renaming a repository is the owner's action"),
    (rf"\bopen\b{SEG}(?i:google[\\ ]+chrome)|(?i:google[\\ ]+chrome(\.app/contents/macos/|\s+--))|\bosascript\b{SEG}(?i:google chrome)",
     "the Chrome app is not started from a session: use the built-in browser, or a browser without a window for a script. "
     "If the person asked for Chrome, they start it themselves or you use the Chrome tools"),
    (rf"(?m)(?:^|[;&|(]\s*)(?:/usr/bin/)?defaults\s+(?:write|delete){SEG}(\s-(g|globalDomain)\b|NSGlobalDomain|Apple Global Domain|\.GlobalPreferences)",
     "this writes the Mac's own settings, its language included; set a language only inside a simulator, an emulator or the app"),
]

STOP = set(" \t\n;&|()<>")
MSG_GIT = {"commit", "tag", "merge", "notes", "stash", "revert"}
OPERATOR = re.compile(r"&>>?|<<<|<<-|<<|<>|<&|>&|>>|>\||<|>")
SEPARATOR = re.compile(r";;&?|;&|;|&&|&|\|\||\|&|\|")

class Unsure(Exception):
    """A shape the reader does not model; the rules then read the whole command."""

class Frame:
    """A context the shell reads in: the top level, a subshell or substitution, or a double-quoted string."""

    def __init__(self, kind, start=0, msg=False):
        self.kind, self.start, self.msg, self.pure, self.closed = kind, start, msg, True, False
        self.segs, self.word, self.target = [], None, None
        if kind != '"':
            self.new_seg()

    def new_seg(self):
        self.seg = {"words": [], "redirs": [], "odd": False}
        self.segs.append(self.seg)

def message_value(seg, word):
    """Whether the word that starts here is the text of a git message, or of a gh title or body, which no shell runs."""
    w = seg["words"]
    if w[:1] == ["git"]:
        i = 1
        while i < len(w) and w[i].startswith("-"):
            i += 2 if w[i] in ("-C", "-c") else 1
        return i < len(w) and w[i] in MSG_GIT and (word == "--message=" or (word is None and w[-1] in ("-m", "--message")))
    if w[:1] == ["gh"] and len(w) >= 3 and w[1] in ("pr", "issue", "release") and w[2] in ("create", "edit", "comment", "review"):
        return word in ("--body=", "--title=") or (word is None and w[-1] in ("-b", "--body", "-t", "--title"))
    return False

def plain_path(raw):
    """A redirect target or tee file that is an ordinary file: no device, descriptor, expansion or substitution."""
    if not raw or re.search(r"[$`*?\[\]{}()<>&=]", raw):
        return False
    path = re.sub(r"['\"\\]", "", raw)
    return path == "/dev/null" or not path.startswith(("/dev/", "/proc/"))

def read_docs(cmd, p, pending, docs):
    """Reads the heredoc bodies opened on the line that ends at p, as the shell does, and returns where the next line
    starts. A body with an unquoted delimiter joins backslash-newline before its end line is looked for."""
    n, q = len(cmd), p + 1
    for d in pending:
        start = q
        while True:
            if q >= n:
                raise Unsure
            e = cmd.find("\n", q)
            end = n if e < 0 else e
            line = cmd[q:end]
            while not d["quoted"] and re.search(r"(?<!\\)(\\\\)*\\$", line) and end < n:
                e = cmd.find("\n", end + 1)
                nxt = n if e < 0 else e
                line, end = line[:-1] + cmd[end + 1:nxt], nxt
            if (line.lstrip("\t") if d["dash"] else line) == d["delim"]:
                d["body"] = (start, q)
                docs.append(d)
                q = end + 1
                break
            q = end + 1
    pending.clear()
    return min(q, n)

def shell_view(cmd):
    """The text the rules read: the command with backslash-newline joined, minus the literal text that only reaches a
    file or a message. That is the body of a quoted-delimiter heredoc that `cat` or `tee` writes to an ordinary file
    from the top level of a command with no pipe, or that is the whole of a `$(cat <<'EOF' ... EOF)` git message or gh
    title or body; and a git message, gh title or gh body written as one literal quoted word. Everything else stays."""
    drops, docs, pending = [], [], []
    top = Frame("top")
    stack, risky, piped = [top], False, False
    p, n = 0, len(cmd)

    def end_word():
        f = stack[-1]
        if f.word is None:
            return
        if f.target:
            fd, op = f.target
            if op in ("<<", "<<-"):
                delim = re.sub(r"['\"\\]", "", f.word)
                if not delim or re.search(r"[$`(]", f.word):
                    raise Unsure
                pending.append({"seg": f.seg, "frame": f, "delim": delim, "quoted": delim != f.word, "dash": op == "<<-"})
            f.seg["redirs"].append((fd, op, f.word))
            f.target = None
        else:
            f.seg["words"].append(f.word)
        f.word = None

    def end_seg(sep):
        nonlocal risky, piped
        end_word()
        f = stack[-1]
        if f.target:
            raise Unsure
        # a function, alias or hash entry can make `cat`, `git` or `gh` stand for something else, and eval or a sourced
        # file can run a message as a command
        risky = risky or f.seg["words"][:1] in (["function"], ["alias"], ["hash"], ["enable"], ["eval"], ["source"], ["."])
        piped = piped or (sep.startswith("|") and sep != "||")
        f.new_seg()

    def quoted_message(f):
        return not f.target and f.word in (None, "--message=", "--body=", "--title=") and message_value(f.seg, f.word)

    while p < n:
        f, c = stack[-1], cmd[p]
        if f.kind == '"':
            if c == "\\":
                p += 2
            elif c == '"':
                stack.pop()
                p += 1
                g = stack[-1]
                g.word = (g.word or "") + cmd[f.start:p]
                if f.msg and f.pure and (p >= n or cmd[p] in STOP):
                    drops.append((f.start, p, "''"))
            elif cmd.startswith("$((", p) or c == "`":
                raise Unsure
            elif cmd.startswith("$(", p):
                f.pure = False
                stack.append(Frame("sub", p, msg=f.msg))
                p += 2
            else:
                f.pure = f.pure and c != "$"
                p += 1
            continue
        if c == "\\":
            if not cmd.startswith("\\\n", p):
                f.word = (f.word or "") + cmd[p:p + 2]
            p += 2
        elif c == "'":
            q = cmd.find("'", p + 1)
            if q < 0:
                raise Unsure
            msg = quoted_message(f)
            f.word = (f.word or "") + cmd[p:q + 1]
            if msg and (q + 1 >= n or cmd[q + 1] in STOP):
                drops.append((p, q + 1, "''"))
            p = q + 1
        elif c == '"':
            stack.append(Frame('"', p, msg=quoted_message(f)))
            p += 1
        elif c == "`" or cmd.startswith(("$'", "$(("), p):
            raise Unsure
        elif cmd.startswith("$(", p):
            stack.append(Frame("sub", p))
            p += 2
        elif c == "#" and f.word is None:
            e = cmd.find("\n", p)
            p = n if e < 0 else e
        elif c in " \t":
            end_word()
            p += 1
        elif c == "\n":
            end_seg("\n")
            p = read_docs(cmd, p, pending, docs) if pending else p + 1
        elif c in "<>" or cmd.startswith("&>", p):
            fd = None
            if f.word is not None and f.word.isdigit():
                fd, f.word = f.word, None
            else:
                end_word()
            if f.target:
                raise Unsure
            op = OPERATOR.match(cmd, p).group()
            f.seg["odd"] = f.seg["odd"] or op in ("<&", ">&", "<>")
            f.target = (fd, op)
            p += len(op)
        elif c in ";&|":
            sep = SEPARATOR.match(cmd, p).group()
            end_seg(sep)
            p += len(sep)
        elif c == "(":
            if f.target:  # a process substitution as a redirect target
                f.seg["odd"] = True
            elif f.word is not None or f.seg["words"] or f.seg["redirs"]:
                raise Unsure  # a function definition, a glob qualifier or a syntax error
            else:
                end_seg(";")
            stack.append(Frame("sub", p))
            p += 1
        elif c == ")":
            if len(stack) < 2:
                raise Unsure
            end_seg(")")
            f.closed = True
            stack.pop()
            p += 1
            g = stack[-1]
            if g.kind == '"' or g.target or cmd.startswith("$(", f.start) or cmd[f.start] == "(" and g.word is not None:
                g.word = (g.word or "") + cmd[f.start:p]
        else:
            f.word = (f.word or "") + c
            p += 1
    if len(stack) > 1:
        raise Unsure
    end_seg("\n")

    # A pipe anywhere can carry a message or a body into a shell (git log | bash, zsh's multios), and a function
    # (`git() { eval "$3"; }`), alias, eval or source can run one, so any of them keeps every message and body.
    risky = risky or bool(re.search(r"(?<![\w$])[\w.:-]+[ \t]*\([ \t]*\)", cmd))
    drops = [] if (piped or risky) else drops
    for d in docs if not (risky or piped) else []:
        seg, fr = d["seg"], d["frame"]
        words, redirs = seg["words"], seg["redirs"]
        outs = [t for fd, op, t in redirs if (fd in (None, "1") and op in (">", ">>", ">|")) or op in ("&>", "&>>")]
        files = [w for w in words[1:] if not w.startswith("-")] if words[:1] == ["tee"] else []
        to_file = (words[:1] in (["cat"], ["tee"]) and fr is top and not seg["odd"] and outs
                   and all(plain_path(t) for t in outs + files))
        in_message = (fr.kind == "sub" and fr.msg and fr.closed and words == ["cat"]
                      and len(redirs) == 1 and [s for s in fr.segs if s["words"] or s["redirs"]] == [seg])
        if d["quoted"] and (to_file or in_message):
            drops.append((*d["body"], ""))
    out, last = [], 0
    for s, e, rep in sorted(drops):
        if s >= last:
            out.append(cmd[last:s] + rep)
            last = e
    return ("".join(out) + cmd[last:]).replace("\\\n", "")

INTERPRETER = re.compile(r"(?ms)^([^\n]*\b(?:python3?|node|ruby|perl)\b[^\n]*<<-?\s*(['\"])(\w+)\2[^\n]*\n)(.*?)(^\s*\3\s*$)")
RUNS_SHELL = re.compile(r"subprocess|os\.system|os\.popen|child_process|exec(Sync|File)?\(|%x|`")
READERS = re.compile(r"(?m)(^|[;&|(]\s*)((?:/usr/bin/)?(?:grep|egrep|rg|ugrep|echo|printf|ack))\b((?:'[^']*'|\"(?:\\.|[^\"\\$`])*\"|[^;&|\n'\"$`])*)")

def read(raw):
    """The command as the rules see it: messages and heredoc bodies that only reach a file are left out."""
    try:
        return shell_view(raw)
    except Exception:  # an unmodelled shape, or a fault in the reader, keeps the whole command, joined as the shell joins it
        return raw.replace("\\\n", "")

def relaxed(raw):
    """As read(), and also without the words a search or an echo only prints, and without the body of a script typed
    into an interpreter that starts no program. Only for rules that prevent accidents, never for a security gate."""
    text = INTERPRETER.sub(lambda m: m[0] if RUNS_SHELL.search(m[4]) else m[1] + m[5], raw)
    return READERS.sub(lambda m: m[1] + m[2], read(text))

def broken(text, rules):
    """The reason of the first rule the text breaks, or None."""
    return next((reason for pattern, reason in rules if re.search(pattern, text)), None)
