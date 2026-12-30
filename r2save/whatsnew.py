"""What changed in each version, shown once after an update ("What's new" window) and from the settings window.

Keep it short and player-facing; the full changelog is in README.md. Each entry: version -> (Russian, English)
lists of lines.
"""

NOTES = {
    "1.15.0": (
        [
            "Новый дизайн: мягкая подсветка и плавные переходы, «Мои предметы» плитками, а логотип слева вверху отвечает на "
            "клики. Анимации можно выключить в настройках.",
            "После каждой правки в углу появляется сообщение с кнопкой «Отменить», а то, что изменилось, на секунду "
            "подсвечивается.",
            "Поиск по всему редактору: Ctrl+K. Находит предметы, трейты, испытания и места, показывает, где это взять, и "
            "открывает нужную вкладку.",
            "«Бэкапы…» показывают, что изменит восстановление: предметы, уровни, трейты, призму и мир.",
            "Уровни из сборки: галочка в «Мои сборки» и при вставке кода поднимает надетое до уровней сборки. Понизить "
            "она ничего не может.",
            "Редкость фрагментов реликвий выбирается по названию: Solid, Regal, Mythic…",
            "Окно в игре (F8) теперь в стиле редактора: карточки предметов, счётчики на вкладках, подсказка отдельным блоком.",
            "Окно в игре (F8) и «Анализ мира» больше не предлагают то, что в этом мире уже не взять: подобранное, "
            "потерянное из-за выбора в сюжете или требующее предмета, которого здесь нет.",
            "На вкладке «Все поля» появилось предупреждение: неверное значение там может испортить сейв.",
        ],
        [
            "New design: soft highlights and smooth transitions, \"My items\" as tiles, and the logo in the top left "
            "corner answers to clicks. Animations can be switched off in the settings.",
            "After every change a message in the corner offers Undo, and what has changed lights up for a second.",
            "Search across the whole editor: Ctrl+K. It finds items, traits, challenges and places, shows where to get "
            "them and opens the right tab.",
            "\"Backups…\" shows what restoring a backup would change: items, levels, traits, the prism and the world.",
            "Levels of a build: a tick in My builds and when you paste a code raises what you wear to the levels of the "
            "build. It never lowers anything.",
            "Pick the rarity of relic fragments by its name: Solid, Regal, Mythic…",
            "The window in the game (F8) now looks like the editor: item cards, counters on the tabs, the hint in its own panel.",
            "The window in the game (F8) and World analysis no longer offer what this world cannot give any more: things "
            "picked up, lost through a story choice, or needing an item that is not here.",
            "The All fields tab now warns you: a wrong value there can break the save.",
        ],
    ),
    "1.14.0": (
        [
            "Новая вкладка «Призма», похожая на экран призмы в игре: меняй бонусы и их уровни, ставь слитые и легендарные "
            "бонусы, добавляй опыт.",
            "Редактор ставит только такие призмы, какие может создать сама игра: до пяти бонусов +10, а легендарный можно "
            "добавить, только когда все пять +10.",
            "Сборки запоминают и призму. Галочка «Поставить и призму» есть в «Мои сборки» и при вставке кода. Сборки, "
            "сохранённые раньше, нужно сохранить заново.",
            "Три темы: зимняя, тёмная и светлая. Если в Windows включена светлая тема, при первом запуске редактор тоже "
            "будет светлым.",
            "Вместо кнопки «?» теперь шестерёнка: там тема, сообщения в игре, проверка обновлений и ярлык.",
        ],
        [
            "New Prism tab that looks like the prism screen of the game: change the bonuses and their levels, choose fused "
            "and legendary bonuses, add experience.",
            "The editor only makes prisms the game itself could make: up to five bonuses of +10, and a legendary one only "
            "next to five bonuses of +10.",
            "Builds remember the prism too. Tick \"Set the prism too\" in My builds or when you paste a code. Builds saved "
            "earlier have to be saved again.",
            "Three themes: winter, dark and light. If Windows uses its light theme, the editor starts light the first "
            "time.",
            "A gear replaces the ? button: theme, messages in the game, update check and desktop shortcut are there.",
        ],
    ),
    "1.13.0": (
        [
            "14 языков интерфейса. Новые: немецкий, испанский, французский, итальянский, португальский (Бразилия), "
            "украинский, польский, венгерский, турецкий, китайский, японский и корейский. Язык меняется кнопкой справа "
            "вверху.",
            "Носители языков переводы пока не проверяли. Заметишь ошибку, напиши на странице мода или на GitHub.",
            "Кнопка «Очки трейтов…» на вкладке «Трейты»: сколько очков есть у персонажа. Можно и больше 85, которые даёт "
            "игра, но долго это не проверялось.",
            "Предупреждение на вкладке «Телепорт» больше не обрезается в маленьком окне.",
        ],
        [
            "14 interface languages. New: German, Spanish, French, Italian, Portuguese (Brazil), Ukrainian, Polish, "
            "Hungarian, Turkish, Chinese, Japanese and Korean. Change the language with the button in the top right "
            "corner.",
            "The translations have not been checked by native speakers yet. If you spot a mistake, please tell us on the "
            "mod page or on GitHub.",
            "\"Trait points…\" button on the Traits tab: how many points the character has. It can be more than the 85 the "
            "game gives, but this has not been tested over a long time.",
            "The warning on the Teleport tab is no longer cut off in a small window.",
        ],
    ),
    "1.12.0": (
        [
            "Новая вкладка «Испытания»: 98 испытаний и достижений, сколько уже сделано и какую награду они открывают.",
            "Список «Цели» в окне поверх игры (F8). Закрепи цель звёздочкой, и сообщение в игре покажет, насколько ты к "
            "ней продвинулся. Прогресс обновляется, когда игра сохраняется, например при переходе в другую зону.",
            "Окном в игре можно управлять с геймпада Xbox или PlayStation. Включи галочку «Геймпад» на вкладке «Анализ "
            "мира» и зажми в игре L3 + R3 на полсекунды.",
            "Оружие и моды теперь можно удалять, если они не надеты. То, что стояло в удалённом оружии, вернётся в "
            "инвентарь.",
            "Ярлык на рабочий стол: кнопка в окне «?».",
        ],
        [
            "New Challenges tab: 98 challenges and achievements, how far you are and what they unlock.",
            "A Goals list in the window above the game (F8). Pin a goal with a star and a message in the game shows your "
            "progress. It updates when the game saves, for example when you enter another zone.",
            "The window in the game works with an Xbox or PlayStation gamepad. Tick \"Gamepad\" on the World analysis "
            "tab, then hold L3 + R3 for half a second in the game.",
            "Weapons and mods can now be deleted if they are not equipped. What was in a deleted weapon goes back to your "
            "inventory.",
            "Desktop shortcut: a button in the ? window.",
        ],
    ),
    "1.11.1": (
        [
            "Исправлено: Генезис, Monorail и Redeemer, добавленные редактором, были без встроенного мода, и слот в игре "
            "был пустой.",
            "Если у тебя уже есть такое оружие, редактор предложит вернуть мод, когда откроет сейв. Другой мод, "
            "вставленный вместо него, вернётся в инвентарь. Не забудь нажать «Сохранить».",
        ],
        [
            "Fixed: Genesis, Monorail and Redeemer added by the editor came without their built-in mod, and the slot was "
            "empty in the game.",
            "If you already have such a weapon, the editor offers to restore its mod when it opens your save. Another mod "
            "put in its place goes back to your inventory. Don't forget to press Save.",
        ],
    ),
    "1.11.0": (
        [
            "Окно прямо в игре: нажми F8, и поверх игры появится список того, что ещё не собрано в текущей зоне, с "
            "подсказкой, как получить каждый предмет. Игра должна работать в окне без рамки или в обычном окне.",
            "В этом окне стрелки вверх и вниз выбирают предмет, влево и вправо переключают списки, End добавляет в "
            "«Хочу». Клавишу и размер окна можно выбрать на вкладке «Анализ мира».",
            "Короткие сообщения в игре: сколько осталось в новой зоне, есть ли в новом ролле что-то из «Хочу», что ты "
            "нашёл. Отключаются в окне «?».",
            "Список «Хочу»: отметь звёздочкой нужные предметы в «Коллекции», и «Анализ мира» покажет, где они в "
            "текущем мире.",
            "«Анализ мира» обновляется сам каждый раз, когда игра сохраняется. Новые фильтры: «Текущая зона» и «Скрыть "
            "пройденное».",
            "Версия .exe с GitHub теперь обновляется одной кнопкой. Без твоего нажатия ничего не скачивается.",
            "Исправлено: «Анализ мира» считал недостающими трейты, которые у персонажа уже есть.",
        ],
        [
            "A window right in the game: press F8 and a list of what is left in the current zone appears above the game, "
            "with how to get each item. The game has to run in borderless or windowed mode.",
            "In that window the up and down arrows pick an item, left and right switch between the lists, End puts an "
            "item on the wish list. Choose the key and the size on the World analysis tab.",
            "Short messages in the game: how much is left in a zone you enter, whether a new roll has anything from your "
            "wish list, what you have found. Switch them off in the ? window.",
            "Wish list: mark the items you want with a star in the Collection, and World analysis shows where they are "
            "in the current world.",
            "World analysis updates by itself whenever the game saves. New filters: \"Current zone\" and \"Hide "
            "finished\".",
            "The .exe from GitHub can now update itself with one click. Nothing is downloaded unless you ask for it.",
            "Fixed: World analysis counted traits the character already has as missing.",
        ],
    ),
    "1.10.0": (
        [
            "Вкладка «Трейты» теперь с карточками и иконками: уровень меняется кнопками «−» и «+» или кликом по точкам. "
            "Прежний список тоже остался.",
            "Золотые точки — бесплатные уровни от архетипа. Редактор учитывает их и не даёт вложить очки, которые игра "
            "всё равно вернёт.",
            "«Сбросить все» возвращает все потраченные очки трейтов.",
            "«Мои сборки…» на вкладке Loadout: сохрани экипировку и трейты под своим именем и надень их снова в пару "
            "кликов. Чужую сборку из кода тоже можно сохранить.",
            "«Вернуть» (Ctrl+Y) повторяет отменённое изменение.",
            "«Все на 10»: опыт для 10 уровня сразу всем архетипам. Уровень игра поднимает, когда наденешь архетип и "
            "убьёшь врага.",
            "Поиск и фильтр в «Анализе мира», масштаб на карте телепорта.",
            "Исправлено: улучшение надетого мутатора или вставленного фрагмента теперь записывается полностью.",
            "Исправлено: версия 1.9.0 не запускалась на старых версиях Python (3.8).",
        ],
        [
            "The Traits tab now has cards with icons: change a level with − and + or by clicking the dots. The old list "
            "is still there.",
            "Gold dots are free levels from your archetype. The editor counts them and does not let you spend points the "
            "game would only hand back.",
            "\"Reset all\" gives every spent trait point back.",
            "\"My builds…\" on the Loadout tab: save your gear and traits under a name and put them on again in a few "
            "clicks. Someone else's build from a code can be saved too.",
            "\"Redo\" (Ctrl+Y) brings back an undone change.",
            "\"Max all (10)\": XP for level 10 for every archetype at once. The game raises the level when you wear the "
            "archetype and kill an enemy.",
            "Search and filter in World analysis, zoom on the teleport map.",
            "Fixed: upgrading a worn mutator or a socketed fragment is now written completely.",
            "Fixed: version 1.9.0 did not start on old Python versions (3.8).",
        ],
    ),
    "1.9.0": (
        [
            "Новая вкладка «Loadout»: персонаж и все его слоты, как на экране персонажа в игре. Клик по слоту "
            "показывает подходящие предметы из инвентаря, правый клик снимает.",
            "Можно менять оружие, моды, мутаторы, броню, кольца, амулет, реликвию и её фрагменты.",
            "Можно менять архетипы и навыки. Архетип сначала нужно начать в самой игре: хотя бы 1 уровень и один "
            "открытый навык.",
            "У каждого архетипа своя эмблема и своя фигура. Если надето два, видно половину каждого.",
            "Коды сборок: «Скопировать код сборки» и отправь его кому угодно. В нём только предметы, их уровни и "
            "трейты.",
            "Чужой код можно вставить, посмотреть, чего не хватает, и надеть всю сборку одной кнопкой. Ctrl+Z отменяет "
            "всё сразу.",
            "Кнопки, плитки, карточки и вкладки плавно отвечают на клики. Отключается в окне «?».",
            "В окне «Бэкапы…» видно, что внутри каждого бэкапа: архетипы и очки трейтов или мир.",
        ],
        [
            "New Loadout tab: the character and every slot, like the character screen in the game. Click a slot to "
            "see the items you own that fit, right-click to take one off.",
            "Weapons, mods, mutators, armor, rings, the amulet, the relic and its fragments can be changed.",
            "Archetypes and skills can be changed. An archetype has to be started in the game first: level 1 or more "
            "and one skill unlocked.",
            "Every archetype has its own emblem and figure. With two archetypes you see half of each.",
            "Build codes: press \"Copy build code\" and send it to anyone. It holds only items, their levels and "
            "traits.",
            "Paste someone's code, see what you are missing, and wear the whole build with one button. Ctrl+Z undoes "
            "all of it.",
            "Buttons, tiles, cards and tabs answer clicks smoothly. Can be turned off in the ? window.",
            "The Backups window shows what is inside each backup: archetypes and trait points, or the world.",
        ],
    ),
    "1.8.0": (
        [
            "Обновлённый дизайн: мягче цвета, скруглённые кнопки и карточки, ровные таблицы. Во вкладке «Персонаж» — "
            "карточки архетипов и главных показателей.",
            "«Добавить предмет» теперь внутри «Инвентаря»: сверху переключатель «Мои предметы» / «Все предметы», поиск "
            "общий. Чего нет у персонажа, можно сразу найти и добавить.",
            "Все предметы и «Коллекция» показаны сеткой с иконками; есть и обычная таблица.",
            "Правая кнопка мыши: меню во всех таблицах и в «Коллекции» — уровень, максимум, «Где взять», копирование.",
            "Добавление пачкой: выбери несколько предметов (Ctrl/Shift+клик, Ctrl+A) во «Всех предметах» или "
            "«Коллекции», либо нажми «Добавить все недостающие». Ctrl+Z отменяет всё сразу.",
            "Можно добавлять моды оружия (36) и фрагменты реликвий (45): во «Всех предметах» и в «Коллекции».",
            "Из «Коллекции» убраны 16 предметов, которых в игре нет: вырезанные фрагменты и трейты.",
            "В сетке по правой кнопке можно менять уровень предметов, которые уже есть, в том числе нескольких сразу.",
            "Кнопка «Запустить игру» справа вверху (через Steam). Пока игра запущена, она красная.",
            "Исправлено: с Python 3.15 на русской Windows редактор мог не заметить, что игра запущена.",
            "Кнопка «Сохранить» загорается, только когда есть несохранённые изменения.",
            "Зимой, с декабря по февраль, включается зимняя тема со снегом. Отключить её можно в окне «?».",
        ],
        [
            "Refreshed design: softer colours, rounded buttons and cards, tidy tables. The Character tab shows the "
            "archetypes and key numbers as cards.",
            "\"Add item\" is now part of the Inventory tab: switch between \"My items\" and \"All items\" at the top; "
            "both share the search. What the character lacks can be found and added right there.",
            "All items and the Collection are shown as a grid with icons; the plain table is still there.",
            "Right-click menus in every table and in the Collection: level, upgrade to max, where to get it, copy.",
            "Add many items at once: select several (Ctrl/Shift+click, Ctrl+A) in All items or Collection, or press "
            "\"Add all missing\". Ctrl+Z undoes all of it.",
            "Weapon mods (36) and relic fragments (45) can be added: in All items and in the Collection.",
            "16 items that are not in the game (cut fragments and traits) are gone from the Collection.",
            "Right-click a tile to change the level of items you own, several at once too.",
            "A Launch Game button at the top right (through Steam). It is red while the game runs.",
            "Fixed: with Python 3.15 on a non-English Windows the editor could miss that the game was running.",
            "The Save button lights up only when there are unsaved changes.",
            "A winter theme with snow from December to February; switch it off in the ? window.",
        ],
    ),
    "1.7.0": (
        [
            "Теперь можно добавлять оружие: все 112 видов есть в каталоге «Добавить предмет» (тип «Оружие») "
            "и во вкладке «Коллекция». Оружие боссов добавляется сразу со встроенным модом.",
            "Квестовые предметы: можно добавить Override Pin в мир, где его нет (Инвентарь → «Квестовые предметы…»).",
        ],
        [
            "Weapons can be added now: all 112 are in the Add item catalog (type Weapon) and in the Collection tab. "
            "Boss weapons come with their built-in mod.",
            "Quest items: the Override Pin can be added to a world that lacks it (Inventory → Quest items…).",
        ],
    ),
    "1.6.1": (
        [
            "Инвентарь: кнопка «Улучшить до максимума…» — оружие и мутаторы до игрового максимума за раз. "
            "Работает с выделенными предметами (Ctrl/Shift+клик) или со всем списком; Ctrl+Z отменяет всё сразу.",
            "Защита от обновлений игры: если у сохранения новая версия формата, редактор откроет его только для "
            "просмотра и ничего не запишет, пока не будет проверен на ней.",
        ],
        [
            "Inventory: \"Upgrade to max…\" upgrades weapons and mutators to the in-game maximum at once, for the "
            "selected items (Ctrl/Shift+click) or the whole list; Ctrl+Z undoes all of it.",
            "Protection against game updates: a save with a new format version opens read-only, and the editor "
            "writes nothing to it until it has been tested with that version.",
        ],
    ),
    "1.6.0": (
        [
            "Новая вкладка «Коллекция»: всё, что можно собрать в игре (800 предметов), и сколько у тебя уже есть — "
            "общий процент, карточки по типам или по мирам, плитки или список.",
            "У каждого предмета: где взять в игре и можно ли получить его прямо в текущем ролле (красный ромбик). "
            "Отсюда же — «Добавить в инвентарь» и «Телепорт к зоне».",
            "«Телепорт»: новый вид «Карта» — схема зон, связанных переходами, с камнями мира и чекпоинтами. Клик "
            "выбирает точку, двойной клик — телепорт, карту можно таскать мышью.",
            "Если в зоне нет доступной точки (только переходы), редактор так и пишет.",
        ],
        [
            "New Collection tab: everything collectable in the game (800 items) and how much you already have — "
            "overall percentage, cards by type or by world, tiles or a list.",
            "For every item: where to get it in game and whether the current roll has it (red diamond). "
            "Add to inventory and Teleport to the zone right from there.",
            "Teleport: new Map view — a diagram of zones joined by transitions, with world stones and checkpoints. "
            "Click selects a point, double-click teleports, drag to move the map.",
            "When a zone has no point to pick (only transitions lead there), the editor says so.",
        ],
    ),
    "1.5.5": (
        [
            "Названия архетипов на русском (Охотник, Стрелок…) на вкладке «Персонаж» и в выборе персонажа.",
            "Энграммы в каталоге подписаны «Энграмма: …»; предметы-заготовки для энграмм (Alien Device и другие) "
            "убраны: игра их не принимала, а энграмму можно добавить сразу.",
            "«Ресурсы»: кнопка «Выставить всё…» ставит одно количество всем ресурсам сразу (одной правкой).",
            "Поиск на вкладке «Телепорт».",
            "«Анализ мира»: «Скопировать недостающее» — список того, чего не хватает в ролле, в буфер обмена.",
            "Подсказки при наведении на кнопки; горячие клавиши Ctrl+F (поиск), F5 (перечитать), Delete в каталоге.",
            "Окно обновления показывает, что изменилось в новой версии, и умеет «Позже» и «Пропустить».",
            "Это окно плавно появляется.",
        ],
        [
            "Engrams are labelled “Engram: …” in the catalog; the items engrams are made from (Alien Device and "
            "others) are gone from it: the game did not accept them, and the engram can be added directly.",
            "Resources: “Set all…” gives every resource one quantity in one change.",
            "Search box on the Teleport tab.",
            "World analysis: “Copy missing items” puts what this roll still lacks on the clipboard.",
            "Hover hints on buttons; hotkeys Ctrl+F (search), F5 (reload), Delete in the catalog.",
            "The update window shows what changed in the new version and offers “Later” and “Skip”.",
            "Archetype names in Russian in the Russian interface; this window fades in.",
        ],
    ),
    "1.5.4": (
        [
            "Новое: «Добавить трейт…» на вкладке «Трейты» открывает трейты, которых у персонажа ещё нет "
            "(например, кооперативную «Пиявку» — Leech), с подсказкой, где их получить в игре, и поиском.",
            "Уровень архетипа задаётся ползунком 0–10, редактор сам ставит нужный опыт и показывает, сколько "
            "осталось до следующего уровня.",
            "В «Инвентаре» под выбранным предметом показано, где его взять в игре.",
            "Исправлено: подпись «базовый» стояла у многих обычных трейтов; базовые только Vigor, Endurance, "
            "Spirit и Expertise.",
            "Исправлено: трейты Gifted и Barrier считались архетипами и не входили в подсчёт очков трейтов.",
            "Колонка «Где» в анализе мира шире, длинные названия локаций не обрезаются.",
        ],
        [
            "New: “Add trait…” on the Traits tab unlocks traits the character does not have yet (for example "
            "the co-op trait Leech), with a hint where to get them in game and a search box.",
            "Archetype level is set with a 0–10 slider; the editor fills in the XP and shows how much is left "
            "to the next level.",
            "Inventory shows where the selected item comes from in game.",
            "Fixed: many ordinary traits were labelled “core”; only Vigor, Endurance, Spirit and Expertise are.",
            "Fixed: the Gifted and Barrier traits were treated as archetypes and left out of the trait point count.",
            "The Where column in World analysis is wider, long location names are no longer cut off.",
        ],
    ),
    "1.5.3": (
        [
            "Заставка при запуске с полоской загрузки и анимированным логотипом, плавные переходы между "
            "вкладками. Выключаются в окне «?».",
            "Выбор языка теперь в меню: нажми кнопку языка справа сверху.",
            "Интерфейс на русском помещается в окно: вкладки и колонки больше не обрезаются, а размер окна "
            "подстраивается под масштаб экрана Windows (125 %, 150 %).",
            "Предупреждения внизу вкладок («Телепорт», «Персонаж») снова видны.",
            "После правки таблица остаётся на месте: выделение, прокрутка и сортировка сохраняются.",
            "Окно запоминает размер и положение, открытую вкладку и выбранный мир на «Телепорте» и в «Анализе».",
            "Технические колонки (тип данных, ID) спрятаны за галочкой «Тех. колонки».",
            "Ручное добавление по пути свёрнуто, каталог предметов стал выше.",
            "Доперевод: уровень силы, ранг трейтов, категории инвентаря, названия приключений.",
            "Ctrl+Z и Ctrl+S работают и при русской раскладке.",
            "Исправлено: если один файл записался, а другой нет, «Отменить» больше не падает с ошибкой.",
            "Это окно «Что нового» после каждого обновления (а также кнопка в окне «?»).",
        ],
        [
            "A startup splash with a loading bar and an animated emblem, and smooth tab transitions. They can be "
            "switched off in the ? window.",
            "Language choice is now a menu: click the language button in the top-right corner.",
            "The Russian interface fits the window: tabs and columns are no longer cut off, and the window size "
            "follows the Windows display scaling (125 %, 150 %).",
            "The warnings at the bottom of the Teleport and Character tabs are visible again.",
            "Tables stay where they were after an edit: selection, scroll position and sort order are kept.",
            "The window remembers its size and position, the open tab and the world picked on Teleport and "
            "World analysis.",
            "Technical columns (data type, IDs) are hidden behind the “Technical columns” checkbox.",
            "Manual add by path is folded away, so the item catalog gets more room.",
            "Adventure names are readable (e.g. N'Erud (The Dark Horizon) instead of DLC3_OneShot).",
            "Ctrl+Z and Ctrl+S also work with a non-Latin keyboard layout.",
            "Fixed: when one file was written and the other was not, Undo no longer crashes.",
            "This “What's new” window after every update (also a button in the ? window).",
        ],
    ),
}


def notes(version, lang):
    """Lines for one version in the UI language, or [] if there are none."""
    pair = NOTES.get(version)
    if not pair:
        return []
    return pair[0] if lang == "ru" else pair[1]
