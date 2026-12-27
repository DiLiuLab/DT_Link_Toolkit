#!/usr/bin/env python3
"""Universal launcher for the DT Link Toolkit.

Starts any of the toolkit's tools from one entry point, as a small graphical
launcher or from the command line:

    DT_Link_Toolkit.py                       graphical launcher (no arguments)
    DT_Link_Toolkit.py <tool> [arguments]    run one tool directly
    DT_Link_Toolkit.py --list                show what each tool resolves to
    DT_Link_Toolkit.py --menu                text menu instead of the GUI

Tools:
    draw             DT diagram drawing and 3-D XYZ export
    strand-passage   Strand-passage explorer (GUI / --nongui / --demo)
    score            Diagram generation, deduplication, and scoring
    puncture         Atlas of the plane drawings, one per punctured face
    grid             Minimal grid diagram (arc presentation) and its 3-D lift  (no GUI)
    bing             Bing double of a knot or of one link component  (no GUI)
    canonical        Canonical DT code and diagram symmetry
    crossings        Symmetry-distinct crossings N (exact sphere maps, four materials)
    convert          Convert between DT, Gauss, PD, braid and named codes
    figure           Extract a DT code from a diagram image
    find             Search SnapPy databases for a DT match  (no GUI)

The three tools marked (no GUI) have no window: they always run with the
arguments given and print their results.

Version-independent tool lookup
-------------------------------
Several tool scripts carry a version number in their filename (for example
``draw_dt_original_labelsV5_5.py``).  The launcher does not hard-code these: for
each tool it takes ``<base>.py`` or ``<base>`` plus a pure version suffix
(``V5_7``, ``_v4_0``, ``_V2_0``; ASCII numbers of 1-3 digits) in this directory,
regular files only, and picks the highest version, compared as numbers, so a newer
``...V5_6.py`` or ``...V6_0.py`` is used automatically once added, with no edit to
this file, and a backup, copy or dated file (``...V5_7_backup.py``) never is.  Every
other resolver in the toolkit uses the same rule.

Interpreter selection
---------------------
The toolkit can run under Sage's Python (which provides the Sage algebra used
for Jones polynomials) or under a plain Python 3.  Neither is always the right
answer, so the launcher *probes* each available interpreter once and caches what
it found:

  * ``tkagg``   -- can matplotlib open a Tk window?  (needed by every GUI tool)
  * ``sage``    -- is the Sage library importable?   (needed for Jones under Sage)
  * ``snappy``  -- is SnapPy importable?
  * ``skimage`` -- is scikit-image importable?       (needed by the figure tool)

A GUI run is then sent to an interpreter whose TkAgg actually works, and a
headless run prefers an interpreter that has Sage.  This matters in practice: a
Sage built against Tcl/Tk 9 can ship a matplotlib whose ``_tkagg`` still expects
Tcl 8, which fails at import with "Failed to load Tcl_SetVar" -- Sage is then
perfectly good for headless work but cannot open a GUI.  A tool can also declare
capability ``needs`` (the figure tool needs ``skimage``, which typically lives in
the plain Python 3 rather than Sage); such a tool is steered to an interpreter
that satisfies them for both its GUI and headless runs.  Override the choice with
``--interp sage`` or ``--interp python``, and re-probe with ``--rescan`` (before or
after ``--list`` and ``--menu``).

The window (2026-12-02: the toolkit's shared look, ``dtlink_ui.py``, a port of the
AZBMOST design; without that file it runs unstyled) lists every tool with its icon,
purpose and resolved script; a click starts it with the arguments typed above the
list, and its "?" shows the tool's ``--help``.  The interpreters are probed in the
background, so a cold Sage start no longer freezes the window, and what a started
tool prints (stdout and stderr) is followed into the log on the right -- tools without
a window (grid, bing, find) used to print only to the terminal the launcher came from,
or nowhere when it was opened from the Dock -- and kept in a file under
``~/.cache/dt_link_toolkit/logs/`` (the newest 40), so a tool keeps running and
writing after the launcher closes.  The tools without a window carry a "no GUI"
tag, here and in ``--help``, ``--list`` and ``--menu``; clicking one with the
Arguments box empty says in the log that it needs arguments, instead of starting
it only for it to stop with its usage message.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

PROJECT_DIR = Path(__file__).resolve().parent
ASSET_DIR = PROJECT_DIR / "assets"
# Borromean rings, drawn by the toolkit's own 2-D engine so the launcher icon is a
# sibling of the other assets/ icons (same tab10 palette, same over/under style).
# Regenerate with:
#   draw_dt_original_labels*.py --dt "DT: [(-12,-10),(-4,-2),(-8,-6)]" \
#       --layout shaped-tutte --tutte-aspect 1.0 --no-tutte-auto-aspect \
#       --line-width 22 --hide-labels --hide-crossing-ids --no-arrows \
#       --dpi 300 --figsize 6 --no-xyz --output icon.png
# then crop to the coloured pixels (this excludes the grey metadata caption),
# pad to a square with a ~7% margin and resize to 256x256 on white.
APP_ICON_PNG = ASSET_DIR / "dt_link_toolkit_icon.png"

CACHE_VERSION = 2   # bumped when the probe's capability set changed (added skimage)
CACHE_DIR = Path(
    os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))
) / "dt_link_toolkit"
CACHE_FILE = CACHE_DIR / "interpreters.json"

PROBE_TIMEOUT = 180  # seconds; a cold Sage start can be slow


# --------------------------------------------------------------------------
# Tools
# --------------------------------------------------------------------------

class Tool(NamedTuple):
    key: str                      # canonical name
    base: str                     # filename stem before any ``V<version>``
    aliases: Tuple[str, ...]
    desc: str
    gui: str                      # "optional" | "default" | "never"
    headless_flags: Tuple[str, ...] = ()
    needs: Tuple[str, ...] = ()   # capabilities the tool requires (probe keys),
    #                               e.g. ("skimage",); steers interpreter choice


# ``gui`` says how the tool decides between a window and a headless run:
#   "optional" -- GUI when given no arguments or --gui   (draw, score, canonical)
#   "default"  -- GUI unless a headless flag is present  (strand-passage)
#   "never"    -- always headless, no window at all      (grid, bing, find);
#                 every list of tools the launcher shows tags these with NO_GUI
NO_GUI = "no GUI"

TOOLS: Tuple[Tool, ...] = (
    Tool(
        key="draw",
        base="draw_dt_original_labels",
        aliases=("draw", "drawing", "labels", "diagram"),
        desc="DT diagram drawing and 3-D XYZ export",
        gui="optional",
    ),
    Tool(
        key="strand-passage",
        base="strand_passage_gui",
        aliases=("strand-passage", "strand_passage", "passage", "gui", "sp"),
        desc="Strand-passage explorer (GUI / --nongui / --demo)",
        gui="default",
        headless_flags=("--nongui", "--demo"),
    ),
    Tool(
        key="score",
        base="score_diagram",
        aliases=("score", "scoring", "diagram-score"),
        desc="Diagram generation, deduplication, and scoring",
        gui="optional",
    ),
    Tool(
        key="puncture",
        base="enumerate_puncturing_dt",
        aliases=("puncture", "punctures", "puncture-atlas", "atlas", "enumerate"),
        desc="Atlas of the plane drawings, one per punctured face",
        gui="optional",
    ),
    Tool(
        key="grid",
        base="grid_diagram",
        aliases=("grid", "grid-diagram", "griddiagram", "arc", "arc-index",
                 "arc-presentation"),
        desc="Minimal grid diagram (arc presentation) of a link, and its 3-D lift",
        gui="never",
    ),
    Tool(
        key="bing",
        base="bing_double",
        aliases=("bing", "bing-double", "bingdouble", "bing_double"),
        desc="Bing double of a knot or of one link component (framing 0 by default)",
        gui="never",
    ),
    Tool(
        key="canonical",
        base="canonical_dt",
        aliases=("canonical", "canonical-dt", "canon", "symmetry"),
        desc="Canonical DT code and diagram symmetry",
        gui="optional",
    ),
    Tool(
        key="crossings",
        base="spheremaps",
        aliases=("crossings", "symmetry-distinct", "sdc", "n-crossings", "spheremaps", "sphere-maps"),
        desc="Symmetry-distinct crossings N (exact sphere maps, four materials)",
        gui="optional",
    ),
    Tool(
        key="convert",
        base="dt_converter",
        aliases=("convert", "converter", "codes", "notation", "dt-convert"),
        desc="Convert between DT, Gauss, PD, braid and named codes",
        gui="optional",
    ),
    Tool(
        key="figure",
        base="figure_to_dt",
        aliases=("figure", "figure-to-dt", "image", "img2dt", "trace"),
        desc="Extract a DT code from a diagram image",
        gui="optional",
        # Needs scikit-image (both trace and fill methods); on this setup only the
        # plain Python 3 has it, not Sage -- so both its GUI and headless runs are
        # steered to a skimage-capable interpreter rather than the usual Sage one.
        needs=("skimage",),
    ),
    Tool(
        key="find",
        base="find_link_in_snappy",
        aliases=("find", "search", "snappy", "find-link"),
        desc="Search SnapPy databases for a DT match",
        gui="never",
    ),
)


def _version_key(version: Optional[str]) -> Tuple[int, ...]:
    """Sort key for a ``V<...>`` filename suffix.

    ``"V5_5"`` -> ``(5, 5)``, ``"V12"`` -> ``(12,)``, no suffix -> ``()``.
    An unversioned file therefore sorts below any versioned one, so a versioned
    script is preferred when both exist.
    """
    if not version:
        return ()
    return tuple(int(n) for n in re.findall(r"[0-9]+", version))


def resolve_script(tool: Tool, root: Path = PROJECT_DIR) -> Optional[Path]:
    """Return the highest-versioned script file for ``tool``, or None."""
    # <base>, optionally followed by a version, then .py -- and nothing else.
    # The repository uses several suffix styles, all of which must be accepted:
    #   draw_dt_original_labelsV5_10.py  V, no separator
    #   link_engine_v4_1.py              _v, lowercase
    #   canonical_dt_V2_1.py             _V, uppercase
    # Requiring a v/V + digit after the optional separator keeps a sibling like
    # ``score_diagram_helper.py`` from being mistaken for the tool.  Since 2026-10-11
    # the suffix must be a PURE version -- 1-3 digit numbers joined by '_' -- the same
    # rule as every other resolver in the toolkit (_versioned_files), so a backup or
    # dated copy (..V5_7_backup.py, ..V5_7_20261011.py), a dotted version or a
    # directory is never launched instead of the real tool.
    pattern = re.compile(
        r"^" + re.escape(tool.base) + r"(?:[_-]?[Vv](?P<ver>[0-9]{1,3}(?:_[0-9]{1,3})*))?\.py$"
    )
    candidates: List[Tuple[Tuple[int, ...], str, Path]] = []
    for path in root.glob(tool.base + "*.py"):
        match = pattern.match(path.name)
        if not match or not path.is_file():
            continue
        candidates.append((_version_key(match.group("ver")), path.name, path))
    if not candidates:
        return None
    candidates.sort()  # highest version last; filename breaks ties
    return candidates[-1][2]


def find_tool(token: str) -> Optional[Tool]:
    needle = token.strip().lower()
    for tool in TOOLS:
        if needle == tool.key or needle in tool.aliases:
            return tool
    return None


def wants_gui(tool: Tool, args: Sequence[str]) -> bool:
    """Will this invocation try to open a window?"""
    if any(a in ("-h", "--help") for a in args):
        return False
    if tool.gui == "never":
        return False
    if "--gui" in args:
        return True
    if tool.gui == "default":
        return not any(a in tool.headless_flags for a in args)
    return not args  # "optional": a window only when given nothing to do


# --------------------------------------------------------------------------
# Interpreters
# --------------------------------------------------------------------------

PROBE_SOURCE = r"""
import json, sys
caps = {"version": sys.version.split()[0]}
try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: F401
    caps["tkagg"] = True
except Exception as exc:
    caps["tkagg"] = False
    caps["tkagg_error"] = "{}: {}".format(type(exc).__name__, exc)[:200]
for mod in ("sage", "snappy", "spherogram", "skimage"):
    try:
        __import__(mod)
        caps[mod] = True
    except Exception:
        caps[mod] = False
sys.stdout.write("DTLT_CAPS " + json.dumps(caps) + "\n")
"""


class Interp(NamedTuple):
    name: str            # "sage" or "python"
    cmd: Tuple[str, ...] # e.g. ("sage", "-python") or ("/usr/bin/python3",)
    caps: Dict[str, object]

    @property
    def display(self) -> str:
        return " ".join(self.cmd)

    def has(self, cap: str) -> bool:
        return bool(self.caps.get(cap))


def candidate_commands() -> List[Tuple[str, Tuple[str, ...]]]:
    """Interpreters worth probing, best-equipped first."""
    out: List[Tuple[str, Tuple[str, ...]]] = []
    if shutil.which("sage"):
        out.append(("sage", ("sage", "-python")))
    plain = sys.executable or shutil.which("python3") or "python3"
    # If the launcher itself is running under Sage, sys.executable is Sage's
    # Python -- so look up a separate plain python3 rather than duplicating it.
    if "sage" in str(plain).lower():
        plain = shutil.which("python3") or plain
    out.append(("python", (str(plain),)))
    return out


def _cache_key(cmd: Sequence[str]) -> str:
    exe = shutil.which(cmd[0]) or cmd[0]
    try:
        stamp = str(int(os.path.getmtime(exe)))
    except OSError:
        stamp = "0"
    return "{}|{}|{}".format(CACHE_VERSION, " ".join(cmd), stamp)


def _load_cache() -> Dict[str, Dict[str, object]]:
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_cache(cache: Dict[str, Dict[str, object]]) -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        with open(CACHE_FILE, "w", encoding="utf-8") as fh:
            json.dump(cache, fh, indent=2, sort_keys=True)
    except OSError:
        pass  # a probe cache is a convenience, never a hard requirement


def probe(cmd: Sequence[str], rescan: bool = False) -> Dict[str, object]:
    """Ask an interpreter what it can do; cached across runs."""
    key = _cache_key(cmd)
    cache = _load_cache()
    if not rescan and key in cache:
        return dict(cache[key])

    caps: Dict[str, object] = {"tkagg": False, "sage": False, "snappy": False}
    try:
        proc = subprocess.run(
            list(cmd) + ["-c", PROBE_SOURCE],
            capture_output=True, text=True, timeout=PROBE_TIMEOUT,
        )
        for line in proc.stdout.splitlines():
            if line.startswith("DTLT_CAPS "):
                caps = json.loads(line[len("DTLT_CAPS "):])
                break
        else:
            caps["error"] = (proc.stderr.strip().splitlines() or ["no output"])[-1][:200]
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        caps["error"] = "{}: {}".format(type(exc).__name__, exc)[:200]

    caps["probed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    cache[key] = caps
    _save_cache(cache)
    return dict(caps)


def interpreters(rescan: bool = False) -> List[Interp]:
    return [Interp(name, cmd, probe(cmd, rescan)) for name, cmd in candidate_commands()]


def choose_interp(
    need_gui: bool,
    prefer: str = "auto",
    rescan: bool = False,
    needs: Sequence[str] = (),
) -> Tuple[Optional[Interp], List[str]]:
    """Pick an interpreter for this run; also return notes to show the user.

    ``needs`` lists extra capabilities the tool requires (probe keys such as
    ``"skimage"``).  Interpreters that have them are preferred over Sage, and a
    warning is emitted if none can satisfy them.
    """
    found = interpreters(rescan)
    notes: List[str] = []

    def satisfies(interp: Interp) -> bool:
        return all(interp.has(cap) for cap in needs)

    def missing(interp: Interp) -> List[str]:
        return [cap for cap in needs if not interp.has(cap)]

    if prefer in ("sage", "python"):
        for interp in found:
            if interp.name == prefer:
                if need_gui and not interp.has("tkagg"):
                    notes.append(
                        "warning: --interp {} was forced, but its matplotlib cannot "
                        "open a Tk window ({}). The tool will probably fail.".format(
                            prefer, interp.caps.get("tkagg_error", "TkAgg unavailable")
                        )
                    )
                if needs and not satisfies(interp):
                    notes.append("warning: --interp {} is missing {} required by this "
                                 "tool; it may fail.".format(prefer, ", ".join(missing(interp))))
                return interp, notes
        notes.append("error: --interp {} requested but not available".format(prefer))
        return None, notes

    if need_gui:
        # A window is only possible where matplotlib's Tk backend imports.
        usable = [i for i in found if i.has("tkagg")]
        if not usable:
            notes.append(
                "error: no interpreter can open a GUI (matplotlib TkAgg fails "
                "everywhere). Run a headless mode, or repair Tk/matplotlib."
            )
            return None, notes
        # Among GUI-capable interpreters, honour the tool's capability needs
        # first, then prefer one that also has Sage (so Jones stays available).
        pool = [i for i in usable if satisfies(i)] or usable
        best = next((i for i in pool if i.has("sage")), pool[0])
        if needs and not satisfies(best):
            notes.append("warning: {} is missing {} required by this tool; it may fail."
                         .format(best.display, ", ".join(missing(best))))
        elif not needs and not best.has("sage"):
            # Only relevant to the Sage-backed drawing/scoring tools.
            sage_only = next((i for i in found if i.has("sage") and not i.has("tkagg")), None)
            if sage_only is not None:
                notes.append(
                    "note: using {} for the GUI -- {} has Sage but its matplotlib "
                    "cannot open a Tk window ({}). Sage-backed Jones polynomials are "
                    "unavailable in GUI runs until that is fixed; SnapPy still works."
                    .format(best.display, sage_only.display,
                            sage_only.caps.get("tkagg_error", "TkAgg unavailable"))
                )
        return best, notes

    # Headless: honour capability needs first; otherwise Sage gives the fullest algebra.
    pool = [i for i in found if satisfies(i)] if needs else list(found)
    if not pool:
        pool = list(found)
    best = next((i for i in pool if i.has("sage")), pool[0] if pool else None)
    if best is None:
        return None, notes
    if needs and not satisfies(best):
        notes.append("warning: {} is missing {} required by this tool; it may fail."
                     .format(best.display, ", ".join(missing(best))))
    elif not needs and not best.has("sage"):
        notes.append("note: no Sage found; running {} without Sage algebra."
                     .format(best.display))
    return best, notes


# --------------------------------------------------------------------------
# Launching
# --------------------------------------------------------------------------

def build_command(
    tool: Tool,
    args: Sequence[str],
    prefer: str = "auto",
    rescan: bool = False,
) -> Tuple[Optional[List[str]], List[str]]:
    script = resolve_script(tool)
    if script is None:
        return None, ["error: no script for tool '{}' (expected '{}*.py' in {})"
                      .format(tool.key, tool.base, PROJECT_DIR)]
    interp, notes = choose_interp(wants_gui(tool, args), prefer, rescan,
                                  needs=tool.needs)
    if interp is None:
        return None, notes
    return list(interp.cmd) + [str(script)] + list(args), notes


def launch_exec(tool: Tool, args: Sequence[str], prefer: str = "auto",
                rescan: bool = False) -> int:
    """Replace this process with the tool (command-line path)."""
    cmd, notes = build_command(tool, args, prefer, rescan)
    for note in notes:
        sys.stderr.write(note + "\n")
    if cmd is None:
        return 1
    try:
        os.execvp(cmd[0], cmd)
    except OSError as exc:
        sys.stderr.write("error: could not launch {}: {}\n".format(cmd[0], exc))
        return 1
    return 0  # unreachable


def launch_detached(tool: Tool, args: Sequence[str], prefer: str = "auto"):
    """Start the tool as a child process (GUI-launcher path)."""
    cmd, notes = build_command(tool, args, prefer)
    if cmd is None:
        return None, notes
    proc = subprocess.Popen(cmd, cwd=str(PROJECT_DIR))
    return proc, notes


# --------------------------------------------------------------------------
# Graphical launcher
# --------------------------------------------------------------------------

def apply_window_icon(window, tk_module):
    """Apply the launcher icon to a Tk window when the PNG asset exists.

    Optional by design (same convention as the drawing helper): a checkout with
    no ``assets/`` directory, or a Tk build that cannot decode PNG, still runs.
    Returns the PhotoImage (so callers can reuse it) or None.
    """
    if not APP_ICON_PNG.exists():
        return None
    try:
        image = tk_module.PhotoImage(file=str(APP_ICON_PNG))
        window.iconphoto(True, image)
        window._dt_link_toolkit_icon = image      # keep a reference alive
        return image
    except Exception:  # noqa: BLE001
        return None


REPO_URL = "https://github.com/DiLiuLab/DT_Link_Toolkit"
LOG_DIR = CACHE_DIR / "logs"     # one file per tool started from the window (its stdout + stderr)
LOG_KEEP = 40                    # the newest this many run logs are kept


def _load_ui():
    """The toolkit's shared look (dtlink_ui.py beside this file), or None: the
    launcher then runs unstyled, exactly as before the 2026-12 restyle."""
    if str(PROJECT_DIR) not in sys.path:
        sys.path.insert(0, str(PROJECT_DIR))
    try:
        import dtlink_ui  # type: ignore
        return dtlink_ui
    except Exception:  # noqa: BLE001
        return None


def _prune_logs() -> None:
    try:
        logs = sorted(LOG_DIR.glob("*.log"), key=lambda q: q.stat().st_mtime)
        for old in logs[:-LOG_KEEP]:
            old.unlink()
    except OSError:
        pass


ARGS_HELP = """\
The text here is passed, word for word, to the tool you click, as if you had
typed it after the tool's name on the command line:

    DT_Link_Toolkit.py draw --dt "DT: [(4,6,2)]"

is the same as typing  --dt "DT: [(4,6,2)]"  here and clicking draw.

Quote anything that contains spaces.  A DT code with its flip vector (which
fixes the chirality, and for a composite diagram which realisation) is ONE
quoted argument:

    --dt "DT: [(4, 6, 2)], [1,1,0]"

Leave the box empty to open a tool's own window.  The tools tagged "no GUI"
(grid, bing, find) have no window, so they need arguments here, for example
--dt "DT: [(4, 6, 2)]": they run with them, and what they print appears in the
log on the right (and in a log file, whose path the log names).  The ? beside
a tool shows its --help, with every option it takes."""

INTERP_HELP = """\
The toolkit runs under Sage's Python (which brings the Sage algebra) or under
a plain Python 3.  The launcher asks each one once what it can do and keeps
the answer in a cache:

  tkagg     can matplotlib open a Tk window?   (every tool with a window)
  sage      is the Sage library importable?    (Jones polynomials under Sage)
  snappy    is SnapPy importable?
  skimage   is scikit-image importable?        (the figure tool)

A tool with a window is started in an interpreter whose Tk backend works; a
tool without one prefers Sage.  Re-scan asks again, ignoring the cache (a cold
Sage start can take a minute; the window stays usable meanwhile).  On the
command line, --interp sage / --interp python forces the choice."""


def gui_launcher(prefer: str = "auto") -> int:
    try:
        import tkinter as tk
        from tkinter import ttk
    except Exception as exc:
        sys.stderr.write("error: the graphical launcher needs Tkinter: {}\n".format(exc))
        sys.stderr.write("Falling back to the text menu.\n\n")
        return text_menu(prefer)
    import queue
    import threading
    import webbrowser

    ui = _load_ui()
    root = tk.Tk()
    root.title("DT Link Toolkit")
    root.minsize(980, 620)
    icon_image = apply_window_icon(root, tk)
    if ui is not None:
        ui.apply_theme(root, "dt_link")
        ui.fit_geometry(root, 1220, 780)
    events: "queue.Queue[Tuple[str, object]]" = queue.Queue()   # worker threads -> Tk thread
    state: Dict[str, object] = {"probing": False, "help": {}, "running": 0}

    # --- header ---------------------------------------------------------------
    found_scripts = {tool.key: resolve_script(tool) for tool in TOOLS}
    n_found = sum(1 for v in found_scripts.values() if v is not None)
    if ui is not None:
        header = ui.Header(root, "dt_link",
                           subtitle="Draw, score and convert knot and link diagrams from signed DT codes"
                                    "  ·  launcher for its {} tools".format(len(TOOLS)),
                           icon_size=52)
        header.pack(side="top", fill="x")
        ui.Pill(header.title_label.master, text="{} of {} tools found".format(n_found, len(TOOLS)),
                fill=ui.C.SUBTLE, fg=ui.C.TEXT_2, outline=ui.C.BORDER,
                bg=ui.C.BG).pack(side="left", padx=(10, 0), pady=(4, 0))
        right = header.right
        ui.hairline(root).pack(side="top", fill="x")
        link = ttk.Label(right, text=REPO_URL.replace("https://", ""), cursor="hand2", style="Link.TLabel")
        link.pack(anchor="e")
        link.bind("<Button-1>", lambda _e: webbrowser.open_new_tab(REPO_URL))
    else:
        head = ttk.Frame(root, padding=(12, 12, 12, 0))
        head.pack(side="top", fill="x")
        if icon_image is not None:
            try:                                       # ~51 px badge beside the title
                badge = icon_image.subsample(5, 5)
                lbl = ttk.Label(head, image=badge)
                lbl._image = badge                     # keep a reference alive
                lbl.pack(side="left", padx=(0, 10))
            except Exception:  # noqa: BLE001
                pass
        titles = ttk.Frame(head)
        titles.pack(side="left", fill="x", expand=True)
        ttk.Label(titles, text="DT Link Toolkit", font=("TkDefaultFont", 16, "bold")).pack(anchor="w")

    # --- footer (packed before the body, so the body takes what is left) ------
    footer_var = tk.StringVar(value="Probing interpreters ...")
    if ui is not None:
        footer = ui.Footer(root, textvariable=footer_var)
        footer.pack(side="bottom", fill="x")
        ui.hairline(root).pack(side="bottom", fill="x")
        rescan_btn = footer.add_button("Re-scan", lambda: refresh(True))
        footer.add_button("Quit", root.destroy)
    else:
        status = ttk.Frame(root, padding=(12, 8, 12, 12))
        status.pack(side="bottom", fill="x")
        ttk.Label(status, textvariable=footer_var, foreground="#555").pack(side="left")
        ttk.Button(status, text="Quit", command=root.destroy).pack(side="right")
        rescan_btn = ttk.Button(status, text="Re-scan", command=lambda: refresh(True))
        rescan_btn.pack(side="right", padx=(0, 8))

    # --- body -------------------------------------------------------------------
    body = ttk.Frame(root, padding=(22, 16, 22, 16) if ui is not None else 12)
    body.pack(side="top", fill="both", expand=True)
    body.columnconfigure(0, weight=3, uniform="cols")
    body.columnconfigure(1, weight=2, uniform="cols")
    body.rowconfigure(1, weight=1)

    def show_text(key: str, title: str, message: str) -> None:
        if ui is not None:
            ui.show_help(root, title, message, key=key)
            return
        from tkinter import messagebox
        messagebox.showinfo(title, message)

    if ui is not None:
        args_card = ui.Card(body, "Arguments", help_command=lambda: show_text("args", "Arguments", ARGS_HELP),
                            subtitle="optional, passed to the tool you click")
    else:
        args_card = ttk.LabelFrame(body, text="Arguments", padding=10)
    args_card.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
    args_card.columnconfigure(0, weight=1)
    args_var = tk.StringVar()
    args_entry = ttk.Entry(args_card, textvariable=args_var)
    args_entry.grid(row=0, column=0, sticky="ew")
    args_hint = ttk.Label(args_card, style="Hint.TLabel" if ui is not None else "TLabel", justify="left",
              text="For example --dt \"DT: [(4,6,2)]\".  A DT code with its flip vector, which fixes the "
                   "chirality, is one quoted argument: --dt \"DT: [(4, 6, 2)], [1,1,0]\".\n"
                   "Empty: open the tool's own window.  The tools tagged \"no GUI\" have none: they need "
                   "arguments here.")
    args_hint.grid(row=1, column=0, sticky="w", pady=(6, 0))
    # wrap with the card, so a narrow window never cuts the hint off
    args_card.bind("<Configure>", lambda e: args_hint.configure(wraplength=max(200, e.width - 40)), add="+")

    tool_rows: Dict[str, object] = {}
    if ui is not None:
        tools = ui.ToolList(body, title="Tools", columns=2)
        tools.grid(row=1, column=0, sticky="nsew")
        for tool in TOOLS:
            script = found_scripts[tool.key]
            desc = tool.desc + "\n" + (script.name if script is not None else "(not found)")
            if tool.gui == "never":
                desc += "  ·  output in the log"
            row = tools.add(tool.key, command=lambda t=tool: run_tool(t), description=desc,
                            icon="tool:" + tool.key, help_command=lambda t=tool: show_tool_help(t),
                            badge=NO_GUI if tool.gui == "never" else None)
            if script is None:
                row.configure(state="disabled")
            tool_rows[tool.key] = row
    else:
        table = ttk.Frame(body)
        table.grid(row=1, column=0, sticky="nsew")
        table.columnconfigure(1, weight=1)
        for r, tool in enumerate(TOOLS):
            script = found_scripts[tool.key]
            btn = ttk.Button(table, text=tool.key, width=16, command=lambda t=tool: run_tool(t))
            btn.grid(row=r, column=0, sticky="w", pady=3)
            if script is None:
                btn.state(["disabled"])
            cell = ttk.Frame(table)
            cell.grid(row=r, column=1, sticky="we", padx=(10, 0))
            no_gui = tool.gui == "never"
            ttk.Label(cell, text=tool.desc + ("  ({})".format(NO_GUI) if no_gui else "")).pack(anchor="w")
            ttk.Label(cell, text=(script.name if script is not None else "(not found)")
                      + ("  ·  output in the log" if no_gui else ""),
                      foreground="#777").pack(anchor="w")
            tool_rows[tool.key] = btn

    side = ttk.Frame(body)
    side.grid(row=1, column=1, sticky="nsew", padx=(18, 0))
    side.columnconfigure(0, weight=1)
    side.rowconfigure(1, weight=1)
    if ui is not None:
        interp_card = ui.Card(side, "Interpreters",
                              help_command=lambda: show_text("interp", "Interpreters", INTERP_HELP))
    else:
        interp_card = ttk.LabelFrame(side, text="Interpreters", padding=10)
    interp_card.grid(row=0, column=0, sticky="ew")
    interp_card.columnconfigure(0, weight=1)
    interp_body = ttk.Frame(interp_card)
    interp_body.grid(row=0, column=0, sticky="ew")
    interp_body.columnconfigure(0, weight=1)

    if ui is not None:
        log_view = ui.LogView(side, height=12)
        log_view.grid(row=1, column=0, sticky="nsew", pady=(14, 0))
        log = log_view.text
    else:
        log = tk.Text(side, height=8, wrap="word")
        log.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
    log.configure(state="disabled")

    def say(msg: str) -> None:
        text = msg.rstrip("\n") + "\n"
        if ui is not None:
            ui.log_append(log, text)
            return
        log.configure(state="normal")
        log.insert("end", text)
        log.see("end")
        log.configure(state="disabled")

    # --- interpreters (probed in a worker thread: a cold Sage start can take minutes) ----
    def show_interpreters(found: List[Interp], gui_i: Optional[Interp], head_i: Optional[Interp],
                          notes: List[str]) -> None:
        for child in interp_body.winfo_children():
            child.destroy()
        r = 0
        for interp in found:
            caps = [c for c in ("tkagg", "sage", "snappy", "skimage") if interp.has(c)]
            text = "{}  ·  Python {}".format(interp.display, interp.caps.get("version", "?"))
            if ui is not None:
                kind = "ok" if (interp.has("tkagg") or interp.has("sage")) else "warn"
                if interp.caps.get("error"):
                    kind = "error"
                ui.StatusChip(interp_body, text=text, kind=kind, label_style="TLabel").grid(
                    row=r, column=0, sticky="w")
            else:
                ttk.Label(interp_body, text=text).grid(row=r, column=0, sticky="w")
            r += 1
            detail = "has: " + (", ".join(caps) or "none")
            reason = interp.caps.get("error") or (None if interp.has("tkagg") else interp.caps.get("tkagg_error"))
            if reason:
                detail += "  ·  " + ("no GUI: " if not interp.caps.get("error") else "") + str(reason)
            ttk.Label(interp_body, text=detail, style="Hint.TLabel" if ui is not None else "TLabel",
                      wraplength=400, justify="left").grid(row=r, column=0, sticky="w", padx=(16, 0),
                                                          pady=(0, 4))
            r += 1
        for label, interp in (("GUI tools", gui_i), ("headless", head_i)):
            row = ttk.Frame(interp_body)
            row.grid(row=r, column=0, sticky="w", pady=(6 if label == "GUI tools" else 0, 0))
            ttk.Label(row, text=label + "  →  ", style="Field.TLabel" if ui is not None else "TLabel").pack(side="left")
            ttk.Label(row, text=interp.display if interp else "unavailable",
                      style="Strong.TLabel" if ui is not None else "TLabel").pack(side="left")
            r += 1

    def refresh(rescan: bool = False) -> None:
        if state["probing"]:
            return
        state["probing"] = True
        footer_var.set("Probing interpreters ..." + (" (a cold Sage start can take a minute)" if rescan else ""))
        try:
            rescan_btn.state(["disabled"])
        except Exception:  # noqa: BLE001
            pass

        def work() -> None:
            try:
                found = interpreters(rescan)
                gui_i, notes = choose_interp(True, prefer)
                head_i, _ = choose_interp(False, prefer)
                events.put(("probed", (found, gui_i, head_i, notes)))
            except Exception as exc:  # noqa: BLE001
                events.put(("probe-failed", exc))
        threading.Thread(target=work, daemon=True).start()

    def probed(found, gui_i, head_i, notes) -> None:
        state["probing"] = False
        try:
            rescan_btn.state(["!disabled"])
        except Exception:  # noqa: BLE001
            pass
        bits = []
        for interp in found:
            caps = [c for c in ("tkagg", "sage", "snappy", "skimage") if interp.has(c)]
            bits.append("{} [{}]".format(interp.display, ", ".join(caps) or "none"))
        footer_var.set(" | ".join(bits) if bits else "no interpreters found")
        show_interpreters(found, gui_i, head_i, notes)
        say("GUI tools -> {}".format(gui_i.display if gui_i else "unavailable"))
        say("headless   -> {}".format(head_i.display if head_i else "unavailable"))
        for note in notes:
            say(note)

    # --- starting tools ----------------------------------------------------------------
    def run_tool(tool: Tool) -> None:
        try:
            extra = shlex.split(args_var.get().strip())
        except ValueError as exc:
            say("error: could not parse arguments: {}".format(exc))
            return
        if tool.gui == "never" and not extra:
            # started bare it would only stop with its usage message ("give --dt ...")
            say("{0} has no GUI, so it needs arguments: type them in the Arguments box above, for "
                "example --dt \"DT: [(4, 6, 2)]\", and click {0} again.  Its ? lists every option."
                .format(tool.key))
            footer_var.set("{} has no GUI: give it arguments above.".format(tool.key))
            args_entry.focus_set()
            return
        footer_var.set("Starting {} ...".format(tool.key))

        def work() -> None:
            # build_command may probe an interpreter (cold: up to minutes), so off the Tk thread
            cmd, notes = build_command(tool, extra, prefer)
            for note in notes:
                events.put(("say", note))
            if cmd is None:
                events.put(("footer", "Could not start {}.".format(tool.key)))
                return
            events.put(("say", "$ " + " ".join(shlex.quote(c) for c in cmd)))
            try:
                LOG_DIR.mkdir(parents=True, exist_ok=True)
                log_path = LOG_DIR / "{}-{}-{}.log".format(time.strftime("%Y%m%d-%H%M%S"), tool.key, os.getpid())
                fh = open(log_path, "wb")
            except OSError as exc:
                fh, log_path = None, None
                events.put(("say", "warning: no log file ({}); the tool's output goes to this "
                                   "launcher's terminal".format(exc)))
            env = dict(os.environ, PYTHONUNBUFFERED="1")
            try:
                proc = subprocess.Popen(cmd, cwd=str(PROJECT_DIR), env=env,
                                        stdout=fh if fh else None,
                                        stderr=subprocess.STDOUT if fh else None)
            except OSError as exc:
                events.put(("say", "error: could not start {}: {}".format(tool.key, exc)))
                events.put(("footer", "Could not start {}.".format(tool.key)))
                if fh:
                    fh.close()
                return
            finally:
                if fh:
                    fh.close()          # the child holds its own descriptor
            events.put(("started", (tool, log_path)))
            if log_path is None:
                proc.wait()
                events.put(("ended", (tool, proc.returncode)))
                return
            # follow the log file while the tool runs (a file, not a pipe: the tool keeps
            # running, and writing, after this launcher closes)
            echo = sys.stdout.isatty() if hasattr(sys.stdout, "isatty") else False
            with open(log_path, "rb") as follow:
                while True:
                    chunk = follow.read()
                    if chunk:
                        text = chunk.decode("utf-8", "replace")
                        events.put(("output", text))
                        if echo:
                            try:
                                sys.stdout.write(text)
                                sys.stdout.flush()
                            except Exception:  # noqa: BLE001
                                echo = False
                    elif proc.poll() is not None:
                        rest = follow.read()
                        if rest:
                            events.put(("output", rest.decode("utf-8", "replace")))
                        break
                    else:
                        time.sleep(0.2)
            events.put(("ended", (tool, proc.returncode)))
        threading.Thread(target=work, daemon=True).start()

    def show_tool_help(tool: Tool) -> None:
        cache: Dict[str, str] = state["help"]  # type: ignore[assignment]
        if tool.key in cache:
            show_text("tool:" + tool.key, "{} --help".format(tool.key), cache[tool.key])
            return
        say("(reading {} --help ...)".format(tool.key))

        def work() -> None:
            cmd, notes = build_command(tool, ["--help"], prefer)
            if cmd is None:
                events.put(("help", (tool, "\n".join(notes) or "no interpreter for this tool")))
                return
            try:
                out = subprocess.run(cmd, cwd=str(PROJECT_DIR), capture_output=True, text=True,
                                     timeout=PROBE_TIMEOUT)
                text = (out.stdout or "") + (out.stderr or "")
            except (OSError, subprocess.SubprocessError) as exc:
                text = "could not run {} --help: {}".format(tool.key, exc)
            head = "{}  ({})\n{}\n\n".format(tool.key, tool.desc,
                                             found_scripts[tool.key].name if found_scripts[tool.key] else "")
            events.put(("help", (tool, head + text.strip() + "\n")))
        threading.Thread(target=work, daemon=True).start()

    # --- the Tk thread handles every event ---------------------------------------------
    def poll() -> None:
        try:
            while True:
                kind, payload = events.get_nowait()
                if kind == "probed":
                    probed(*payload)  # type: ignore[misc]
                elif kind == "probe-failed":
                    state["probing"] = False
                    footer_var.set("Could not probe the interpreters: {}".format(payload))
                    say("error: could not probe the interpreters: {}".format(payload))
                elif kind == "say":
                    say(str(payload))
                elif kind == "footer":
                    footer_var.set(str(payload))
                elif kind == "output":
                    text = "".join("  " + line for line in str(payload).splitlines(True))
                    if ui is not None:
                        ui.log_append(log, text)
                    else:
                        say(text)
                elif kind == "started":
                    tool, log_path = payload  # type: ignore[misc]
                    state["running"] = int(state["running"]) + 1
                    say("started {} (this launcher stays open){}".format(
                        tool.key, "; its output: {}".format(log_path) if log_path else ""))
                    footer_var.set("Started {}.".format(tool.key))
                elif kind == "ended":
                    tool, rc = payload  # type: ignore[misc]
                    state["running"] = max(0, int(state["running"]) - 1)
                    if rc == 0:
                        say("[ok] {} finished".format(tool.key))
                    else:
                        say("[error] {} exited with code {}".format(tool.key, rc))
                elif kind == "help":
                    tool, text = payload  # type: ignore[misc]
                    state["help"][tool.key] = text  # type: ignore[index]
                    show_text("tool:" + tool.key, "{} --help".format(tool.key), text)
        except queue.Empty:
            pass
        root.after(100, poll)

    _prune_logs()
    root.after(50, refresh)
    root.after(100, poll)
    root.mainloop()
    return 0


# --------------------------------------------------------------------------
# Text interface
# --------------------------------------------------------------------------

def _no_gui_tag(tool: Tool) -> str:
    """'  (no GUI)' for a tool without a window, '' otherwise (the text lists' tag)."""
    return "  ({})".format(NO_GUI) if tool.gui == "never" else ""


def print_usage(stream=sys.stdout) -> None:
    width = max(len(t.key) for t in TOOLS)
    stream.write("DT Link Toolkit launcher\n\n")
    stream.write("Usage: DT_Link_Toolkit.py [<tool> [tool arguments...]]\n\n")
    stream.write("Tools:\n")
    for tool in TOOLS:
        stream.write("  {:<{w}}  {}{}\n".format(tool.key, tool.desc, _no_gui_tag(tool), w=width))
    stream.write("\nThe tools marked ({}) have no window: give them their arguments\n"
                 "(<tool> --help lists them).\n".format(NO_GUI))
    stream.write("\nWith no tool, the graphical launcher opens.\n\n")
    stream.write("  --list             show the resolved script and interpreters\n")
    stream.write("  --menu             text menu instead of the graphical launcher\n")
    stream.write("  --interp {auto,sage,python}   force the interpreter\n")
    stream.write("  --rescan           re-probe interpreters, ignoring the cache\n")
    stream.write("  <tool> --help      forward --help to that tool\n")


def print_list(rescan: bool = False, stream=sys.stdout) -> None:
    width = max(len(t.key) for t in TOOLS)
    stream.write("Tools:\n")
    for tool in TOOLS:
        script = resolve_script(tool)
        stream.write("  {:<{w}}  {}{}\n".format(
            tool.key, script.name if script else "(not found)", _no_gui_tag(tool), w=width))
    stream.write("\nInterpreters:\n")
    for interp in interpreters(rescan):
        caps = [c for c in ("tkagg", "sage", "snappy", "skimage") if interp.has(c)]
        stream.write("  {:<24} [{}]\n".format(interp.display, ", ".join(caps) or "none"))
        if not interp.has("tkagg") and interp.caps.get("tkagg_error"):
            stream.write("  {:<24}  no GUI: {}\n".format("", interp.caps["tkagg_error"]))
    gui_i, notes = choose_interp(True)
    head_i, _ = choose_interp(False)
    stream.write("\nGUI tools -> {}\n".format(gui_i.display if gui_i else "unavailable"))
    stream.write("headless  -> {}\n".format(head_i.display if head_i else "unavailable"))
    for note in notes:
        stream.write(note + "\n")


def text_menu(prefer: str = "auto") -> int:
    print("DT Link Toolkit -- choose a tool:\n")
    for i, tool in enumerate(TOOLS, 1):
        script = resolve_script(tool)
        print("  {}. {:<15} {}{}".format(i, tool.key, tool.desc, _no_gui_tag(tool)))
        print("     {}".format(script.name if script else "(not found)"))
    print("  q. quit\n")
    try:
        choice = input("Enter a number (1-{}) or q: ".format(len(TOOLS))).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return 130
    if choice.lower() in ("q", "quit", "exit", ""):
        return 0
    if choice.isdigit() and 1 <= int(choice) <= len(TOOLS):
        return launch_exec(TOOLS[int(choice) - 1], [], prefer)
    sys.stderr.write("error: invalid choice '{}'\n".format(choice))
    return 2


# --------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    prefer = "auto"
    rescan = False
    show = None                   # "list" or "menu", shown once every option is read
    # Launcher-level options may only appear before the tool name; everything
    # after the tool name belongs to the tool.
    while args and args[0].startswith("-"):
        opt = args[0]
        if opt in ("-h", "--help"):
            print_usage()
            return 0
        if opt in ("-l", "--list"):
            args.pop(0)
            show = "list"         # not printed yet: '--list --rescan' used to ignore --rescan
            continue
        if opt == "--menu":
            args.pop(0)
            show = show or "menu"
            continue
        if opt == "--rescan":
            rescan = True
            args.pop(0)
            continue
        if opt == "--interp":
            if len(args) < 2 or args[1] not in ("auto", "sage", "python"):
                sys.stderr.write("error: --interp needs one of: auto, sage, python\n")
                return 2
            prefer = args[1]
            del args[0:2]
            continue
        if opt.startswith("--interp="):
            prefer = opt.split("=", 1)[1]
            if prefer not in ("auto", "sage", "python"):
                sys.stderr.write("error: --interp needs one of: auto, sage, python\n")
                return 2
            args.pop(0)
            continue
        sys.stderr.write("error: unknown option '{}'\n\n".format(opt))
        print_usage(sys.stderr)
        return 2

    if show == "list":
        print_list(rescan)
        return 0
    if show == "menu":
        if rescan:
            interpreters(True)
        return text_menu(prefer)

    if not args:
        if rescan:
            interpreters(True)
        return gui_launcher(prefer)

    tool = find_tool(args[0])
    if tool is None:
        sys.stderr.write("error: unknown tool '{}'\n\n".format(args[0]))
        print_usage(sys.stderr)
        return 2

    # Everything after the tool name is forwarded verbatim (including --help).
    return launch_exec(tool, args[1:], prefer, rescan)


if __name__ == "__main__":
    raise SystemExit(main())
