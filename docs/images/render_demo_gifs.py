"""Render the README's demo GIFs: chat style replays of the server answering a question.

    uv run --no-project --with pillow python docs/images/render_demo_gifs.py docs/images

Every name, address and number in the scenes is invented. The tool names, arguments and answer fields
are the real ones. Uses macOS system fonts (Helvetica Neue, Menlo). Pillow is only needed here, not by
the package.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 2  # draw at 2x, downscale for crisp text
W = 880
SERVER = "copilot-studio-metadata"
# The ochre palette of the banner. The names are historical: NAVY is the ink colour, BLUE the accent.
NAVY, BLUE, CYAN, AMBER, GREEN, GREY = "#111111", "#FF8C42", "#00BCD4", "#B45309", "#15803D", "#444444"
BG, LIGHT, LINE, CARD, RESULT = "#FFBD59", "#F9F8F6", "#111111", "#F9F8F6", "#EFE9DD"
LIGHTS = ("#FF5F57", "#FEBC2E", "#28C840")

SANS = "/System/Library/Fonts/HelveticaNeue.ttc"
MONO = "/System/Library/Fonts/Menlo.ttc"


def font(path, size, index=0):
    return ImageFont.truetype(path, size * S, index=index)


F_TEXT, F_SMALL, F_TITLE = font(SANS, 15), font(SANS, 12), font(SANS, 13, 1)
F_MONO, F_MONO_B = font(MONO, 12), font(MONO, 12, 1)


def wrap(draw, text, fnt, width):
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            trial = f"{line} {word}".strip()
            if draw.textlength(trial, font=fnt) <= width:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def typed(text, part):
    """The first `part` (0..1) of the words of a text, for the typing effect."""
    words = text.split(" ")
    return " ".join(words[: max(1, int(len(words) * part))])


class Scene:
    """steps: ("user", text) | ("tool", name, args, [result lines]) | ("assistant", text)."""

    def __init__(self, steps):
        self.steps = steps
        self.frames, self.durations = [], []
        self.h = self._draw(ImageDraw.Draw(Image.new("RGB", (10, 10))), paint=False)

    def _draw(self, d, upto=None, part=1.0, tool_done=True, paint=True):
        """Draw every step up to `upto`; the last one partly. Returns the height used."""
        y, pad = 56 * S, 28 * S
        steps = self.steps if upto is None else self.steps[: upto + 1]
        for i, step in enumerate(steps):
            last = upto is not None and i == upto
            if step[0] == "user":
                inner = int(W * S * 0.68) - 32 * S
                lines = wrap(d, step[1], F_TEXT, inner)
                shown = wrap(d, typed(step[1], part), F_TEXT, inner) if last and part < 1 else lines
                bw = max(d.textlength(line, font=F_TEXT) for line in lines) + 32 * S
                bh = len(lines) * 22 * S + 22 * S
                x0 = W * S - pad - bw
                if paint:
                    d.rounded_rectangle([x0, y, W * S - pad, y + bh], 16 * S, fill=LIGHT)
                    for j, line in enumerate(shown):
                        d.text((x0 + 16 * S, y + 11 * S + j * 22 * S), line, font=F_TEXT, fill=NAVY)
                y += bh + 18 * S
            elif step[0] == "tool":
                _, name, args, result = step
                x0, x1 = pad, W * S - pad
                arg_lines = wrap(d, args, F_MONO, x1 - x0 - 32 * S)
                done = not last or tool_done
                n_res = max(1, int(len(result) * part)) if last and done and part < 1 else len(result)
                head = 34 * S + len(arg_lines) * 18 * S
                res_h = len(result) * 18 * S + 20 * S if done or not paint else 0
                bh = head + res_h + 8 * S
                if paint:
                    d.rounded_rectangle([x0, y, x1, y + bh], 12 * S, fill=CARD, outline=LINE, width=S * 2)
                    d.rounded_rectangle([x0 + 14 * S, y + 12 * S, x0 + 30 * S, y + 28 * S], 4 * S, fill=BLUE)
                    d.text((x0 + 40 * S, y + 12 * S), SERVER, font=F_SMALL, fill=GREY)
                    tx = x0 + 40 * S + d.textlength(SERVER + "  ", font=F_SMALL)
                    d.text((tx, y + 11 * S), name, font=F_MONO_B, fill=NAVY)
                    status = "done" if done else "running…"
                    sx = x1 - 14 * S - d.textlength(status, font=F_SMALL)
                    d.text((sx, y + 12 * S), status, font=F_SMALL, fill=GREEN if done else AMBER)
                    for j, line in enumerate(arg_lines):
                        d.text((x0 + 16 * S, y + 34 * S + j * 18 * S), line, font=F_MONO, fill=GREY)
                    if res_h:
                        ry = y + head
                        d.rounded_rectangle([x0 + 10 * S, ry, x1 - 10 * S, ry + res_h], 8 * S, fill=RESULT)
                        for j, line in enumerate(result[:n_res]):
                            d.text((x0 + 22 * S, ry + 10 * S + j * 18 * S), line, font=F_MONO, fill=NAVY)
                y += bh + 14 * S
            else:
                inner = W * S - 2 * pad - 8 * S
                lines = wrap(d, step[1], F_TEXT, inner)
                shown = wrap(d, typed(step[1], part), F_TEXT, inner) if last and part < 1 else lines
                if paint:
                    d.ellipse([pad, y + 3 * S, pad + 14 * S, y + 17 * S], fill=CYAN)
                    for j, line in enumerate(shown):
                        d.text((pad + 24 * S, y + j * 23 * S), line, font=F_TEXT, fill=NAVY)
                y += len(lines) * 23 * S + 16 * S
        return y + 12 * S

    def _frame(self, upto, part=1.0, tool_done=True, ms=80):
        im = Image.new("RGB", (W * S, self.h), BG)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W * S, 40 * S], fill=NAVY)
        for k, colour in enumerate(LIGHTS):
            d.ellipse([16 * S + k * 20 * S, 14 * S, 28 * S + k * 20 * S, 26 * S], fill=colour)
        d.text((86 * S, 12 * S), f"Claude  ·  {SERVER}", font=F_TITLE, fill="#FFFFFF")
        self._draw(d, upto=upto, part=part, tool_done=tool_done)
        self.frames.append(im.resize((W, self.h // S), Image.LANCZOS))
        self.durations.append(ms)

    def render(self, out):
        for i, step in enumerate(self.steps):
            if step[0] == "user":
                for k in range(1, 9):
                    self._frame(i, part=k / 8, ms=70)
                self._frame(i, ms=500)
            elif step[0] == "tool":
                self._frame(i, tool_done=False, ms=900)
                for k in range(1, len(step[3]) + 1):
                    self._frame(i, part=k / len(step[3]), ms=140)
                self._frame(i, ms=600)
            else:
                for k in range(1, 11):
                    self._frame(i, part=k / 10, ms=90)
                self._frame(i, ms=4500)
        base = self.frames[-1].quantize(colors=240, method=Image.Quantize.MEDIANCUT).getpalette()[: 240 * 3]
        for colour in (BG, CARD, RESULT, LIGHT, LINE, NAVY, BLUE, CYAN, AMBER, GREEN, GREY, *LIGHTS):
            base += [int(colour[i : i + 2], 16) for i in (1, 3, 5)]  # small accents lose the vote in median cut: pin them
        pal = Image.new("P", (1, 1))
        pal.putpalette(base + [0] * (768 - len(base)))
        frames = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in self.frames]
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=self.durations, loop=0, optimize=True)
        return out


SCENES = {
    "demo-governance.gif": Scene(
        [
            ("user", "Which agents can be used without signing in, and which of those reach SharePoint?"),
            (
                "tool",
                "list_agents",
                'authentication="none"',
                [
                    "agents_total: 14   matched: 3",
                    "  Order Desk     owner: Dana Reyes   knowledge_source_count: 2   action_count: 1",
                    "  Visitor Help   owner: Sam Okafor   knowledge_source_count: 1   action_count: 0",
                    "  Returns Bot    owner: Dana Reyes   knowledge_source_count: 0   action_count: 0",
                ],
            ),
            (
                "tool",
                "find_agents_using",
                'what="sharepoint", kind="knowledge_site"',
                [
                    "agents_matched: 5   agents_total: 14",
                    "  Order Desk     https://contoso.sharepoint.com/sites/policies",
                    "  Visitor Help   https://contoso.sharepoint.com/sites/policies",
                    "  HR Assistant   https://contoso.sharepoint.com/sites/hr-handbook",
                    "  … 2 more agents, both with sign in",
                ],
            ),
            (
                "assistant",
                "Three agents need no sign in: Order Desk, Visitor Help and Returns Bot. Order Desk and "
                "Visitor Help both answer from the Policies SharePoint site, so anyone with the link can ask "
                "about that content. Returns Bot has no knowledge or actions yet.",
            ),
        ]
    ),
    "demo-impact.gif": Scene(
        [
            ("user", "What breaks if we retire the Office 365 Outlook connection?"),
            (
                "tool",
                "find_agents_using",
                'what="office365", kind="connector"',
                [
                    "agents_matched: 4   agents_total: 14",
                    "values: office365   agents: 4",
                    "  HR Assistant     via: Send an email (V2)        published: true",
                    "  Order Desk       via: Send order confirmation   published: true",
                    "  IT Helpdesk      via: Get calendar view         published: true",
                    "  Onboarding Bot   via: Send welcome mail         published: false",
                ],
            ),
            (
                "tool",
                "find_agents_using",
                'what="Maker", kind="credential_mode"',
                [
                    "agents_matched: 2   agents_total: 14",
                    "  Order Desk       via: Send order confirmation",
                    "  Onboarding Bot   via: Send welcome mail",
                ],
            ),
            (
                "assistant",
                "Four agents use that connection: HR Assistant, Order Desk, IT Helpdesk and Onboarding Bot. "
                "Three are published, so users would notice at once. Two of the actions run on the maker's "
                "own credentials for every user. Review those before you replace the connection.",
            ),
        ]
    ),
    "demo-changes.gif": Scene(
        [
            ("user", "What changed in our agents since last Monday?"),
            (
                "tool",
                "diff_snapshot",
                "(no arguments: list the saved snapshots)",
                [
                    "snapshots:",
                    "  agents-20260608T070000Z-weekly.json",
                    "  agents-20260601T070000Z-weekly.json",
                ],
            ),
            (
                "tool",
                "diff_snapshot",
                'older="agents-20260601T070000Z-weekly.json"',
                [
                    "agents_added: Visitor Help (owner: Sam Okafor)",
                    "agents_changed: 2   agents_unchanged: 11",
                    "  Order Desk     authentication: was Integrated (Microsoft Entra ID), now None",
                    "                 components_changed: topic: Refund policy",
                    "  HR Assistant   components_added: action: Send an email (V2)",
                ],
            ),
            (
                "assistant",
                "One new agent, Visitor Help, and two changed ones. Look at Order Desk first: sign in was "
                "switched off and its Refund policy topic was edited. HR Assistant gained an action that "
                "sends mail.",
            ),
        ]
    ),
}

if __name__ == "__main__":
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, scene in SCENES.items():
        path = scene.render(out_dir / name)
        print(path, f"{path.stat().st_size / 1024:.0f} KB", f"{len(scene.frames)} frames", f"{W}x{scene.h // S}")
