import ctypes
import math
import os
import re
import shutil
import sys


MPGNATIONAL = 25.6
CPGNATIONAL = 3.16

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
BOX_WIDTH = 70


class Style:
    """ANSI color/style palette with automatic TTY, NO_COLOR, and Windows support."""

    def __init__(self, enabled=None):
        if enabled is None:
            enabled = self._detect_color_support()
        self.enabled = enabled

    @staticmethod
    def _enable_windows_ansi():
        if os.name != "nt":
            return True
        try:
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
            mode = ctypes.c_ulong()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                # ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
                return True
        except Exception:
            pass
        return False

    @classmethod
    def _detect_color_support(cls):
        if "--no-color" in sys.argv or os.environ.get("NO_COLOR") is not None:
            return False
        if os.environ.get("FORCE_COLOR"):
            return True
        if not sys.stdout.isatty():
            return False
        if os.environ.get("TERM") == "dumb":
            return False
        return cls._enable_windows_ansi()

    def _code(self, code):
        return f"\033[{code}m" if self.enabled else ""

    @property
    def reset(self):
        return self._code("0")

    def paint(self, text, *codes):
        if not self.enabled or not codes:
            return str(text)
        prefix = "".join(self._code(c) for c in codes)
        return f"{prefix}{text}{self.reset}"

    def bold(self, text):
        return self.paint(text, "1")

    def dim(self, text):
        return self.paint(text, "2")

    def cyan(self, text, bold=False):
        return self.paint(text, "1", "96") if bold else self.paint(text, "36")

    def bright_cyan(self, text, bold=False):
        return self.paint(text, "1", "96") if bold else self.paint(text, "96")

    def green(self, text, bold=False):
        return self.paint(text, "1", "92") if bold else self.paint(text, "92")

    def yellow(self, text, bold=False):
        return self.paint(text, "1", "93") if bold else self.paint(text, "93")

    def red(self, text, bold=False):
        return self.paint(text, "1", "91") if bold else self.paint(text, "91")

    def magenta(self, text, bold=False):
        return self.paint(text, "1", "95") if bold else self.paint(text, "95")

    def blue(self, text, bold=False):
        return self.paint(text, "1", "94") if bold else self.paint(text, "94")


class Glyphs:
    """Box-drawing and status symbols with automatic ASCII fallback."""

    def __init__(self, use_unicode=None):
        if use_unicode is None:
            use_unicode = self._detect_unicode()
        self.use_unicode = use_unicode

        if use_unicode:
            self.tl, self.tr = "╭", "╮"
            self.bl, self.br = "╰", "╯"
            self.h, self.v = "─", "│"
            self.ltee, self.rtee = "├", "┤"
            self.ttee, self.btee = "┬", "┴"
            self.cross = "┼"
            self.fill, self.empty = "█", "░"
            self.diamond = "◆"
            self.dot = "●"
            self.prompt = "❯"
            self.up, self.down = "▲", "▼"
            self.check, self.fail = "✓", "✕"
            self.arrow = "→"
        else:
            self.tl = self.tr = self.bl = self.br = "+"
            self.h, self.v = "-", "|"
            self.ltee = self.rtee = self.ttee = self.btee = self.cross = "+"
            self.fill, self.empty = "#", "-"
            self.diamond = "*"
            self.dot = "o"
            self.prompt = ">"
            self.up, self.down = "^", "v"
            self.check, self.fail = "+", "x"
            self.arrow = "->"

    @staticmethod
    def _detect_unicode():
        if "--ascii" in sys.argv:
            return False
        encoding = (getattr(sys.stdout, "encoding", None) or "").lower().replace("-", "")
        return encoding in ("utf8", "utf16", "utf32")


STYLE = Style()
GLYPHS = Glyphs()


# ---------------------------------------------------------------------------
# Terminal Layout & Rendering Helpers
# ---------------------------------------------------------------------------


def visible_len(text):
    """Return display length of text excluding ANSI escape codes."""
    return len(ANSI_RE.sub("", text))


def truncate_ansi(text, max_width):
    """Clip text to max_width visible columns while preserving ANSI resets."""
    if max_width <= 0:
        return ""
    if visible_len(text) <= max_width:
        return text

    out = []
    visible = 0
    pos = 0
    limit = max(max_width - 1, 0)
    for match in ANSI_RE.finditer(text):
        chunk = text[pos : match.start()]
        for ch in chunk:
            if visible >= limit:
                break
            out.append(ch)
            visible += 1
        if visible >= limit:
            break
        out.append(match.group(0))
        pos = match.end()
    else:
        for ch in text[pos:]:
            if visible >= limit:
                break
            out.append(ch)
            visible += 1

    ellipsis = "…" if GLYPHS.use_unicode and max_width > 1 else ("." if max_width > 1 else "")
    suffix = STYLE.reset if STYLE.enabled else ""
    return "".join(out) + ellipsis + suffix


def pad_cell(text, width, align="left"):
    """Pad or clip ANSI-styled text to fit an exact visible column width."""
    clipped = truncate_ansi(text, width)
    gap = width - visible_len(clipped)
    if gap <= 0:
        return clipped
    if align == "right":
        return (" " * gap) + clipped
    if align == "center":
        left = gap // 2
        return (" " * left) + clipped + (" " * (gap - left))
    return clipped + (" " * gap)


def left_margin():
    """Return subtle indentation when the terminal has room for it."""
    cols = shutil.get_terminal_size(fallback=(80, 24)).columns
    return "  " if cols >= BOX_WIDTH + 4 else ""


def clear_screen():
    """Clear the terminal only in interactive TTY sessions."""
    if sys.stdout.isatty() and os.environ.get("TERM") != "dumb":
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()


def border_paint(text, accent="cyan"):
    if accent == "green":
        return STYLE.green(text)
    if accent == "yellow":
        return STYLE.yellow(text)
    if accent == "red":
        return STYLE.red(text)
    if accent == "magenta":
        return STYLE.magenta(text)
    if accent == "dim":
        return STYLE.dim(text)
    return STYLE.cyan(text)


def render_top_border(width=BOX_WIDTH, title="", accent="cyan"):
    inner = width - 2
    if not title:
        return border_paint(GLYPHS.tl + (GLYPHS.h * inner) + GLYPHS.tr, accent)

    label = f" {title} "
    label_len = visible_len(label)
    if label_len >= inner - 2:
        label = truncate_ansi(label, inner - 2)
        label_len = visible_len(label)
    left_bar = 2
    right_bar = inner - left_bar - label_len
    return (
        border_paint(GLYPHS.tl + (GLYPHS.h * left_bar), accent)
        + STYLE.bold(label)
        + border_paint((GLYPHS.h * right_bar) + GLYPHS.tr, accent)
    )


def render_bottom_border(width=BOX_WIDTH, accent="cyan"):
    return border_paint(GLYPHS.bl + (GLYPHS.h * (width - 2)) + GLYPHS.br, accent)


def render_box_line(content, width=BOX_WIDTH, accent="cyan", pad_x=2):
    inner = width - 2 - (pad_x * 2)
    body = pad_cell(content, inner)
    side = border_paint(GLYPHS.v, accent)
    return f"{side}{' ' * pad_x}{body}{' ' * pad_x}{side}"


def render_box(lines, title="", width=BOX_WIDTH, accent="cyan", pad_x=2):
    margin = left_margin()
    rendered = [margin + render_top_border(width=width, title=title, accent=accent)]
    for line in lines:
        rendered.append(margin + render_box_line(line, width=width, accent=accent, pad_x=pad_x))
    rendered.append(margin + render_bottom_border(width=width, accent=accent))
    return "\n".join(rendered)


def render_bar(ratio, width=10, color="cyan"):
    """Render a compact horizontal bar for a ratio clamped to [0, 1]."""
    clamped = max(0.0, min(1.0, ratio))
    filled = int(round(clamped * width))
    empty = width - filled
    fill_str = GLYPHS.fill * filled
    empty_str = STYLE.dim(GLYPHS.empty * empty)
    if color == "green":
        fill_str = STYLE.green(fill_str)
    elif color == "yellow":
        fill_str = STYLE.yellow(fill_str)
    elif color == "red":
        fill_str = STYLE.red(fill_str)
    elif color == "magenta":
        fill_str = STYLE.magenta(fill_str)
    else:
        fill_str = STYLE.bright_cyan(fill_str)
    return fill_str + empty_str


def render_welcome_banner():
    logo = [
        STYLE.bright_cyan("   ______   ___    ____        ______ ____   _____ ______", bold=True),
        STYLE.bright_cyan("  / ____/  /   |  / __ \\      / ____// __ \\ / ___//_  __/", bold=True),
        STYLE.cyan(" / /      / /| | / /_/ /____ / /    / / / / \\__ \\  / /   "),
        STYLE.cyan("/ /___   / ___ |/ _, _//___// /___ / /_/ / ___/ / / /    "),
        STYLE.blue("\\____/  /_/  |_/_/ |_|      \\____/ \\____/ /____/ /_/     "),
    ]
    inner = BOX_WIDTH - 6
    rows = [pad_cell(line, inner, align="center") for line in logo]
    rows.append(STYLE.dim(GLYPHS.h * inner))

    left_tag = f"{STYLE.bright_cyan(GLYPHS.diamond, bold=True)} {STYLE.bold('Fuel & Trip Cost Calculator')}"
    right_tag = STYLE.dim(f"Baseline: {MPGNATIONAL:.1f} MPG {GLYPHS.v} ${CPGNATIONAL:.2f}/gal")
    gap = max(1, inner - visible_len(left_tag) - visible_len(right_tag))
    rows.append(left_tag + (" " * gap) + right_tag)

    print()
    print(render_box(rows, width=BOX_WIDTH, accent="cyan", pad_x=2))
    print()


def render_compact_header(specs):
    distance, cpg, mpg = specs
    est_cost = drive_cost(distance, cpg, mpg)
    left = (
        f"{STYLE.bright_cyan(GLYPHS.diamond, bold=True)} "
        f"{STYLE.bold('CAR-COST')}  "
        f"{STYLE.dim(GLYPHS.v)}  "
        f"{STYLE.dim('Fuel & Trip Cost Dashboard')}"
    )
    right = f"{STYLE.dim('Est. Trip:')} {STYLE.green(f'${est_cost:,.2f}', bold=True)}"
    inner = BOX_WIDTH - 6
    gap = max(1, inner - visible_len(left) - visible_len(right))
    line = left + (" " * gap) + right
    print()
    print(render_box([line], width=BOX_WIDTH, accent="cyan", pad_x=2))


def render_specs_panel(specs):
    distance, cpg, mpg = specs
    gallons = distance / mpg
    est_cost = drive_cost(distance, cpg, mpg)

    # Column 1: Distance
    col1 = [
        STYLE.dim("TRIP DISTANCE"),
        STYLE.bold(f"{distance:,.1f} mi"),
        STYLE.cyan(f"{gallons:,.2f} gal used"),
        STYLE.dim(f"Est: ${est_cost:,.2f}"),
    ]

    # Column 2: Cost per Gallon
    cpg_diff = cpg - CPGNATIONAL
    if abs(cpg_diff) < 0.005:
        cpg_badge = STYLE.cyan(f"{GLYPHS.dot} National avg")
    elif cpg_diff < 0:
        cpg_badge = STYLE.green(f"{GLYPHS.down} -${abs(cpg_diff):.2f} vs avg")
    else:
        cpg_badge = STYLE.yellow(f"{GLYPHS.up} +${cpg_diff:.2f} vs avg")
    col2 = [
        STYLE.dim("GAS PRICE"),
        STYLE.bold(f"${cpg:,.2f} / gal"),
        cpg_badge,
        STYLE.dim(f"Nat avg: ${CPGNATIONAL:.2f}"),
    ]

    # Column 3: Fuel Economy
    mpg_diff = mpg - MPGNATIONAL
    if abs(mpg_diff) < 0.05:
        mpg_badge = STYLE.cyan(f"{GLYPHS.dot} National avg")
        bar_color = "cyan"
    elif mpg_diff > 0:
        mpg_badge = STYLE.green(f"{GLYPHS.up} +{mpg_diff:.1f} vs avg")
        bar_color = "green"
    else:
        mpg_badge = STYLE.yellow(f"{GLYPHS.down} -{abs(mpg_diff):.1f} vs avg")
        bar_color = "yellow"

    if mpg >= 40:
        tier = STYLE.green("Eco")
    elif mpg >= 28:
        tier = STYLE.green("Good")
    elif mpg >= 22:
        tier = STYLE.cyan("Avg")
    else:
        tier = STYLE.yellow("Low")
    mpg_bar = f"{render_bar(mpg / 50.0, width=10, color=bar_color)} {tier}"
    col3 = [
        STYLE.dim("FUEL ECONOMY"),
        STYLE.bold(f"{mpg:,.1f} MPG"),
        mpg_badge,
        mpg_bar,
    ]

    # 3 equal cells of 22 chars each + 4 vertical bars = 70 columns
    cell_w = 22
    inner_w = cell_w - 4
    margin = left_margin()
    sep_h = GLYPHS.h * cell_w
    top = border_paint(
        f"{GLYPHS.tl}{sep_h}{GLYPHS.ttee}{sep_h}{GLYPHS.ttee}{sep_h}{GLYPHS.tr}",
        "dim",
    )
    bot = border_paint(
        f"{GLYPHS.bl}{sep_h}{GLYPHS.btee}{sep_h}{GLYPHS.btee}{sep_h}{GLYPHS.br}",
        "dim",
    )
    v = border_paint(GLYPHS.v, "dim")

    print(margin + top)
    for row_idx in range(4):
        c1 = f"  {pad_cell(col1[row_idx], inner_w)}  "
        c2 = f"  {pad_cell(col2[row_idx], inner_w)}  "
        c3 = f"  {pad_cell(col3[row_idx], inner_w)}  "
        print(f"{margin}{v}{c1}{v}{c2}{v}{c3}{v}")
    print(margin + bot)


def render_menu():
    left_w = 34
    right_w = 33
    margin = left_margin()
    accent = "cyan"

    def key(num, color="cyan"):
        tag = f"[{num}]"
        if color == "green":
            return STYLE.green(tag, bold=True)
        if color == "magenta":
            return STYLE.magenta(tag, bold=True)
        if color == "red":
            return STYLE.red(tag, bold=True)
        return STYLE.bright_cyan(tag, bold=True)

    left_rows = [
        STYLE.dim("EDIT PARAMETERS"),
        f"{key('1')} Edit Distance",
        f"{key('2')} Edit Cost per Gallon",
        f"{key('3')} Edit Miles per Gallon",
        "",
    ]
    right_rows = [
        STYLE.dim("CALCULATE"),
        f"{key('4', 'green')} Cost to Drive",
        f"{key('5', 'green')} Miles per Tank",
        f"{key('6', 'green')} Miles per Dollar",
        f"{key('7', 'green')} Money per Mile",
    ]

    v = border_paint(GLYPHS.v, accent)
    div = border_paint(GLYPHS.v, "dim")

    print(margin + render_top_border(width=BOX_WIDTH, title="ACTIONS", accent=accent))
    for l_item, r_item in zip(left_rows, right_rows):
        l_cell = f"  {pad_cell(l_item, left_w - 4)}  "
        r_cell = f"  {pad_cell(r_item, right_w - 4)}  "
        print(f"{margin}{v}{l_cell}{div}{r_cell}{v}")

    mid = (
        border_paint(GLYPHS.ltee, accent)
        + border_paint(GLYPHS.h * left_w, "dim")
        + border_paint(GLYPHS.btee, "dim")
        + border_paint(GLYPHS.h * right_w, "dim")
        + border_paint(GLYPHS.rtee, accent)
    )
    print(margin + mid)

    footer_left = f"{key('0', 'magenta')} Full Trip Summary"
    footer_right = f"{key('8', 'red')} Exit {STYLE.dim('(or q)')}"
    footer_line = pad_cell(footer_left, 35) + footer_right
    print(margin + render_box_line(footer_line, width=BOX_WIDTH, accent=accent, pad_x=2))
    print(margin + render_bottom_border(width=BOX_WIDTH, accent=accent))


def render_notice(notice):
    """Display the latest result card or status message."""
    if not notice:
        return
    title, lines, accent = notice
    print(render_box(lines, title=title, width=BOX_WIDTH, accent=accent, pad_x=2))


def render_goodbye():
    lines = [
        f"{STYLE.bright_cyan(GLYPHS.diamond, bold=True)} {STYLE.bold('Thanks for using CAR-COST!')} {STYLE.dim('Drive safe.')}",
        STYLE.dim("     ______"),
        STYLE.yellow("    /|_||_\\`.__   ") + STYLE.dim("~ ~ ~"),
        STYLE.yellow("   (   _    _ _\\  ") + STYLE.dim("  ~ ~"),
        STYLE.dim("   =`-(_)--(_)-'"),
    ]
    print()
    print(render_box(lines, title="GOODBYE", width=BOX_WIDTH, accent="cyan", pad_x=2))
    print()


# ---------------------------------------------------------------------------
# Validated Input Prompts
# ---------------------------------------------------------------------------


def prompt_float(label, hint=None, allow_zero_default=None, allow_zero_value=False, step=None):
    """Prompt for a float with inline validation, hints, and clean styling."""
    margin = left_margin()
    if step:
        print(f"{margin}{STYLE.bright_cyan(f'Step {step}', bold=True)}  {STYLE.bold(label)}")
    else:
        print(f"\n{margin}{STYLE.bold(label)}")
    if hint:
        print(f"{margin}{STYLE.dim(hint)}")

    while True:
        raw = input(f"{margin}{STYLE.bright_cyan(GLYPHS.prompt, bold=True)} ").strip()
        if raw == "" and allow_zero_default is not None:
            if step:
                print()
            return allow_zero_default
        try:
            value = float(raw)
        except ValueError:
            print(
                f"{margin}{STYLE.red(f'{GLYPHS.fail} Invalid number.')} "
                f"{STYLE.dim('Please enter a numeric value (e.g. 25.5).')}"
            )
            continue

        if value < 0:
            print(
                f"{margin}{STYLE.red(f'{GLYPHS.fail} Value cannot be negative.')} "
                f"{STYLE.dim('Please enter a positive number.')}"
            )
            continue

        if value == 0:
            if allow_zero_default is not None:
                if step:
                    print()
                return allow_zero_default
            if not allow_zero_value:
                print(
                    f"{margin}{STYLE.red(f'{GLYPHS.fail} Value must be greater than zero.')}"
                )
                continue

        if step:
            print()
        return value


# ---------------------------------------------------------------------------
# Core Input & Calculation Functions (Original Public API Preserved)
# ---------------------------------------------------------------------------


def distance_assign(step=None):
    return prompt_float(
        "Enter the number of miles that you need to drive:",
        hint="Example: 120.5  (0 or greater)",
        allow_zero_value=True,
        step=step,
    )


def cpg_assign(step=None):
    return prompt_float(
        "Enter the current cost per gallon ($):",
        hint=f"Enter 0 or press Enter to autofill the national average (${CPGNATIONAL:.2f}/gal).",
        allow_zero_default=CPGNATIONAL,
        step=step,
    )


def mpg_assign(step=None):
    return prompt_float(
        "Enter your car's miles per gallon (MPG):",
        hint=f"Enter 0 or press Enter to autofill the national average ({MPGNATIONAL:.1f} MPG).",
        allow_zero_default=MPGNATIONAL,
        step=step,
    )


def drive_cost(distance, cpg, mpg):
    gallons = distance / mpg
    cost = gallons * cpg
    return cost


def prompt_tank_size(last_tank=None):
    if last_tank is not None:
        hint = f"Press Enter to reuse {last_tank:g} gallons, or enter a new capacity."
        return prompt_float(
            "Enter the amount of gallons of gas your car can hold:",
            hint=hint,
            allow_zero_default=last_tank,
        )
    return prompt_float(
        "Enter the amount of gallons of gas your car can hold:",
        hint="Example: 14.5  (must be greater than 0)",
    )


def miles_tank(mpg, tank=None):
    if tank is None:
        tank = prompt_tank_size()
    return tank * mpg


def miles_dollar(cpg, mpg):
    return mpg / cpg


def money_mile(cpg, mpg):
    return cpg / mpg


# ---------------------------------------------------------------------------
# Result Card Builders
# ---------------------------------------------------------------------------


def build_drive_cost_card(specs):
    distance, cpg, mpg = specs
    cost = drive_cost(distance, cpg, mpg)
    gallons = distance / mpg
    nat_cost = drive_cost(distance, CPGNATIONAL, MPGNATIONAL)
    diff = cost - nat_cost

    max_cost = max(cost, nat_cost)
    if max_cost > 0:
        user_ratio = cost / max_cost
        nat_ratio = nat_cost / max_cost
    else:
        user_ratio = nat_ratio = 0.0

    user_color = "green" if diff <= 0 else "yellow"
    lines = [
        f"{STYLE.dim('Approximate cost to drive:')}  {STYLE.green(f'${cost:,.2f}', bold=True)}",
        f"{STYLE.dim('Fuel required:')}              {STYLE.bold(f'{gallons:,.2f} gal')} "
        f"{STYLE.dim(f'({distance:,.1f} mi @ {mpg:,.1f} MPG)')}",
        "",
        f"{STYLE.dim('Your Trip ')} {render_bar(user_ratio, width=22, color=user_color)}  {STYLE.bold(f'${cost:,.2f}')}",
        f"{STYLE.dim('Nat. Avg  ')} {render_bar(nat_ratio, width=22, color='cyan')}  {STYLE.dim(f'${nat_cost:,.2f}')}",
    ]

    if nat_cost > 0:
        pct = abs(diff / nat_cost) * 100
        if abs(diff) < 0.005:
            summary = STYLE.cyan(f"{GLYPHS.dot} Matches the national average baseline.")
        elif diff < 0:
            summary = STYLE.green(f"{GLYPHS.down} Saves ${abs(diff):,.2f} ({pct:.1f}%) vs. national average car.")
        else:
            summary = STYLE.yellow(f"{GLYPHS.up} Costs ${diff:,.2f} ({pct:.1f}%) more than national average car.")
        lines.append(summary)

    return ("COST TO DRIVE", lines, "green")


def build_miles_tank_card(specs, tank):
    distance, cpg, mpg = specs
    tank_range = miles_tank(mpg, tank)
    fill_cost = tank * cpg

    lines = [
        f"{STYLE.dim('Full tank range:')}   {STYLE.green(f'{tank_range:,.1f} miles', bold=True)}",
        f"{STYLE.dim('Tank capacity:')}     {STYLE.bold(f'{tank:,.1f} gal')}   "
        f"{STYLE.dim(GLYPHS.v)}   {STYLE.dim('Full fill-up:')} {STYLE.bold(f'${fill_cost:,.2f}')}",
    ]

    if distance > 0:
        tanks_used = distance / tank_range
        if tanks_used <= 1.0:
            remaining_ratio = max(0.0, 1.0 - tanks_used)
            bar_color = "green" if remaining_ratio >= 0.25 else "yellow"
            lines.append("")
            lines.append(
                f"{STYLE.dim('After trip:')} [{render_bar(remaining_ratio, width=18, color=bar_color)}] "
                f"{STYLE.bold(f'{remaining_ratio * 100:.0f}%')} {STYLE.dim('tank remaining')}"
            )
        else:
            stops = math.ceil(tanks_used) - 1
            lines.append("")
            lines.append(
                STYLE.yellow(
                    f"{GLYPHS.up} Your {distance:,.1f} mi trip needs ~{tanks_used:.2f} tanks "
                    f"({stops} refuel {'stop' if stops == 1 else 'stops'})."
                )
            )

    return ("MILES PER TANK", lines, "green")


def build_miles_dollar_card(specs):
    _, cpg, mpg = specs
    mpd = miles_dollar(cpg, mpg)
    nat_mpd = miles_dollar(CPGNATIONAL, MPGNATIONAL)
    diff = mpd - nat_mpd

    if abs(diff) < 0.05:
        badge = STYLE.cyan(f"{GLYPHS.dot} Matches national avg ({nat_mpd:.1f} mi/$1)")
    elif diff > 0:
        badge = STYLE.green(f"{GLYPHS.up} +{diff:.1f} mi/$1 above national avg ({nat_mpd:.1f})")
    else:
        badge = STYLE.yellow(f"{GLYPHS.down} -{abs(diff):.1f} mi/$1 below national avg ({nat_mpd:.1f})")

    arrow = STYLE.dim(GLYPHS.arrow)
    sep = STYLE.dim(GLYPHS.v)
    lines = [
        f"{STYLE.dim('For every $1 spent on gas:')}  {STYLE.green(f'{mpd:,.1f} miles', bold=True)}",
        badge,
        "",
        f"  {STYLE.cyan('$5')}  {arrow} {pad_cell(STYLE.bold(f'{mpd * 5:,.1f} mi'), 14)} {sep}  "
        f"{STYLE.cyan('$20')} {arrow} {STYLE.bold(f'{mpd * 20:,.1f} mi')}",
        f"  {STYLE.cyan('$10')} {arrow} {pad_cell(STYLE.bold(f'{mpd * 10:,.1f} mi'), 14)} {sep}  "
        f"{STYLE.cyan('$50')} {arrow} {STYLE.bold(f'{mpd * 50:,.1f} mi')}",
    ]
    return ("MILES PER DOLLAR", lines, "green")


def build_money_mile_card(specs):
    _, cpg, mpg = specs
    cpm = money_mile(cpg, mpg)
    nat_cpm = money_mile(CPGNATIONAL, MPGNATIONAL)
    diff = cpm - nat_cpm

    if abs(diff) < 0.005:
        badge = STYLE.cyan(f"{GLYPHS.dot} Matches national avg (${nat_cpm:.2f}/mi)")
    elif diff < 0:
        badge = STYLE.green(f"{GLYPHS.down} -${abs(diff):.2f}/mi cheaper than national avg (${nat_cpm:.2f})")
    else:
        badge = STYLE.yellow(f"{GLYPHS.up} +${diff:.2f}/mi above national avg (${nat_cpm:.2f})")

    arrow = STYLE.dim(GLYPHS.arrow)
    sep = STYLE.dim(GLYPHS.v)
    lines = [
        f"{STYLE.dim('Cost per mile driven:')}  {STYLE.green(f'${cpm:.2f} / mi', bold=True)} "
        f"{STYLE.dim(f'({cpm * 100:.1f} cents/mi)')}",
        badge,
        "",
        f"  {STYLE.cyan('10 mi')} {arrow} {pad_cell(STYLE.bold(f'${cpm * 10:,.2f}'), 13)} {sep}  "
        f"{STYLE.cyan('100 mi')} {arrow} {STYLE.bold(f'${cpm * 100:,.2f}')}",
        f"  {STYLE.cyan('50 mi')} {arrow} {pad_cell(STYLE.bold(f'${cpm * 50:,.2f}'), 13)} {sep}  "
        f"{STYLE.cyan('500 mi')} {arrow} {STYLE.bold(f'${cpm * 500:,.2f}')}",
    ]
    return ("MONEY PER MILE", lines, "green")


def build_summary_card(specs, last_tank=None):
    distance, cpg, mpg = specs
    cost = drive_cost(distance, cpg, mpg)
    gallons = distance / mpg
    mpd = miles_dollar(cpg, mpg)
    cpm = money_mile(cpg, mpg)
    nat_cost = drive_cost(distance, CPGNATIONAL, MPGNATIONAL)
    diff = cost - nat_cost

    sep = STYLE.dim(GLYPHS.v)
    lines = [
        f"{pad_cell(STYLE.dim('Trip Cost:') + ' ' + STYLE.green(f'${cost:,.2f}', bold=True), 28)} {sep} "
        f"{STYLE.dim('Fuel Needed:')} {STYLE.bold(f'{gallons:,.2f} gal')}",
        f"{pad_cell(STYLE.dim('Miles / $1:') + ' ' + STYLE.bold(f'{mpd:,.1f} mi'), 28)} {sep} "
        f"{STYLE.dim('Cost / Mile:')} {STYLE.bold(f'${cpm:.2f}')} {STYLE.dim(f'({cpm * 100:.1f}c)')}",
    ]

    if last_tank is not None:
        tank_range = miles_tank(mpg, last_tank)
        lines.append(
            f"{pad_cell(STYLE.dim('Tank Range:') + ' ' + STYLE.bold(f'{tank_range:,.1f} mi'), 28)} {sep} "
            f"{STYLE.dim('Full Fill-Up:')} {STYLE.bold(f'${last_tank * cpg:,.2f}')} {STYLE.dim(f'({last_tank:g} gal)')}"
        )

    max_cost = max(cost, nat_cost)
    if max_cost > 0:
        user_bar = render_bar(cost / max_cost, width=20, color="green" if diff <= 0 else "yellow")
        nat_bar = render_bar(nat_cost / max_cost, width=20, color="cyan")
        lines.append("")
        lines.append(f"{STYLE.dim('Your Trip ')} {user_bar}  {STYLE.bold(f'${cost:,.2f}')}")
        lines.append(f"{STYLE.dim('Nat. Avg  ')} {nat_bar}  {STYLE.dim(f'${nat_cost:,.2f}')}")

    return ("FULL TRIP SUMMARY", lines, "magenta")


# ---------------------------------------------------------------------------
# Main Interactive Loop
# ---------------------------------------------------------------------------


def main():
    try:
        clear_screen()
        render_welcome_banner()
        specs = [
            distance_assign(step="1/3"),
            cpg_assign(step="2/3"),
            mpg_assign(step="3/3"),
        ]
        last_tank = None
        notice = (
            "READY",
            [
                f"{STYLE.green(GLYPHS.check, bold=True)} Specs saved! "
                f"Pick {STYLE.green('4-7', bold=True)} to calculate, or {STYLE.magenta('[0]', bold=True)} for a summary."
            ],
            "green",
        )

        while True:
            clear_screen()
            render_compact_header(specs)
            render_specs_panel(specs)
            render_notice(notice)
            render_menu()

            margin = left_margin()
            choice = input(
                f"\n{margin}{STYLE.bright_cyan(GLYPHS.prompt, bold=True)} "
                f"{STYLE.bold('Select an option')} {STYLE.dim('[0-8, q]')}: "
            ).strip().lower()

            if choice in ("8", "q", "quit", "exit"):
                render_goodbye()
                sys.exit(0)
            elif choice == "1":
                specs[0] = distance_assign()
                notice = (
                    "UPDATED",
                    [f"{STYLE.green(GLYPHS.check, bold=True)} Distance updated to {STYLE.bold(f'{specs[0]:,.1f} miles')}."],
                    "green",
                )
            elif choice == "2":
                specs[1] = cpg_assign()
                tag = " (National Average)" if specs[1] == CPGNATIONAL else ""
                notice = (
                    "UPDATED",
                    [f"{STYLE.green(GLYPHS.check, bold=True)} Gas price updated to {STYLE.bold(f'${specs[1]:,.2f}/gal')}{STYLE.dim(tag)}."],
                    "green",
                )
            elif choice == "3":
                specs[2] = mpg_assign()
                tag = " (National Average)" if specs[2] == MPGNATIONAL else ""
                notice = (
                    "UPDATED",
                    [f"{STYLE.green(GLYPHS.check, bold=True)} Efficiency updated to {STYLE.bold(f'{specs[2]:,.1f} MPG')}{STYLE.dim(tag)}."],
                    "green",
                )
            elif choice == "4":
                notice = build_drive_cost_card(specs)
            elif choice == "5":
                last_tank = prompt_tank_size(last_tank=last_tank)
                notice = build_miles_tank_card(specs, last_tank)
            elif choice == "6":
                notice = build_miles_dollar_card(specs)
            elif choice == "7":
                notice = build_money_mile_card(specs)
            elif choice in ("0", "s", "summary"):
                notice = build_summary_card(specs, last_tank=last_tank)
            else:
                notice = (
                    "INVALID INPUT",
                    [
                        f"{STYLE.red(GLYPHS.fail, bold=True)} {STYLE.bold(repr(choice))} is not valid. "
                        f"Enter {STYLE.cyan('0')}-{STYLE.cyan('8')} or {STYLE.red('q')} to exit."
                    ],
                    "red",
                )
    except (KeyboardInterrupt, EOFError):
        print()
        render_goodbye()
        sys.exit(0)


if __name__ == "__main__":
    main()
