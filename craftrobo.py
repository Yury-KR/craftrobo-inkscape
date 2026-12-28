#!/usr/bin/env python3
"""Cut Inkscape paths on Graphtec Craft ROBO plotters (Windows 10/11).

Talks to the plotter directly over USB: no Graphtec driver, no printer queue.
"""
import ctypes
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
ESC, EOT, ETX = "\x1b", "\x04", "\x03"


def build(polylines, speed, force, knife, passes):
    """Return the GP-GL job for polylines given in plotter steps."""
    out = [f"{ESC}{EOT}!{speed}{ETX}FX{force}{ETX}FC{18 if knife else 0}{ETX}",
           f"FU{HEIGHT},{WIDTH}{ETX}FM0{ETX}TB50,1{ETX}FO{HEIGHT}{ETX}",
           f"&100,100,100,\\0,0,Z{WIDTH},{HEIGHT},L0"]
    for _ in range(passes):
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
            raise inkex.AbortExtension("Плоттер не найден. Проверьте питание и USB-кабель.")
        name, problem, service = present[0]
        if service != "usbprint":
            raise inkex.AbortExtension(
                f"Для плоттера установлен драйвер «{service or 'нет'}» вместо штатного "
                "«usbprint» (возможно, через Zadig). Удалите его в Диспетчере устройств "
                "вместе с файлами драйвера и переподключите плоттер.")
        question = (f"Windows не смогла запустить плоттер (код {problem}). Настроить его заново?\n\n"
                    "Windows спросит разрешение администратора.")
        if ctypes.windll.user32.MessageBoxW(None, question, "Craft ROBO", 0x10031) != 1:
            raise inkex.AbortExtension("Плоттер не на связи. Ничего не отправлено.")
        if not usb.repair(name):
            raise inkex.AbortExtension("Разрешение не получено. Ничего не отправлено.")
        paths = usb.find()
        if not paths:
            raise inkex.AbortExtension(
                "Перенастройка не помогла. Выключите плоттер, перезагрузите компьютер "
                "и включите плоттер после входа в Windows.")
    if len(paths) > 1:
        raise inkex.AbortExtension("Подключено несколько плоттеров Graphtec. Оставьте один.")
    return paths[0]


def send(data, untested):
    """Check model and state, then send the job; return the model name."""
    try:
        with usb.Device(connect()) as dev:
            found = re.search(r"(?:MODEL|MDL):([^;]*)", dev.ident())
            model = found.group(1).strip() if found else ""
            if not re.match(r"CC\d", model):
                raise inkex.AbortExtension(f"Модель «{model or 'неизвестна'}» не поддерживается.")
            if model not in TESTED and not untested:
                raise inkex.AbortExtension(
                    f"Модель {model} ещё не проверена. Чтобы попробовать, включите "
                    "«Разрешить непроверенную модель» и возьмите ненужный лист.")
            state = dev.status()
            if state != b"0":
                raise inkex.AbortExtension({
                    b"1": "Плоттер занят. Дождитесь окончания.",
                    b"2": "Лист не загружен. Загрузите лист и повторите.",
                }.get(state, f"Плоттер не готов (ответ: {state}).") + " Ничего не отправлено.")
            for start in range(0, len(data), CHUNK):
                part = data[start:start + CHUNK]
                if dev.write(part, WRITE_TIMEOUT) != len(part):
                    raise inkex.AbortExtension("Плоттер перестал принимать данные. "
                                               "Рисунок вырезан не полностью.")
            return model
    except (OSError, ValueError) as err:
        raise inkex.AbortExtension(f"Ошибка связи с плоттером: {err}")


class CraftRobo(inkex.EffectExtension):
    def add_arguments(self, pars):
        pars.add_argument("--send", type=inkex.Boolean, default=False)
        pars.add_argument("--tool", default="knife")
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

    def effect(self):
        opt, svg = self.options, self.svg
        box = svg.get_viewbox()
        px_w, px_h = svg.viewport_width, svg.viewport_height
        if not box or not box[2] or not box[3]:
            box = [0, 0, px_w, px_h]
        mm = 25.4 / 96
        sx, sy = px_w * mm / box[2], px_h * mm / box[3]
        if abs(px_w * mm - PAGE_W) > 1 or abs(px_h * mm - PAGE_H) > 1:
            raise inkex.AbortExtension(
                "Нужен лист A4 в книжной ориентации (210 × 297 мм), а в документе "
                f"{px_w * mm:.0f} × {px_h * mm:.0f} мм.")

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
            raise inkex.AbortExtension("Нет контуров для резки. Текст, клоны и картинки "
                                       "нужно сначала преобразовать в контур.")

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
            raise inkex.AbortExtension("Контуры слишком малы для резки.")
        if min(xs) < 0 or max(xs) > WIDTH or min(ys) < 0 or max(ys) > HEIGHT:
            raise inkex.AbortExtension(
                "Рисунок выходит за область резки 190 × 272 мм (поля: слева и справа 10 мм, "
                f"сверху {TOP:.0f} мм, снизу {PAGE_H - TOP - HEIGHT / STEPS:.0f} мм). "
                "Ничего не отправлено.")
        feed = max(ys) / STEPS + TOP
        if feed + END_RESERVE > opt.paper:
            raise inkex.AbortExtension(
                f"Лист слишком короткий: рисунок доходит до {feed:.0f} мм, ещё {END_RESERVE:.0f} мм "
                f"нужно роликам, а длина листа {opt.paper:.0f} мм. Ничего не отправлено.")
        # small shapes first, so that holes are cut before their outline
        job.sort(key=lambda l: (max(p[0] for p in l) - min(p[0] for p in l))
                 * (max(p[1] for p in l) - min(p[1] for p in l)))

        data = build(job, opt.speed, opt.force, opt.tool == "knife", opt.passes)
        if opt.dump:
            with open(opt.dump, "wb") as out:
                out.write(data)
        text = (f"Контуров: {len(job)}, размер {(max(xs) - min(xs)) / STEPS:.1f} × "
                f"{(max(ys) - min(ys)) / STEPS:.1f} мм, проходов: {opt.passes}.")
        if skipped:
            text += f"\nПропущено объектов (текст, клоны, картинки): {skipped}."
        if opt.send:
            text += f"\nПередано на плоттер {send(data, opt.untested)}."
        else:
            text += "\nЭто проверка: на плоттер ничего не отправлено."
        self.msg(text)


if __name__ == "__main__":
    CraftRobo().run()
