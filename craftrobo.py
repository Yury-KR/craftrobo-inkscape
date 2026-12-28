#!/usr/bin/env python3
"""Cut Inkscape paths on Graphtec Craft ROBO plotters (Windows 10/11).

Talks to the plotter directly over USB: no Graphtec driver, no printer queue.
"""
import ctypes
import gettext
import os
import re

import inkex
from inkex import bezier

import graphtec_usb as usb

TESTED = {"CC330L-20"}
CHUNK = 4096
WRITE_TIMEOUT = 600000        # ms; the plotter accepts data only as fast as it cuts

STEPS = 20                    # plotter steps per mm
WIDTH, HEIGHT = 3800, 5440    # A4 cutting area, as sent by the Graphtec driver
PAGE_W, PAGE_H = 210.0, 297.0
LEFT, TOP = 10.0, 5.0         # page margins outside the cutting area, mm
FLATNESS = 0.02               # mm
END_RESERVE = 27.0            # paper behind the last cut, mm; A4 tested down to 270 mm


def load_translation():
    """Use the language of the Inkscape interface; English if there is no translation."""
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locale")
    languages = None              # Inkscape passes its language in LANGUAGE
    if not os.environ.get("LANGUAGE"):
        code = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        languages = ["ru" if code & 0x3FF == 0x19 else "en"]
    return gettext.translation("craftrobo", folder, languages, fallback=True).gettext


_ = load_translation()
# material: speed, force, blade cap, carrier sheet needed
# Speed and force come from the MEDIA table of inkscape-silhouette, caps and carrier
# sheet from the Graphtec CC300/CC330 manual. Only vinyl is tested on a CC330L-20.
MATERIALS = {
    "vinyl": (5, 10, "blue", False),
    "label": (10, 14, "blue", False),
    "thin": (10, 2, "blue", True),
    "thick": (10, 27, "yellow", True),
    "card": (10, 27, "yellow", True),
    "magnet": (3, 30, "red", True),
}
CAPS = {"blue": _("blue"), "yellow": _("yellow"), "red": _("red")}
ESC, EOT, ETX = "\x1b", "\x04", "\x03"


def build(polylines, speed, force, knife, passes):
    """Return the GP-GL job for polylines given in plotter steps."""
    out = [f"{ESC}{EOT}!{speed}{ETX}FX{force}{ETX}FC{18 if knife else 0}{ETX}",
           f"FU{HEIGHT},{WIDTH}{ETX}FM0{ETX}TB50,1{ETX}FO{HEIGHT}{ETX}",
           f"&100,100,100,\\0,0,Z{WIDTH},{HEIGHT},L0"]
    for _pass in range(passes):
        for line in polylines:
            out.append(",M%d,%d" % line[0])
            out.extend(",D%d,%d" % p for p in line[1:])
    out.append(f",&1,1,1,TB50,0{ETX}FO0{ETX}H,")
    return "".join(out).encode("ascii")


def connect():
    """Return the path of the plotter, repairing the connection if necessary."""
    paths = usb.find()
    if not paths:
        present = usb.plugged()
        if not present:
            raise inkex.AbortExtension(_("Plotter not found. Check the power and the USB cable."))
        name, problem, service = present[0]
        if service != "usbprint":
            raise inkex.AbortExtension(_(
                "The plotter uses the driver \"{driver}\" instead of the standard driver "
                "\"usbprint\" (possibly because of Zadig). Remove it in Device Manager together "
                "with its driver files, then reconnect the plotter."
            ).format(driver=service or "-"))
        question = _(
            "Windows could not start the plotter (code {code}). Set it up again?\n\n"
            "Windows will ask for administrator rights. Cutting starts right after a "
            "successful repair.").format(code=problem)
        if ctypes.windll.user32.MessageBoxW(None, question, "Craft ROBO", 0x10031) != 1:
            raise inkex.AbortExtension(_("The plotter is not connected. Nothing was sent."))
        if not usb.repair(name):
            raise inkex.AbortExtension(_("Permission was not given. Nothing was sent."))
        paths = usb.find()
        if not paths:
            raise inkex.AbortExtension(_(
                "The repair did not help. Switch the plotter off, restart the computer "
                "and switch the plotter on after signing in to Windows."))
    if len(paths) > 1:
        raise inkex.AbortExtension(_("Several Graphtec plotters are connected. Leave only one."))
    return paths[0]


def send(data, untested):
    """Check model and state, then send the job; return the model name."""
    try:
        with usb.Device(connect()) as dev:
            found = re.search(r"(?:MODEL|MDL):([^;]*)", dev.ident())
            model = found.group(1).strip() if found else ""
            if not re.match(r"CC\d", model):
                raise inkex.AbortExtension(
                    _("The model \"{model}\" is not supported.").format(model=model or "?"))
            if model not in TESTED and not untested:
                raise inkex.AbortExtension(_(
                    "The model {model} has not been tested yet. To try it, check \"Allow an "
                    "untested model\" and use a scrap sheet.").format(model=model))
            state = dev.status()
            if state != b"0":
                raise inkex.AbortExtension({
                    b"1": _("The plotter is busy. Wait until it has finished."),
                    b"2": _("No sheet is loaded. Load a sheet and try again."),
                }.get(state, _("The plotter is not ready (answer: {answer}).").format(answer=state))
                    + " " + _("Nothing was sent."))
            for start in range(0, len(data), CHUNK):
                part = data[start:start + CHUNK]
                if dev.write(part, WRITE_TIMEOUT) != len(part):
                    raise inkex.AbortExtension(_(
                        "The plotter stopped accepting data. The drawing was not cut completely."))
            return model
    except (OSError, ValueError) as err:
        raise inkex.AbortExtension(_("Connection to the plotter failed: {error}").format(error=err))


class CraftRobo(inkex.EffectExtension):
    def add_arguments(self, pars):
        pars.add_argument("--send", type=inkex.Boolean, default=False)
        pars.add_argument("--test", type=inkex.Boolean, default=False)
        pars.add_argument("--tool", default="knife")
        pars.add_argument("--mode", default="preset")  # the open tab
        pars.add_argument("--preset", default="vinyl")
        pars.add_argument("--speed", type=int, default=2)
        pars.add_argument("--force", type=int, default=5)
        pars.add_argument("--passes", type=int, default=1)
        pars.add_argument("--dx", type=float, default=0)
        pars.add_argument("--dy", type=float, default=0)
        pars.add_argument("--paper", type=float, default=297)
        pars.add_argument("--flipx", type=inkex.Boolean, default=False)
        pars.add_argument("--flipy", type=inkex.Boolean, default=False)
        pars.add_argument("--untested", type=inkex.Boolean, default=False)
        pars.add_argument("--dump", default="")  # for tests: save the job here

    def shapes(self):
        """Yield visible leaf objects of the selection or the document."""
        def walk(elem):
            if not isinstance(elem, inkex.BaseElement) or isinstance(
                    elem, (inkex.Defs, inkex.ClipPath, inkex.Mask, inkex.Symbol)):
                return
            style = elem.specified_style()
            if style.get("display") == "none":
                return
            if isinstance(elem, (inkex.Group, inkex.SvgDocumentElement)):
                for child in elem:
                    yield from walk(child)
            elif isinstance(elem, inkex.ShapeElement):
                if style.get("visibility") not in ("hidden", "collapse"):
                    yield elem
        seen = set()
        for root in list(self.svg.selection) or [self.svg]:
            for elem in walk(root):
                if elem not in seen:
                    seen.add(elem)
                    yield elem

    def drawing(self):
        """Return the paths of the document in mm and the number of skipped objects."""
        svg = self.svg
        box = svg.get_viewbox()
        px_w, px_h = svg.viewport_width, svg.viewport_height
        if not box or not box[2] or not box[3]:
            box = [0, 0, px_w, px_h]
        mm = 25.4 / 96
        sx, sy = px_w * mm / box[2], px_h * mm / box[3]
        if abs(px_w * mm - PAGE_W) > 1 or abs(px_h * mm - PAGE_H) > 1:
            raise inkex.AbortExtension(_(
                "The page must be A4 portrait (210 × 297 mm), but the document is "
                "{width:.0f} × {height:.0f} mm.").format(width=px_w * mm, height=px_h * mm))

        lines, skipped = [], 0
        for elem in self.shapes():
            if isinstance(elem, (inkex.TextElement, inkex.Use, inkex.Image, inkex.FlowRoot)):
                skipped += 1
                continue
            path = elem.path.transform(elem.composed_transform())
            path = path.transform(inkex.Transform(
                ((sx, 0, -box[0] * sx), (0, sy, -box[1] * sy))))
            curves = path.to_superpath()
            bezier.cspsubdiv(curves, FLATNESS)
            lines += [[node[1] for node in sub] for sub in curves if len(sub) > 1]
        if not lines:
            raise inkex.AbortExtension(_(
                "There are no paths to cut. Convert text, clones and images to paths first."))

        return lines, skipped

    def effect(self):
        opt = self.options
        if opt.test:
            # 10 mm square near the top left corner; the shifts move it to a fresh spot
            lines, skipped = [[(20, 15), (30, 15), (30, 25), (20, 25), (20, 15)]], 0
            opt.flipx = opt.flipy = False
        else:
            lines, skipped = self.drawing()
        if opt.mode == "custom":
            knife = opt.tool == "knife"
            speed, force, cap, carrier = opt.speed, opt.force, None, False
        elif opt.preset in MATERIALS:
            knife = True
            speed, force, cap, carrier = MATERIALS[opt.preset]
        else:
            raise inkex.AbortExtension(_("Choose a material.") + " " + _("Nothing was sent."))

        def place(point):
            x, y = point
            x = (PAGE_W - x if opt.flipx else x) + opt.dx - LEFT
            y = (PAGE_H - y if opt.flipy else y) + opt.dy - TOP
            # Turned by 180 degrees: larger plotter y means more paper feed, so the
            # top of the drawing must get the small values. Not mirrored.
            return WIDTH - round(x * STEPS), round(y * STEPS)

        job = []
        for line in lines:
            pts = []
            for p in map(place, line):
                if not pts or p != pts[-1]:
                    pts.append(p)
            if len(pts) > 1:
                job.append(pts)
        xs = [p[0] for l in job for p in l]
        ys = [p[1] for l in job for p in l]
        if not xs:
            raise inkex.AbortExtension(_("The paths are too small to cut."))
        if min(xs) < 0 or max(xs) > WIDTH or min(ys) < 0 or max(ys) > HEIGHT:
            raise inkex.AbortExtension(_(
                "The drawing is outside the cutting area (margins: left and right {side:.0f} mm, "
                "top {top:.0f} mm, bottom {bottom:.0f} mm).").format(
                    side=LEFT, top=TOP, bottom=END_RESERVE) + " " + _("Nothing was sent."))
        feed = max(ys) / STEPS + TOP
        if feed + END_RESERVE > opt.paper:
            raise inkex.AbortExtension(_(
                "The sheet is too short: the drawing reaches {feed:.0f} mm, the rollers need another "
                "{reserve:.0f} mm, but the sheet is {paper:.0f} mm long.").format(
                    feed=feed, reserve=END_RESERVE, paper=opt.paper) + " " + _("Nothing was sent."))
        # small shapes first, so that holes are cut before their outline
        job.sort(key=lambda l: (max(p[0] for p in l) - min(p[0] for p in l))
                 * (max(p[1] for p in l) - min(p[1] for p in l)))

        data = build(job, speed, force, knife, opt.passes)
        if opt.dump:
            with open(opt.dump, "wb") as out:
                out.write(data)
        text = _("Paths: {count}, size {width:.1f} × {height:.1f} mm, passes: {passes}.").format(
            count=len(job), width=(max(xs) - min(xs)) / STEPS,
            height=(max(ys) - min(ys)) / STEPS, passes=opt.passes)
        if opt.test:
            text = _("Test cut: 10 mm square.") + "\n" + text
        text += "\n" + _("Speed {speed}, force {force}.").format(speed=speed, force=force)
        if cap:
            text += " " + _("Use the {cap} blade cap.").format(cap=CAPS[cap])
        if carrier:
            text += " " + _("Put the material on the carrier sheet.")
        if skipped:
            text += "\n" + _("Skipped objects (text, clones, images): {count}.").format(count=skipped)
        if opt.send:
            text += "\n" + _("Sent to the plotter {model}.").format(model=send(data, opt.untested))
        else:
            text += "\n" + _("This was only a check: nothing was sent to the plotter.")
        self.msg(text)


if __name__ == "__main__":
    CraftRobo().run()
