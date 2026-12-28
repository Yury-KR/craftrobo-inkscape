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
| **Ready-made material** tab | Choose a material. Its speed, force and blade cap are shown in the list and will be used. |
| **Own settings** tab | Choose knife or pen, speed (1 to 10) and force (1 to 33) yourself |
| Test cut | Cuts a 10 mm square instead of the drawing. Use the shifts to move it to a fresh spot. |
| Number of passes | 1 to 5 |
| Length of the loaded sheet | In mm. The extension refuses to cut if the sheet is too short. |
| Shift right, shift down | In mm, to correct the position on the sheet |
| Flip horizontally, flip vertically | Mirrors the drawing |
| Allow an untested model | Required for every model except CC330L-20 |

The tab that is open when you apply the extension decides which settings are used.

### Materials

| Material | Speed | Force | Blade cap | Carrier sheet |
|---|---|---|---|---|
| Vinyl film with backing (tested) | 5 | 10 | blue | no |
| Film labels with backing | 10 | 14 | blue | no |
| Thin media, plain paper | 10 | 2 | blue | yes |
| Thick paper | 10 | 27 | yellow | yes |
| Card | 10 | 27 | yellow | yes |
| Magnetic sheet | 3 | 30 | red | yes |

**Only the vinyl preset has been tested on a CC330L-20, with one kind of film. The others are starting values.** Speed and force come from [inkscape-silhouette](https://github.com/fablabnbg/inkscape-silhouette), which supports related cutters. The caps and the use of the carrier sheet follow the [Graphtec CC300/CC330 manual](https://www.manualslib.com/manual/1091084/Graphtec-Cc300-20-Craft-Robo.html). A carrier sheet is always needed if you cut right through the material, or if it has no backing.

Make a test cut on every new material. The setting is right if the material is cut cleanly and the blade leaves only faint traces on the backing. If it is not, open the **Own settings** tab, enter the values from the table and change the force by 1 or 2.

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

### Материалы

| Материал | Скорость | Нажим | Колпачок ножа | Несущая подложка |
|---|---|---|---|---|
| Виниловая плёнка на подложке (проверено) | 5 | 10 | синий | нет |
| Плёночные этикетки на подложке | 10 | 14 | синий | нет |
| Тонкий материал, обычная бумага | 10 | 2 | синий | да |
| Плотная бумага | 10 | 27 | жёлтый | да |
| Картон | 10 | 27 | жёлтый | да |
| Магнитный лист | 3 | 30 | красный | да |

**На CC330L-20 проверен только винил, на одном виде плёнки. Остальные значения начальные.** Для нового материала сделайте пробный рез. Настройка верна, если материал прорезан чисто, а на подложке остались лишь слабые следы. Если нет, откройте вкладку «Свои настройки», введите значения из таблицы и меняйте нажим на 1–2. Действуют настройки той вкладки, которая открыта.

### Язык

Если интерфейс Inkscape русский, расширение тоже на русском, иначе на английском.

### Код 10

Если Windows не смогла запустить плоттер, расширение предложит настроить его заново. Для этого нужны права администратора. **Если перенастройка удалась, сразу начнётся резка.**

### Ограничения

- Только A4 в книжной ориентации. Область резки 190 × 265 мм: поля слева и справа 10 мм, сверху 5 мм, снизу 27 мм.
- Резки по меткам нет.
- Текст, клоны и картинки пропускаются.

Проект не связан с Graphtec. Используйте на свой риск. Лицензия: [MIT](LICENSE).
