# Craft ROBO for Inkscape

[English](#english) | [Русский](#русский)

## English

An Inkscape extension that cuts paths on Graphtec Craft ROBO plotters under Windows 11. It talks to the plotter directly over USB, so it needs neither the old Graphtec driver nor a printer queue.

The last Graphtec driver for these plotters dates from 2009. On the Windows 11 PC used for development, it crashed 64-bit programs, and its language monitor dropped all coordinates, so nothing was cut.

### What works

| | Status |
|---|---|
| CC330L-20 | Tested |
| Other `CC...` models, such as CC200-20 and CC300-20 | Experimental, never tested |
| Windows 11, Inkscape 1.3.2 (32-bit) | Tested |
| Windows 10, 64-bit Inkscape, other Inkscape 1.x versions | Should work, not tested |
| Linux, macOS | Not supported |

### Installation

1. In Inkscape, open **Edit > Preferences > System** and find the **User extensions** folder. It is usually `%APPDATA%\inkscape\extensions`.
2. Copy `craftrobo.inx`, `craftrobo.py`, `graphtec_usb.py` and the whole `locale` folder into that folder.
3. Restart Inkscape.

The plotter must use the standard Windows driver `usbprint`. If you replaced it with Zadig, remove that driver in Device Manager and reconnect the plotter.

### Cutting

1. Use an A4 portrait document. Convert text to paths first (**Path > Object to Path**).
2. Switch the plotter on and load a full A4 sheet.
3. Open the extension: **Extensions > Plotter > Craft ROBO (USB)**.
4. Apply it with **Send to plotter** unchecked. This only shows the number of paths and their size.
5. Check that box and apply again. **Cutting starts immediately.** Inkscape remembers the box, so uncheck it afterwards.

If objects are selected, only they are cut. Otherwise all visible paths are cut. Start with low force on scrap material. `examples/test-20mm.svg` is a good first test.

### Settings

| Setting | Values |
|---|---|
| Tool | Knife or pen |
| Speed | 1 to 10 |
| Force | 1 to 33 |
| Number of passes | 1 to 5 |
| Length of the loaded sheet | In mm. The extension refuses to cut if the sheet is too short. |
| Shift right, shift down | In mm, to correct the position on the sheet |
| Flip horizontally, flip vertically | Mirrors the drawing |
| Allow an untested model | Required for every model except CC330L-20 |

### Language

The extension follows the language of the Inkscape interface: Russian if Inkscape is in Russian, English otherwise. To add a language, copy `locale/ru/LC_MESSAGES/craftrobo.po` to a folder for the new language, translate it, and run `python tools/build_translations.py`.

### If the plotter does not start (code 10)

Windows may fail to start the plotter after it has been switched off and on. The extension detects this and offers to set the device up again. Windows then asks for administrator rights. **If the repair succeeds, cutting starts right away.**

### Limitations

- A4 portrait only. The cutting area is 190 × 265 mm, with margins of 10 mm left and right, 5 mm at the top and 27 mm at the bottom.
- No registration marks.
- Text, clones and images are skipped.

### Credits

The command sequence was checked against [Robocut](https://github.com/alpharesearch/robocut). This project is not affiliated with Graphtec. Use it at your own risk.

### License

[MIT](LICENSE)

---

## Русский

Расширение Inkscape, которое режет контуры на плоттерах Graphtec Craft ROBO под Windows 11. Оно работает с плоттером прямо по USB, поэтому старый драйвер Graphtec и очередь печати не нужны.

### Что проверено

Плоттер CC330L-20, Windows 11, 32-битный Inkscape 1.3.2. Другие модели `CC...` экспериментальные. Windows 10 и 64-битный Inkscape должны работать, но не проверены. Linux и macOS не поддерживаются.

### Установка

1. В Inkscape откройте **Правка > Параметры > Система** и найдите папку **«Расширения пользователя»**. Обычно это `%APPDATA%\inkscape\extensions`.
2. Скопируйте в неё `craftrobo.inx`, `craftrobo.py`, `graphtec_usb.py` и всю папку `locale`.
3. Перезапустите Inkscape.

Плоттер должен работать на штатном драйвере Windows `usbprint`. Если вы заменили его через Zadig, удалите тот драйвер в Диспетчере устройств и переподключите плоттер.

### Резка

1. Документ: A4, книжная ориентация. Текст преобразуйте в контур.
2. Включите плоттер и загрузите целый лист A4.
3. Откройте **Расширения > Плоттер > Craft ROBO (USB)**.
4. Примените без галочки «Отправить на плоттер»: это проверка.
5. Поставьте галочку и примените ещё раз. **Резка начнётся сразу.** Inkscape запоминает галочку, поэтому потом снимите её.

Для нового материала начинайте с малого нажима на ненужном листе.

### Язык

Если интерфейс Inkscape русский, расширение тоже на русском, иначе на английском.

### Код 10

Если Windows не смогла запустить плоттер, расширение предложит настроить его заново. Для этого нужны права администратора. **Если перенастройка удалась, сразу начнётся резка.**

### Ограничения

- Только A4 в книжной ориентации. Область резки 190 × 265 мм: поля слева и справа 10 мм, сверху 5 мм, снизу 27 мм.
- Резки по меткам нет.
- Текст, клоны и картинки пропускаются.

Проект не связан с Graphtec. Используйте на свой риск. Лицензия: [MIT](LICENSE).
