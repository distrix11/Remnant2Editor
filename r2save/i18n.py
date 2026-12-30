"""UI strings and the persisted language setting. Russian and English are here, every other language is a file
data/lang/<code>.json ({"ui": {key: text}, "goals": {English text: text}}); what it lacks is shown in English."""
import json
import os

LANG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "lang")
LANG_NAMES = {"en": "English", "de": "Deutsch", "es": "Español", "fr": "Français", "it": "Italiano", "hu": "Magyar",
              "pl": "Polski", "pt": "Português (Brasil)", "tr": "Türkçe", "ru": "Русский", "uk": "Українська",
              "zh": "简体中文", "ja": "日本語", "ko": "한국어"}
LANGS = tuple(c for c in LANG_NAMES if c in ("en", "ru") or os.path.exists(os.path.join(LANG_DIR, c + ".json")))
_lang = "en"
_files = {}


S = {
    # toolbar
    "open": ("Открыть…", "Open…"),
    "reload": ("Перечитать", "Reload"),
    "save": ("Сохранить", "Save"),
    "backups": ("Бэкапы…", "Backups…"),
    "character": ("Персонаж:", "Character:"),
    "no_file": ("файл не открыт", "no file opened"),
    "slot": ("слот %d: %s / %s, PL %s", "slot %d: %s / %s, PL %s"),
    # tabs
    "tab_char": ("Персонаж", "Character"),
    "tab_res": ("Ресурсы", "Resources"),
    "tab_inv": ("Инвентарь", "Inventory"),
    "tab_traits": ("Трейты", "Traits"),
    "tab_add": ("Добавить предмет…", "Add item…"),
    "inv_mine": ("Мои предметы", "My items"),
    "inv_all": ("Все предметы", "All items"),
    "inv_empty_have": ("У персонажа этого нет. Найдено среди всех предметов: %d.",
                       "The character doesn't have this. Found among all items: %d."),
    "inv_empty_none": ("Ничего не найдено", "Nothing found"),
    "inv_empty_cat": ("В этой категории ничего не найдено", "Nothing found in this category"),
    "inv_empty_btn": ("Показать и добавить", "Show and add"),
    "menu_mine": ("Показать в моих предметах", "Show in my items"),
    "tip_inv_add": ("Открыть список всех предметов игры и добавить нужные",
                    "Open the list of all items in the game and add the ones you want"),
    "tab_raw": ("Все поля", "All fields"),
    # overview
    "archetypes_hdr": ("АРХЕТИПЫ", "ARCHETYPES"),
    "col_arch": ("Архетип", "Archetype"),
    "col_level": ("Уровень", "Level"),
    "col_equipped": ("Экипирован", "Equipped"),
    "set_xp": ("Изменить уровень…", "Set level…"),
    "arch_now": ("Сейчас: уровень %d · %s XP", "Now: level %d · %s XP"),
    "arch_level_big": ("Уровень %d", "Level %d"),
    "arch_next": ("до уровня %d ещё %s XP", "level %d in %s XP"),
    "arch_max_reached": ("максимальный уровень", "max level"),
    "arch_slider_note": ("Двигай ползунок (или стрелки ← →). Если оставить текущий уровень, опыт не изменится; "
                         "другой уровень ставит опыт, с которого он начинается. Уровень в игре обновится после "
                         "первого убитого врага.",
                         "Move the slider (or use ← →). Keeping the current level keeps the XP; another level sets "
                         "the XP that level starts at. The game updates the level after the first kill."),
    "arch_exact": ("Точный опыт…", "Exact XP…"),
    "max_level": ("Макс. уровень (10)", "Max level (10)"),
    "arch_note": ("Уровень архетипа игра пересчитывает из XP — надень архетип в игре и убей любого врага.\n"
                  "Очки трейтов привязаны к общему уровню персонажа, их XP архетипа не даёт.",
                  "The game recalculates the archetype level from XP — wear the archetype in the game and kill any enemy.\n"
                  "Trait points come from the overall character level, not from archetype XP."),
    "overview": ("Архетипы: %s / %s\nУровень силы: %s    Уровень предметов: %s\nРанг трейтов: %s    "
                 "Очки трейтов: %s\nОпыт персонажа: %s",
                 "Archetypes: %s / %s\nPower level: %s    Item level: %s\nTrait rank: %s    Trait points: %s\n"
                 "Character XP: %s"),
    "primary": ("основной", "primary"),
    "secondary": ("второй", "secondary"),
    # resources
    "col_res": ("Ресурс", "Resource"),
    "col_qty": ("Количество", "Quantity"),
    "edit": ("Изменить…", "Edit…"),
    "res_all_btn": ("Выставить всё…", "Set all…"),
    "res_all_title": ("Все ресурсы", "All resources"),
    "res_all_prompt": ("Количество для всех ресурсов\n(Corrupted Shard — не больше 10; DLC-сплавы, которых нет, "
                       "не создаются)",
                       "Quantity for every resource\n(Corrupted Shards stay at most 10; DLC alloys you don't have "
                       "are not created)"),
    "res_all_confirm": ("Поставить %d ресурсам количество %d? Одна правка, её можно отменить до сохранения.",
                        "Set %d resources to %d? One change, it can be undone until you save."),
    "res_all_done": ("Ресурсы (%d шт.): количество %d", "Resources (%d): quantity %d"),
    "res_note": ("Если ресурса нет в инвентаре («—»), он будет создан. Corrupted Shard игра ограничивает 10 шт.",
                 "If a resource is missing («—») it will be created. The game caps Corrupted Shards at 10."),
    # inventory
    "search": ("Поиск:", "Search:"),
    "category": ("Категория:", "Category:"),
    "all": ("(все)", "(all)"),
    "count": ("%d шт.", "%d items"),
    "count_points": ("точек: %d", "%d points"),
    "count_owned": ("%d шт., из них уже есть: %d", "%d items, %d already owned"),
    "col_item": ("Предмет", "Item"),
    "col_cat": ("Категория", "Category"),
    "col_type": ("Тип данных", "Data type"),
    "col_qty_s": ("Кол-во", "Qty"),
    "show_tech": ("Тех. колонки", "Technical columns"),
    "cat_Amulets": ("Амулеты", "Amulets"), "cat_Rings": ("Кольца", "Rings"), "cat_Armor": ("Броня", "Armor"),
    "cat_Archetypes": ("Архетипы", "Archetypes"), "cat_Common": ("Общее", "Common"),
    "cat_Consumables": ("Расходники", "Consumables"), "cat_Gems": ("Фрагменты реликвий", "Relic fragments"),
    "cat_Makeshift_Light": ("Фонарик", "Flashlight"), "cat_Materials": ("Материалы", "Materials"),
    "cat_Melee": ("Оружие ближнего боя", "Melee weapons"), "cat_Weapons": ("Оружие", "Weapons"),
    "cat_Mods": ("Моды", "Mods"), "cat_Other": ("Прочее", "Other"), "cat_Quest": ("Квестовые", "Quest"),
    "cat_Relics": ("Реликвии", "Relics"), "cat_Traits": ("Трейты", "Traits"), "cat_Skills": ("Навыки", "Skills"),
    "cat_Engrams": ("Энграммы", "Engrams"), "cat_Mutators": ("Мутаторы", "Mutators"),
    "cat_SurvivorPack": ("Набор выжившего", "Survivor Pack"),
    "qty_btn": ("Количество…", "Quantity…"),
    "level_btn": ("Уровень улучшения…", "Upgrade level…"),
    "inv_max_btn": ("Улучшить до максимума…", "Upgrade to max…"),
    "inv_n_selected": ("Выбрано предметов: %d. «Улучшить до максимума…» применится к ним.",
                       "%d items selected. \"Upgrade to max…\" applies to them."),
    "inv_one_only": ("Эта кнопка меняет один предмет — выбери одну строку.\n\nНесколько предметов сразу можно "
                     "улучшить кнопкой «Улучшить до максимума…».",
                     "This button changes one item: select a single row.\n\nSeveral items at once can be "
                     "upgraded with \"Upgrade to max…\"."),
    "max_confirm_sel": ("Улучшить до максимума выбранные предметы (%d)?", "Upgrade the selected items to max (%d)?"),
    "max_confirm_all": ("Улучшить до максимума все предметы в списке (%d)?\n(Чтобы улучшить только некоторые, "
                        "выдели их через Ctrl/Shift+клик.)",
                        "Upgrade all items in the list to max (%d)?\n(To upgrade only some, select them with "
                        "Ctrl/Shift+click.)"),
    "max_more": ("… и ещё %d", "… and %d more"),
    "max_skipped": ("Не меняются (игровой максимум для них неизвестен): %d.",
                    "Left unchanged (their in-game maximum is unknown): %d."),
    "max_none": ("Нечего улучшать: всё уже на максимуме, или максимум для этих предметов неизвестен.",
                 "Nothing to upgrade: everything is at max already, or the maximum of these items is unknown."),
    "max_change": ("Улучшено до максимума: %d предм.", "Upgraded to max: %d items"),
    # traits
    "col_trait": ("Трейт", "Trait"),
    "col_kind": ("Вид", "Kind"),
    "trait_level_btn": ("Уровень…", "Level…"),
    "traits_note": ("Осторожно: сумма уровней не должна превышать доступные очки трейтов, иначе игра может "
                    "сбросить распределение. Архетипные трейты (perk) управляются игрой — их лучше не трогать.",
                    "Careful: the total must not exceed your available trait points, or the game may reset the "
                    "allocation. Archetype perks are managed by the game — better leave them alone."),
    "tr_budget": ("Очки трейтов: потрачено %d из %d · свободно %d. Серое и золотое даёт архетип, очков оно не тратит.",
                  "Trait points: %d of %d spent · %d free. Grey and gold come from the archetype and cost nothing."),
    "tr_budget_over": ("⚠ Очки трейтов: потрачено %d из %d — перерасход %d. Игра может сбросить распределение.",
                       "⚠ Trait points: %d of %d spent — %d over. The game may reset the allocation."),
    "tr_budget_unknown": ("Очки трейтов: потрачено %d (сколько доступно — в сейве не найдено)",
                          "Trait points: %d spent (available amount not found in the save)"),
    "tr_over_confirm": ("%s: после изменения будет потрачено %d очков при доступных %d.\n"
                        "Игра может сбросить распределение трейтов. Всё равно изменить?",
                        "%s: after this change %d points would be spent out of %d available.\n"
                        "The game may reset the trait allocation. Change anyway?"),
    "tr_over_save": ("Потрачено %d очков трейтов при доступных %d. Игра может сбросить распределение.\n"
                     "Всё равно сохранить?", "%d trait points are spent out of %d available. The game may reset "
                     "the allocation.\nSave anyway?"),
    "kind_core": ("базовый", "core"),
    "kind_trait": ("обычный", "regular"),
    "kind_archetype": ("архетип", "archetype"),
    "kind_perk": ("перк архетипа", "archetype perk"),
    "kind_archetype_trait": ("трейт архетипа", "archetype trait"),
    "trait_add_btn": ("Добавить трейт…", "Add trait…"),
    "tr_add_title": ("Добавить трейт", "Add trait"),
    "tr_add_note": ("Трейты, которых у персонажа ещё нет. Трейт добавляется открытым, с уровнем 0: очки в него "
                    "вкладываются как обычно, в игре или кнопкой «Уровень…». Экспериментально: перед сохранением "
                    "делается бэкап, «Отменить» работает до сохранения.",
                    "Traits this character has not unlocked yet. A trait is added unlocked at level 0: spend points "
                    "on it as usual, in game or with «Level…». Experimental: a backup is made on save, Undo works "
                    "until you save."),
    "tr_col_where": ("Где получить", "How to get it"),
    "tr_add_none": ("Все трейты уже открыты", "All traits are already unlocked"),
    "tr_add_pick": ("Выбери трейт в таблице", "Select a trait in the table"),
    "tr_add_nomatch": ("Ничего не найдено", "Nothing matches"),
    "tr_add_do": ("Добавить", "Add"),
    "tr_add_confirm": ("Открыть трейт «%s»? Он появится в меню трейтов с уровнем 0.",
                       "Unlock the trait “%s”? It will appear in the trait menu at level 0."),
    "tr_add_arch_confirm": ("«%s» игра открывает, когда архетип %s достигает 10 уровня, а у этого персонажа он "
                            "ниже (или его нет). Игра может убрать трейт при загрузке. Всё равно открыть?",
                            "The game unlocks “%s” when the %s archetype reaches level 10, and this character's is "
                            "lower (or missing). The game may remove the trait on load. Unlock it anyway?"),
    "tr_added": ("Открыт трейт: %s", "Trait unlocked: %s"),
    # add item
    "bp_path": ("Путь блюпринта (например /Game/World_Base/Items/Materials/Scraps/Material_Scraps."
                "Material_Scraps_C):",
                "Blueprint path (e.g. /Game/World_Base/Items/Materials/Scraps/Material_Scraps.Material_Scraps_C):"),
    "kind_material": ("Материал / расходник (есть количество)", "Material / consumable (has a quantity)"),
    "kind_equipment": ("Кольцо / амулет / броня (без количества)", "Ring / amulet / armor (no quantity)"),
    "quantity": ("Количество:", "Quantity:"),
    "add": ("Добавить", "Add"),
    "add_warn": ("Экспериментально. Оружие так не добавляй — ему нужны данные патронов и модов.\n"
                 "Неверный путь = предмет-пустышка, который игра может выкинуть или на котором может упасть. "
                 "Бэкап делается автоматически.",
                 "Experimental. Don't add weapons this way — they need ammo and mod data.\n"
                 "A wrong path creates a dummy item the game may delete or crash on. "
                 "A backup is made automatically."),
    # raw
    "path_filter": ("Фильтр по пути:", "Path filter:"),
    "find": ("Найти", "Find"),
    "col_path": ("Путь", "Path"),
    "col_type_s": ("Тип", "Type"),
    "col_value": ("Значение", "Value"),
    "raw_note": ("Прямое редактирование любых числовых/логических/строковых полей. Работает и для save_0.sav.\n"
                 "Ты сам отвечаешь за смысл значений.",
                 "Direct editing of any numeric/boolean/string field. Works for save_0.sav too.\n"
                 "You are responsible for what the values mean."),
    "matches": ("всего %d", "%d matches"),
    "matches_cut": (", видно %d", " (first %d)"),
    # teleport
    "tab_tp": ("Телепорт", "Teleport"),
    "world": ("Мир:", "World:"),
    "active_mark": (" (активный)", " (active)"),
    "campaign": ("Кампания", "Campaign"),
    "adventure": ("Приключение: %s", "Adventure: %s"),
    "show_unvisited": ("Неисследованные зоны", "Unexplored zones"),
    "show_links": ("Переходы между зонами", "Zone transitions"),
    "tp_info": ("Загрузка сейчас:  %s\nПосле смерти:       %s", "Loads into now:   %s\nAfter death:         %s"),
    "col_zone": ("Зона", "Zone"),
    "col_point": ("Точка", "Point"),
    "col_open": ("Открыта", "Discovered"),
    "type_Waypoint": ("Камень мира", "World stone"),
    "type_Checkpoint": ("Чекпоинт", "Checkpoint"),
    "type_Link": ("Переход", "Transition"),
    "stone_open_btn": ("Открыть камень", "Open stone"),
    "stone_open_all_btn": ("Открыть все камни мира", "Open all stones"),
    "stone_not_stone": ("Открыть можно только камень мира (тип «Камень мира»).",
                        "Only world stones (type “World stone”) can be opened."),
    "stone_already": ("«%s» уже открыт.", "“%s” is already open."),
    "stone_opened": ("Открыт камень мира: %s", "World stone opened: %s"),
    "stone_all_open": ("В мире «%s» все камни уже открыты.", "All world stones of “%s” are already open."),
    "stone_open_all_confirm": ("Открыть %d камней мира в «%s»?\n\n%s\n\nОни появятся в меню путешествия "
                               "камня мира. Бэкап сделается при сохранении.",
                               "Open %d world stones in “%s”?\n\n%s\n\nThey will appear in the world stone "
                               "travel menu. A backup is made on save."),
    "stone_opened_all": ("Открыто камней мира: %d (%s)", "World stones opened: %d (%s)"),
    "tp_btn": ("Телепорт сюда", "Teleport here"),
    "tp_note": ("Как пользоваться: закрой игру → выбери точку → «Телепорт сюда» → «Сохранить» → загрузись.\n"
                "Безопаснее всего камни мира и чекпоинты в уже открытых зонах.",
                "How to use: close the game → pick a point → «Teleport here» → «Save» → load in.\n"
                "World stones and checkpoints in discovered zones are the safest."),
    "tp_warn": ("⚠ Неоткрытые камни мира (⚠ в таблице) могут дать чёрный экран. Переходы и неисследованные зоны — на свой "
                "риск: можно появиться за туманной стеной или пропустить триггер квеста. Игра должна быть закрыта "
                "полностью — выход в меню не подходит. Бэкап делается автоматически.",
                "⚠ Undiscovered world stones (⚠ in the table) may give a black screen. Transitions and unexplored zones are at "
                "your own risk: you may spawn behind a fog wall or skip a quest trigger. The game must be fully "
                "closed — quitting to the main menu is not enough. A backup is made automatically."),
    "bm_info": ("Blood Moon:  шанс %s%% · последняя проверка %s · последний раз был %s",
                "Blood Moon:  chance %s%% · last check %s · last occurred %s"),
    "bm_none": ("Blood Moon: в этом мире события нет (оно бывает только в Yaesha)",
                "Blood Moon: this world has no such event (Yaesha only)"),
    "bm_btn": ("Вызвать Blood Moon", "Summon Blood Moon"),
    "bm_confirm": ("Шанс Blood Moon станет 100%, а время последней проверки сдвинется на сутки назад.\n"
                   "Игра сама запустит событие при ближайшей загрузке зоны в этом мире, сама его закончит "
                   "и сама сбросит шанс.\nПродолжить?",
                   "The Blood Moon chance becomes 100% and the last check time moves one day back.\n"
                   "The game itself starts the event on the next zone load in this world, ends it and "
                   "resets the chance.\nContinue?"),
    "bm_done": ("Blood Moon подготовлен: 100% при следующей загрузке зоны", "Blood Moon prepared: 100% on the next zone load"),
    "tp_pick": ("Выбери точку в таблице", "Select a point in the table"),
    "tp_confirm_risky": ("%s — %s.\nЭто не открытый камень мира/чекпоинт, возможен черный экран или поломка квеста.\n"
                         "Всё равно телепортировать?",
                         "%s — %s.\nThis is not a discovered world stone/checkpoint; a black screen or a broken quest "
                         "is possible.\nTeleport anyway?"),
    "tp_confirm_stone": ("%s — %s.\n\nЭтот камень мира ещё не открыт. В игре проверено два таких случая: "
                         "Mournful Promenade (зона уже посещена) дал чёрный экран при загрузке, The Great Hall "
                         "(зона ещё не посещена) сработал. Закономерность пока неясна.\n\nБэкап сделается "
                         "автоматически; при чёрном экране закрой игру через диспетчер задач и восстанови его.\n\n"
                         "Телепортировать?",
                         "%s — %s.\n\nThis world stone has not been discovered yet. Two such cases were tested in "
                         "game: Mournful Promenade (zone already visited) gave a black screen on load, The Great Hall "
                         "(zone not visited yet) worked. The pattern is not clear yet.\n\nA backup is made "
                         "automatically; on a black screen kill the game in Task Manager and restore it.\n\n"
                         "Teleport?"),
    "tp_confirm_world": ("Сейчас активен другой мир. %s станет активным — игра загрузит его. Продолжить?",
                         "Another world is active. %s will become the active world — the game will load it. Continue?"),
    "tp_done": ("Телепорт: %s · %s", "Teleport: %s · %s"),
    "risky": ("рискованная точка", "risky point"),
    "no_world": ("Файл мира save_%d.sav не найден рядом с profile.sav", "World file save_%d.sav not found next to profile.sav"),
    "world_dirty": ("Есть несохранённый телепорт. Отбросить его?", "There is an unsaved teleport. Discard it?"),
    # undo / changes / stale
    "changes": ("Изменения (%d)", "Changes (%d)"),
    "undo": ("Отменить", "Undo"),
    "changes_title": ("Несохранённые изменения", "Unsaved changes"),
    "no_changes_yet": ("Изменений пока нет", "No changes yet"),
    "undo_last": ("Отменить последнее", "Undo last"),
    "undo_all": ("Отменить все", "Undo all"),
    "close": ("Закрыть", "Close"),
    "undone": ("Отменено: %s", "Undone: %s"),
    "nothing_to_undo": ("Отменять нечего", "Nothing to undo"),
    "nothing_to_save": ("Изменений нет — сохранять нечего.", "No changes — nothing to save."),
    "save_confirm": ("Записать изменения (%d)?\n\n%s", "Write %d change(s)?\n\n%s"),
    "stale_save": ("%s изменился на диске после открытия — скорее всего, его записала игра.\n"
                   "Сохранение отменено, чтобы не откатить твой прогресс.\n\n"
                   "Перечитать файлы сейчас? Несохранённые правки (%d) будут потеряны, их придётся повторить.",
                   "%s changed on disk after it was opened — most likely the game saved it.\n"
                   "Saving was cancelled so your progress is not rolled back.\n\n"
                   "Reload the files now? Unsaved edits (%d) will be lost and must be redone."),
    "stale_status": ("⚠ %s изменён игрой после открытия — сохранить нельзя, нажми «Перечитать»",
                     "⚠ %s was changed by the game after opening — can't save, press «Reload»"),
    "auto_reloaded": ("%s обновлён игрой — данные перечитаны", "%s was updated by the game — reloaded"),
    "col_file": ("Файл", "File"),
    "col_change": ("Изменение", "Change"),
    # backups
    "bk_title": ("Бэкапы", "Backups"),
    "col_source": ("Источник", "Source"),
    "col_date": ("Дата", "Date"),
    "col_size": ("Размер", "Size"),
    "src_editor": ("редактор", "editor"),
    "src_game": ("игра", "game"),
    "restore_btn": ("Восстановить", "Restore"),
    "open_folder": ("Открыть папку", "Open folder"),
    "bk_restore_confirm": ("Заменить %s бэкапом от %s?\nТекущий файл сначала сохранится в бэкапы.",
                           "Replace %s with the backup from %s?\nThe current file is backed up first."),
    "bk_unsaved_note": ("\n\nНесохранённые правки в редакторе (%d) будут потеряны.",
                        "\n\nUnsaved edits in the editor (%d) will be lost."),
    "bk_restored": ("Восстановлено: %s\nиз %s\n\nПрежний файл сохранён:\n%s",
                    "Restored: %s\nfrom %s\n\nThe previous file was saved to:\n%s"),
    "col_inside": ("Что внутри", "Contents"),
    "bk_inside": ("%s · трейты %d / %d", "%s · traits %d / %d"),
    "bk_details_profile": ("Персонажей: %d · активный: %s", "Characters: %d · active: %s"),
    "bk_details_world": ("Активный мир: %s · загрузка: %s · наиграно %.1f ч",
                         "Active world: %s · loads into: %s · played %.1f h"),
    "bk_keep": ("Хранить бэкапов на файл:", "Backups to keep per file:"),
    "bk_keep_all": ("все", "all"),
    "bk_pruned": ("Удалено старых бэкапов: %d", "Old backups removed: %d"),
    "bk_none": ("Бэкапов пока нет", "No backups yet"),
    "bk_note": ("Бэкапы редактора делаются перед каждым сохранением и восстановлением; самые старые удаляются "
                "сверх заданного количества. Файлы .bak1–3 — собственные бэкапы игры, их редактор не трогает.",
                "Editor backups are made before every save and restore; the oldest beyond the chosen number are "
                "removed. .bak1–3 are the game's own backups, the editor never touches them."),
    # blood moon reset
    "bm_reset_btn": ("Сбросить шанс (5%)", "Reset chance (5%)"),
    "bm_stuck": ("⚠ Событие уже было, а шанс остался 100% — нажми «Сбросить шанс», иначе Blood Moon будет "
                 "почти на каждой проверке", "⚠ The event already happened but the chance stayed at 100% — press "
                 "«Reset chance» or Blood Moon will fire on almost every check"),
    "bm_reset_done": ("Шанс Blood Moon сброшен на 5%", "Blood Moon chance reset to 5%"),
    # teleport names
    "col_id": ("ID", "ID"),
    "hint_Start": ("начало", "start"), "hint_End": ("конец", "end"), "hint_Mid": ("середина", "middle"),
    "hint_Final": ("финал", "final"), "hint_Town": ("город", "town"), "hint_POI": ("у объекта", "at POI"),
    "hint_Parent": ("выход наружу", "exit outside"), "hint_Child": ("вход", "entrance"), "hint_Exit": ("выход", "exit"),
    "hint_Zone": ("зона", "zone"), "hint_Dungeon": ("данж", "dungeon"), "hint_Overworld": ("поверхность", "overworld"),
    "hint_Trans": ("переход", "transition"),
    # analysis
    "tab_an": ("Анализ мира", "World analysis"),
    "only_missing": ("Только с недостающим лутом", "Only with missing loot"),
    "col_what": ("Что", "What"),
    "col_where": ("Где", "Where"),
    "col_state": ("Статус", "Status"),
    "col_loot": ("Лут", "Loot"),
    "state_done": ("пройдено", "done"),
    "owned": ("✓ есть", "✓ owned"),
    "missing": ("✗ нет", "✗ missing"),
    "an_summary": ("В ролле: %d записей · не хватает предметов: %d", "In this roll: %d entries · missing items: %d"),
    "an_boss": ("Босс", "Boss"), "an_miniboss": ("Мини-босс", "Mini-boss"), "an_dungeon": ("Данж", "Dungeon"),
    "an_overworld_POI": ("Точка интереса", "Point of interest"), "an_injectable": ("Событие зоны", "Zone event"),
    "an_location": ("Лут локации", "Location loot"), "an_item": ("Предмет", "Item"), "an_event": ("Событие", "Event"),
    "an_story": ("Сюжет", "Story"), "an_trait": ("Книга трейта", "Trait book"),
    "an_note": ("Лут — из базы lib.remnant2.analyzer (AndrewSav), русские названия — из RemnantOverseer (Angelore). «Есть» — предмет уже в инвентаре "
                "выбранного персонажа.", "Loot comes from lib.remnant2.analyzer (AndrewSav), localized names from RemnantOverseer (Angelore). "
                "«Owned» means the item is already in the selected character's inventory."),
    "an_to_tp": ("Телепорт в эту зону…", "Teleport to this zone…"),
    "an_copy_btn": ("Скопировать недостающее", "Copy missing items"),
    "an_copy_head": ("%s — не хватает предметов: %d", "%s — missing items: %d"),
    "an_copy_done": ("Скопировано в буфер обмена: %d недостающих предметов", "Copied to the clipboard: %d missing items"),
    "an_copy_none": ("В этом ролле всё уже есть — копировать нечего.", "Nothing is missing in this roll, nothing to copy."),
    "an_no_zone": ("У этой записи нет зоны", "This entry has no zone"),
    # catalog
    "item_type": ("Тип:", "Type:"),
    "hide_owned": ("Скрыть то, что уже есть", "Hide owned"),
    "col_world": ("Мир", "World"),
    "col_have": ("Есть", "Owned"),
    "add_selected": ("Добавить выбранное", "Add selected"),
    "manual_hdr": ("ВРУЧНУЮ ПО ПУТИ (для опытных)", "MANUAL BY PATH (advanced)"),
    "where_get": ("Где взять в игре: %s", "Where to get it in game: %s"),
    "already_have": ("%s уже есть в инвентаре — количество меняется в «Моих предметах»",
                     "%s is already in the inventory — change the quantity in «My items»"),
    "pick_item": ("Выбери предмет в таблице", "Select an item in the table"),
    "catalog_note": ("Оружие добавляется на +0, у оружия боссов — сразу со встроенным модом. Фрагменты реликвий получают "
                     "уровень лучшего фрагмента персонажа. Навыки отсюда не добавляются.",
                     "Weapons are added at +0, boss weapons with their built-in mod. Relic fragments get the level of "
                     "the character's best fragment. Skills can't be added here."),
    # fragment rarity
    "rank_btn": ("Редкость фрагмента…", "Fragment rarity…"),
    "rank_n": ("Редкость фрагментов (%d)…", "Fragment rarity (%d)…"),
    "rank_pick": ("Редкость:", "Rarity:"),
    "rank_step": ("Улучшение:", "Upgrade:"),
    "rank_now": ("Сейчас: %s", "Now: %s"),
    "rank_best": ("Лучший фрагмент этого персонажа: %s", "This character's best fragment: %s"),
    "rank_set": ("Поставить %s", "Set to %s"),
    # search, comparison of backups, levels of a build
    "srch_btn": ("Поиск", "Search"),
    "srch_title": ("Поиск по всему редактору", "Search the whole editor"),
    "tip_srch": ("Найти предмет, трейт, испытание или место: есть ли у персонажа и где взять (Ctrl+K)", "Find an item, trait, challenge or place: whether the character has it and where to get it (Ctrl+K)"),
    "srch_where": ("В текущем мире", "In the current world"),
    "srch_place": ("Место", "Place"),
    "srch_seen": ("посещено", "visited"),
    "srch_unseen": ("ещё не посещено", "not visited yet"),
    "srch_show": ("Показать", "Show"),
    "srch_hint": ("Введи название предмета, трейта, испытания или места, на своём языке или на английском.", "Type the name of an item, trait, challenge or place, in your language or in English."),
    "srch_none": ("Ничего не найдено", "Nothing found"),
    "srch_count": ("Найдено: %d", "Found: %d"),
    "srch_first": ("Найдено: %d, показаны первые %d", "Found: %d, the first %d are shown"),
    "diff_pick": ("Выбери бэкап, чтобы увидеть, что изменит восстановление.", "Select a backup to see what restoring it would change."),
    "diff_now": ("Сейчас", "Now"),
    "diff_then": ("После восстановления", "After restoring"),
    "diff_unknown": ("Сравнить с текущим файлом не получилось.", "This could not be compared with the current file."),
    "diff_sum": ("Если восстановить: пропадёт %d, вернётся %d, изменится %d", "If you restore it: %d gone, %d back, %d changed"),
    "diff_none": ("Бэкап не отличается от текущего файла.", "The backup is the same as the current file."),
    "diff_world": ("Мир", "World"),
    "diff_hours": ("%.1f ч", "%.1f h"),
    "diff_roll": ("Мир", "World"),
    "diff_other": ("другой", "a different one"),
    "diff_zones": ("Посещено зон", "Zones visited"),
    "diff_place": ("Место загрузки", "Loads at"),
    "diff_played": ("Наиграно", "Time played"),
    "diff_worn": ("Надето", "Worn"),
    "diff_arch": ("Уровень архетипа", "Archetype level"),
    "build_on": ("Сборка надета. Не забудь сохранить.", "The build is on. Remember to save."),
    "build_traits_done": ("Трейты розданы как в сборке.", "The traits are set as in the build."),
    "build_lvl": ("Поднять уровни как в сборке", "Raise levels as in the build"),
    "build_lvl_done": ("Повышен уровень у предметов: %d.", "Items upgraded: %d."),
    "build_lvl_only": ("Всё из этой сборки уже надето, но уровни ниже. Чтобы поднять их, поставь галочку «Поднять уровни как в сборке».", "Everything in this build is on already, but with lower levels. To raise them, tick “Raise levels as in the build”."),
    "toast_saved": ("Сохранено, бэкап сделан", "Saved, a backup was made"),
    # all fields: warnings
    "raw_warn": ("⚠ Вкладка для опытных: неверное значение может испортить сейв. Смотреть можно спокойно.", "⚠ For experienced users: a wrong value can break the save. Looking around is safe."),
    "raw_first": ("Прямая правка полей сейва.\n\nРедактор не знает, что значит каждое поле, и не проверит значение. Неверное может испортить персонажа или мир.\n\nПеред сохранением делается бэкап, вернуть его можно в окне «Бэкапы…».\n\nПродолжить? До перезапуска редактора этот вопрос больше не появится.", "Editing the fields of the save directly.\n\nThe editor does not know what every field means and does not check the value. A wrong one can break the character or the world.\n\nA backup is made before saving; you can bring it back in “Backups…”.\n\nContinue? This question will not come again until the editor is restarted."),
    "pick_first": ("Сначала выбери, что изменить.", "First select what to change."),
    # world analysis: cannot be got in this roll
    "an_gone": ("— здесь уже не взять", "— not available here"),
    "itype_ring": ("Кольцо", "Ring"), "itype_amulet": ("Амулет", "Amulet"), "itype_armor": ("Броня", "Armor"),
    "itype_relic": ("Реликвия", "Relic"), "itype_engram": ("Энграмма", "Engram"),
    "itype_consumable": ("Расходник", "Consumable"), "itype_concoction": ("Настойка", "Concoction"),
    "itype_currency": ("Валюта", "Currency"), "itype_material": ("Материал", "Material"),
    "itype_mutator": ("Мутатор", "Mutator"),
    # tooltips (hover hints)
    "tip_open": ("Открыть другой profile.sav или save_N.sav", "Open another profile.sav or save_N.sav"),
    "tip_reload": ("Перечитать файлы с диска (F5). Несохранённые правки пропадут.",
                   "Read the files from disk again (F5). Unsaved edits are lost."),
    "tip_save": ("Записать изменения (Ctrl+S). Перед записью делается бэкап. Игра должна быть закрыта.",
                 "Write the changes (Ctrl+S). A backup is made first. The game must be closed."),
    "tip_undo": ("Отменить последнюю правку (Ctrl+Z)", "Undo the last change (Ctrl+Z)"),
    "tip_backups": ("Бэкапы редактора и игры: посмотреть и восстановить", "Editor and game backups: view and restore"),
    "tip_set_xp": ("Уровень выбранного архетипа ползунком 0–10", "Level of the selected archetype with a 0–10 slider"),
    "tip_max_level": ("Сразу 10 уровень выбранному архетипу", "Level 10 for the selected archetype at once"),
    "tip_res_edit": ("Изменить выбранное значение", "Change the selected value"),
    "tip_res_all": ("Одно количество всем ресурсам одной правкой", "One quantity for every resource in one change"),
    "tip_qty": ("Количество выбранного предмета", "Quantity of the selected item"),
    "tip_inv_max": ("Выделенные предметы (Ctrl/Shift+клик) или, если выделено не больше одного, все в списке — "
                    "до игрового максимума: оружие +20 (оружие боссов +10), мутаторы +10, фрагменты реликвий 31 (Mythic). Одна правка, Ctrl+Z "
                    "отменяет всё сразу",
                    "The selected items (Ctrl/Shift+click) or, with one or none selected, everything in the list, "
                    "to the in-game maximum: weapons +20 (boss weapons +10), mutators +10, relic fragments 31 (Mythic). One change, Ctrl+Z "
                    "undoes all of it"),
    "tip_level": ("Уровень улучшения оружия, мутатора или фрагмента (до игрового максимума)",
                  "Upgrade level of a weapon, mutator or fragment (up to the game's maximum)"),
    "tip_del": ("Удалить предмет (Delete). Надетое и назначенное в радиальное меню не удаляется.",
                "Delete the item (Delete). Equipped and radial-bound items are refused."),
    "tip_qi": ("Ключи, монеты и другие предметы, которые хранятся в сейве мира",
               "Keys, coins and other items stored in the world save"),
    "tip_trait_level": ("Уровень выбранного трейта (0–10)", "Level of the selected trait (0–10)"),
    "tip_trait_add": ("Открыть трейт, которого у персонажа ещё нет", "Unlock a trait the character doesn't have yet"),
    "tip_add_selected": ("Добавить выбранный предмет в инвентарь (двойной клик)",
                         "Add the selected item to the inventory (double-click)"),
    "tip_add_set": ("Добавить все недостающие части этого сета брони", "Add all missing pieces of this armor set"),
    "tip_remove_selected": ("Удалить выбранный предмет из инвентаря (Delete)",
                            "Remove the selected item from the inventory (Delete)"),
    "tip_tp": ("Игра загрузит тебя в выбранной точке (двойной клик)",
               "The game will load you at the selected point (double-click)"),
    "tip_stone_open": ("Камень мира появится в меню путешествий", "The world stone appears in the travel menu"),
    "tip_stone_open_all": ("Открыть все камни мира в этом мире", "Open every world stone of this world"),
    "tip_bm": ("Blood Moon начнётся при следующей загрузке зоны", "Blood Moon starts on the next zone load"),
    "tip_bm_reset": ("Вернуть обычный шанс Blood Moon после вызова", "Back to the normal Blood Moon chance after summoning"),
    "tip_an_to_tp": ("Перейти к точкам телепорта этой зоны", "Go to this zone's teleport points"),
    "tip_an_copy": ("Скопировать список недостающих предметов в буфер обмена",
                    "Copy the list of missing items to the clipboard"),
    "tip_show_tech": ("Показать тип данных и ID (для опытных)", "Show data type and IDs (advanced)"),
    "tip_show_unvisited": ("Показать зоны, где ты ещё не был", "Show zones you haven't visited yet"),
    "tip_show_links": ("Показать переходы между зонами (рискованнее камней и чекпоинтов)",
                       "Show transitions between zones (riskier than stones and checkpoints)"),
    "tip_hide_owned": ("Скрыть то, что уже есть в инвентаре", "Hide what is already in the inventory"),
    "tip_only_missing": ("Показать только то, где не хватает лута", "Show only entries with missing loot"),
    # collection
    "tab_col": ("Коллекция", "Collection"),
    # character cards
    "ov_primary": ("Основной архетип", "Primary archetype"),
    "ov_secondary": ("Второй архетип", "Secondary archetype"),
    "ov_level": ("уровень %d / 10", "level %d / 10"),
    "ov_power": ("Уровень силы", "Power level"),
    "ov_items": ("Уровень предметов", "Item level"),
    "ov_traits": ("Очки трейтов", "Trait points"),
    "ov_xp": ("Опыт персонажа", "Character XP"),
    "ov_coll": ("Коллекция", "Collection"),
    # right-click menus
    "menu_max": ("Улучшить до максимума", "Upgrade to max"),
    "menu_max_n": ("Улучшить до максимума (%d)", "Upgrade to max (%d)"),
    "menu_where": ("Где взять…", "Where to get it…"),
    "menu_collection": ("Показать в коллекции", "Show in Collection"),
    "menu_copy_name": ("Копировать название", "Copy name"),
    "menu_copy_names": ("Копировать названия", "Copy names"),
    "menu_copy_path": ("Копировать путь", "Copy path"),
    "menu_copy_value": ("Копировать значение", "Copy value"),
    "copied": ("Скопировано: %s", "Copied: %s"),
    "menu_level_n": ("Уровень улучшения (%d)…", "Upgrade level (%d)…"),
    "level_prompt_many": ("Уровень для предметов: %d шт.\nУ каждого он будет не выше его максимума. У кого уровень выше указанного, он понизится.",
                          "Level for %d items.\nEach one stops at its own maximum. Items above this level are lowered to it."),
    "levels_change": ("Уровень у предметов (%d): %d", "Level of items (%d): %d"),
    "tile_level": ("уровень %d", "level %d"),
    "launch_btn": ("Запустить игру", "Launch Game"),
    "launched_btn": ("Игра запущена", "Launched"),
    "tip_launch": ("Запустить Remnant 2 через Steam. Несохранённые изменения редактор предложит сохранить.",
                   "Start Remnant 2 through Steam. The editor offers to save unsaved changes first."),
    "launch_epic": ("Эти сохранения из версии Epic Games. Кнопка запускает только версию Steam — запусти игру из Epic.",
                    "These saves belong to the Epic Games version. The button starts the Steam version only: launch "
                    "the game from Epic."),
    "launch_running": ("Remnant 2 уже запущен.", "Remnant 2 is already running."),
    "launch_save": ("Есть несохранённые изменения (%d). Сохранить их и запустить игру?",
                    "There are unsaved changes (%d). Save them and launch the game?"),
    "launch_fail": ("Не удалось запустить игру через Steam: %s\n\nЗапусти её как обычно.",
                    "Could not start the game through Steam: %s\n\nStart it the usual way."),
    "launch_status": ("Запускаю Remnant 2 через Steam…", "Starting Remnant 2 through Steam…"),
    # loadout
    "sc_btn": ("Ярлык на рабочий стол", "Desktop shortcut"),
    "tip_sc": ("Создать на рабочем столе ярлык для запуска редактора. Если перенесёшь папку редактора, нажми ещё раз.",
               "Put a shortcut that starts the editor on the desktop. If you move the editor's folder, click again."),
    "sc_done": ("Ярлык «%s» на рабочем столе.", "The shortcut “%s” is on your desktop."),
    "sc_fail": ("Не удалось создать ярлык: %s", "Could not create the shortcut: %s"),
    "tab_ch": ("Испытания", "Challenges"),
    "ch_view_all": ("Все", "All"),
    "ch_view_reward": ("С наградой", "With a reward"),
    "ch_view_achievement": ("Достижения", "Achievements"),
    "ch_hide_done": ("Скрыть выполненные", "Hide completed"),
    "ch_count": ("выполнено %d из %d", "%d of %d completed"),
    "ch_when": ("Данные на %s. Игра записывает прогресс, когда сохраняется, например при переходе в другую зону или выходе "
                "в меню. Вкладка ничего не меняет в сейве.",
                "As of %s. The game writes the progress when it saves, for example when you enter another zone or quit to "
                "the menu. This tab changes nothing in the save."),
    "ch_follow_on": ("☆ Следить в игре", "☆ Follow in the game"),
    "ch_follow_off": ("★ Больше не следить", "★ Stop following"),
    "tip_ch_follow": ("Испытание будет первым в списке «Цели» в окне поверх игры, и о его прогрессе придёт сообщение.",
                      "The challenge comes first in the “Goals” list of the window above the game, and a message tells you "
                      "about its progress."),
    "mini_v_goal": ("Цели", "Goals"),
    "mini_none_goal": ("Все испытания выполнены", "All challenges are completed"),
    "mini_goal_when": ("Прогресс на %s. Обновится, когда игра сохранится: перейди в другую зону или выйди в меню.",
                       "Progress as of %s. It updates when the game saves: enter another zone or quit to the menu."),
    "mini_goal": ("Подробности", "Details"),
    "mini_goal_left": ("Осталось: %s", "Left: %s"),
    "mini_goal_gives": ("Открывает: %s", "Unlocks: %s"),
    "mini_goal_ach": ("Достижение «%s»", "Achievement “%s”"),
    "mini_goal_on": ("☆ Следить", "☆ Follow"),
    "mini_goal_off": ("★ Слежу", "★ Following"),
    "news_goal_done": ("Выполнено: %s", "Completed: %s"),
    "ch_pick": ("Выбери испытание", "Select a challenge"),
    "ch_done": ("Выполнено", "Completed"),
    "ch_progress": ("Прогресс: %s из %s", "Progress: %s of %s"),
    "ch_other_char": ("Награда уже открыта на аккаунте, этот персонаж: %s из %s",
                      "The account already has the award; this character: %s of %s"),
    "ch_kind_challenge": ("Испытание", "Challenge"),
    "ch_kind_achievement": ("Достижение", "Achievement"),
    "ch_steps": ("Этапы", "Steps"),
    "ch_rewards": ("Что открывает", "What it unlocks"),
    "tab_loadout": ("Loadout", "Loadout"),
    "lo_note": ("Клик по слоту: выбрать предмет из инвентаря. Правый клик: снять.",
                "Click a slot to pick an item you own. Right-click to take it off."),
    "lo_empty": ("пусто", "empty"),
    "lo_built_in": ("встроен", "built in"),
    "lo_change": ("Сменить…", "Change…"),
    "lo_equip": ("Надеть", "Equip"),
    "lo_take_off": ("Снять", "Take off"),
    "lo_on": ("на: %s", "on: %s"),
    "lo_nothing": ("В инвентаре нет подходящих предметов. Добавить их можно на вкладке «Инвентарь».",
                   "You own nothing that fits here. Items can be added on the Inventory tab."),
    "lo_done": ("%s: %s", "%s: %s"),
    "lo_taken": ("%s: снято «%s»", "%s: took off %s"),
    "lo_fixed_arch": ("Второй архетип откроется по ходу игры", "The second archetype opens as you play"),
    "lo_fragments": ("Фрагменты реликвии", "Relic fragments"),
    "lo_level": ("уровень %d", "level %d"),
    "lo_no_skill": ("не использовался", "never used"),
    "lo_arch_new": ("Этот архетип ещё не прокачан: у него 0 уровень или нет открытых навыков. С таким архетипом игра "
                    "может забрать очки трейтов. Один раз надень его в самой игре и получи 1 уровень, после этого его "
                    "можно будет ставить здесь.",
                    "This archetype was not started yet: it is level 0 or has no skill unlocked. The game may take "
                    "trait points away with it. Put it on once in the game and reach level 1; after that it can be "
                    "set here."),
    "lo_fixed_mod": ("Этот мод встроен в оружие", "This mod is part of the weapon"),
    "lo_fixed_prism": ("Призма меняется в игре", "The prism is changed in the game"),
    # the prism window
    # the Prism tab
    "tab_prism": ("Призма", "Prism"),
    "pr_bonuses": ("Бонусы призмы", "Prism bonuses"),
    "pr_rolls": ("Шансы выпадения", "Roll chances"),
    "pr_none": ("Призмы ещё нет: она появится здесь, когда ты получишь её в игре", "No prism yet: it shows up here once you get one in the game"),
    "pr_leg_first": ("Сначала сними легендарный бонус: ему нужны все пять бонусов +10", "Take the legendary bonus off first: it needs all five bonuses at +10"),
    "pr_full": ("Все пять мест заняты: сначала сними один из бонусов", "All five places are taken: take one of the bonuses off first"),
    "pr_set_xp": ("Изменить опыт…", "Change experience…"),
    "pr_menu": ("Изменить призму…", "Change the prism…"),
    "pr_empty": ("Выбрать бонус…", "Choose a bonus…"),
    "pr_legend": ("Легендарный бонус…", "Legendary bonus…"),
    "pr_legend_lock": ("Доступен, когда все пять бонусов +10", "Available when all five bonuses are +10"),
    "pr_max": ("Все до +10", "All to +10"),
    "pr_xp": ("Опыт", "Experience"),
    "pr_xp_of": ("из %s до следующего уровня", "of %s for the next level"),
    "pr_xp_next": ("Хватит на уровень", "Fill for a level"),
    "pr_xp_full": ("Это наибольший уровень", "This is the highest level"),
    "pr_pick": ("Выбор бонуса", "Choose a bonus"),
    "pr_choose": ("Выбрать", "Choose"),
    "pr_col_bonus": ("Бонус", "Bonus"),
    "pr_col_what": ("Что даёт", "What it does"),
    "pr_kind_single": ("обычный", "regular"),
    "pr_kind_fusion": ("слитый", "fused"),
    "pr_kind_legendary": ("легендарный", "legendary"),
    # builds
    "build_mine_btn": ("Скопировать код сборки", "Copy build code"),
    "build_open_btn": ("Вставить код…", "Paste a code…"),
    "tip_build_mine": ("Копирует код твоей экипировки и трейтов в буфер обмена. Его можно отправить кому угодно: "
                       "в нём только предметы и уровни.",
                       "Copies the code of your gear and traits to the clipboard. Send it to anyone: it holds only "
                       "items and levels."),
    "tip_build_open": ("Вставить код чужой сборки, посмотреть её и надеть",
                       "Paste the code of someone's build, look at it and wear it"),
    "build_open": ("Код сборки", "Build code"),
    "build_copied_btn": ("✓ Скопировано", "✓ Copied"),
    "build_copied": ("Код сборки скопирован в буфер обмена: %s", "Build code copied to the clipboard: %s"),
    "build_field": ("Код сборки (Ctrl+V):", "Build code (Ctrl+V):"),
    "build_paste": ("Вставить из буфера", "Paste from clipboard"),
    "build_from_clip": ("Вставлено из буфера обмена.", "Pasted from the clipboard."),
    "build_waiting": ("Скопируй код сборки и вставь его в поле выше.", "Copy a build code and paste it above."),
    "build_good": ("✓ Код верный: %s. Есть у персонажа: %d из %d.", "✓ Good code: %s. The character has %d of %d."),
    "build_empty": ("На персонаже ничего нет.", "The character wears nothing."),
    "build_none": ("В этом тексте нет кода сборки. Код начинается с R2BUILD.",
                   "There is no build code in this text. A code starts with R2BUILD."),
    "build_broken": ("Код повреждён или скопирован не полностью. Скопируй его ещё раз целиком.",
                     "The code is damaged or incomplete. Copy the whole code again."),
    "build_newer": ("Этот код сделан в более новой версии редактора. Обнови редактор, чтобы его открыть.",
                    "This code was made with a newer version of the editor. Update the editor to open it."),
    "build_col_slot": ("Слот", "Slot"),
    "build_col_state": ("У персонажа", "Character has"),
    "build_ok": ("✓ есть", "✓ yes"),
    "build_lower": ("ниже: %s", "lower: %s"),
    "build_missing": ("нет", "no"),
    "build_unknown": ("неизвестно", "unknown"),
    "build_add": ("Добавить недостающие предметы (%d)", "Add the missing items (%d)"),
    "build_wear": ("Надеть сборку", "Wear this build"),
    "build_worn": ("Надета сборка", "Build put on"),
    "build_wear_same": ("Эта сборка уже надета.", "This build is already on."),
    "build_wear_none": ("Надеть из этой сборки нечего.", "There is nothing in this build to put on."),
    "build_wear_left": ("Не надето:", "Left out:"),
    # prism in builds
    "build_prism": ("Поставить и призму", "Set the prism too"),
    "build_prism_done": ("Бонусы призмы заменены бонусами из сборки.", "The bonuses of the prism were replaced with those of the build."),
    "build_prism_only": ("Всё из этой сборки уже надето, отличается только призма. Чтобы сменить и её, поставь галочку «Поставить и призму».", "Everything in this build is on already, only the prism differs. To change it as well, tick “Set the prism too”."),
    "build_left_prism": ("призма не изменена: игра такую не создаёт", "prism not changed: the game never makes one like this"),
    "build_left_missing": ("нет в инвентаре", "not owned"),
    "build_left_arch": ("архетип ещё не прокачан в игре", "archetype not started in the game yet"),
    "build_left_place": ("нет подходящего места", "no place for it"),
    "build_left_closed": ("трейт не открыт", "trait not unlocked"),
    "build_left_less": ("поставлено меньше: столько очков нет или не помещается",
                        "set lower: not enough points, or no room for more"),
    "itype_quest_item": ("Квестовый предмет", "Quest item"),
    "itype_trait": ("Трейт", "Trait"),
    "an_zone": ("Текущая зона", "Current zone"),
    "tip_an_zone": ("Только то, что находится в зоне, где сейчас персонаж (по последнему сохранению игры), вместе с её "
                    "боковыми данжами",
                    "Only what is in the zone the character is in now (as of the game's last save), side dungeons "
                    "included"),
    "an_open": ("Скрыть пройденное", "Hide finished"),
    "tip_an_open": ("Убрать боссов, данжи и события, которые в этом мире уже пройдены",
                    "Leave out bosses, dungeons and events already finished in this world"),
    "an_here": ("Ты здесь: %s · осталось предметов: %d", "You are here: %s · items left: %d"),
    "an_updated": ("обновлено в %s", "updated at %s"),
    "live_status": ("Игра сохранилась в %s, данные обновлены", "The game saved at %s, data updated"),
    "live_got": ("Игра сохранилась в %s. Новое: %s", "The game saved at %s. New: %s"),
    "mini_btn": ("Поверх игры", "On top of the game"),
    "tip_mini": ("Маленькое окно поверх игры: что ещё не собрано в текущей зоне. Обновляется само, когда игра "
                 "сохраняется. Игра должна работать в окне без рамки или в обычном окне.",
                 "A small window above the game: what is left in the current zone. It updates by itself when the game "
                 "saves. The game has to run in borderless or windowed mode."),
    "mini_press": ("★ Нажми %s прямо в игре: окно покажет, что ещё не собрано в этой зоне и как это получить",
                   "★ Press %s in the game: a window shows what is left to collect in this zone and how to get it"),
    "mini_tip": ("Что ещё не собрано в этой зоне", "See what is left in this zone"),
    "mini_tip_pad": ("Нажми клавишу или зажми L3 + R3 на геймпаде", "Press the key, or hold L3 + R3 on the gamepad"),
    "mini_tip_sub": ("Нажми клавишу, чтобы показать или спрятать окно", "Press the key to show or hide the window"),
    "popups_box": ("Всплывающие сообщения в игре (клавиша, зона, новый ролл, находки, испытания)",
                   "Pop-up messages in the game (key, zone, new roll, finds, challenges)"),
    "news_zone": ("%s: осталось предметов %d", "%s: %d left to collect"),
    "news_wish": ("Из «Хочу»: %s", "Wish list: %s"),
    "news_press": ("%s — показать, что именно", "Press %s to see what"),
    "news_roll": ("Новый мир: %s", "New roll: %s"),
    "news_roll_wish": ("Новый мир: %s · из «Хочу»: %d", "New roll: %s · from your wish list: %d"),
    "news_roll_none": ("Из «Хочу» здесь ничего нет · не собрано: %d", "Nothing from your wish list · not collected: %d"),
    "news_roll_left": ("Ещё не собрано: %d", "Not collected yet: %d"),
    "news_more": ("и ещё %d", "and %d more"),
    "news_left": ("Осталось в этой зоне: %d", "Left in this zone: %d"),
    "news_all": ("В этой зоне больше ничего не осталось", "Nothing left in this zone"),
    "news_from_wish": ("Из списка «Хочу»", "From your wish list"),
    "mini_size_normal": ("обычное", "normal"),
    "mini_size_large": ("крупное", "large"),
    "mini_size_huge": ("очень крупное", "very large"),
    "tip_mini_size": ("Размер окна и сообщений поверх игры. Для больших экранов и телевизора бери крупнее.",
                      "How large the window and the messages above the game are. Go larger for a big screen or a TV."),
    "fix_mods_ask": ("Оружие без встроенного мода: %s.\n\nЕго добавила прежняя версия редактора (от 1.7.0 до 1.11.0) с "
                     "ошибкой, поэтому слот мода в игре пустой.\n\nВернуть мод? Если ты вставил туда другой мод, он вернётся "
                     "в инвентарь. После этого нажми «Сохранить».",
                     "Weapons without their built-in mod: %s.\n\nAn older version of the editor (1.7.0 to 1.11.0) added "
                     "them with an error, so the mod slot is empty in the game.\n\nRestore the mod? If you put another mod "
                     "in, it goes back to your inventory. Press Save afterwards."),
    "fix_mods_done": ("Возвращён встроенный мод: %s", "Built-in mod restored: %s"),
    "mini_no_key": ("без клавиши", "no key"),
    "tip_mini_key": ("Клавиша, которая показывает и прячет это окно прямо в игре. Работает, пока запущены игра и редактор "
                     "(редактор можно свернуть). Выбери такую, которую игра не использует.",
                     "The key that shows and hides this window right in the game. It works while the game and the editor "
                     "are running (the editor may be minimised). Pick one the game does not use."),
    "mini_key_taken": ("Клавиша %s занята другой программой, выбери другую",
                       "The key %s is used by another program, pick another one"),
    "mini_hide": ("%s — спрятать", "%s to hide"),
    "mini_title": ("Текущая зона", "Current zone"),
    "mini_no_world": ("Мир не открыт", "No world open"),
    "mini_v_zone": ("Зона", "Zone"),
    "mini_v_world": ("Весь мир", "Whole world"),
    "mini_v_wish": ("Хочу", "Wish list"),
    "mini_none_zone": ("Здесь всё собрано. Стрелка вправо покажет остальной мир.",
                       "Nothing left to collect here. The right arrow shows the rest of the world."),
    "mini_none_world": ("В этом мире всё собрано", "Nothing left to collect in this world"),
    "mini_none_wish": ("Список пуст. Выбери предмет в «Весь мир» и нажми End.",
                       "The list is empty. Pick an item in “Whole world” and press End."),
    "mini_how": ("Как получить", "How to get it"),
    "mini_no_note": ("Подсказки для этого предмета нет", "There is no hint for this item"),
    "mini_book": ("Книга трейта: даёт одно очко трейтов", "Trait book: gives one trait point"),
    "mini_not_here": ("в этом мире не найти", "not to be found in this world"),
    "mini_star_on": ("☆ Хочу", "☆ Wish"),
    "mini_star_off": ("★ В списке «Хочу»", "★ On the wish list"),
    "mini_keys": ("↑↓ выбор · ←→ список · End — отметить", "↑↓ pick · ←→ list · End: mark"),
    "mini_arrows": ("Стрелки", "Arrow keys"),
    "mini_pad": ("Геймпад", "Gamepad"),
    "mini_pad_keys": ("Держи L3: правый стик — выбор и список, R3 — отметить, L3 + R3 — спрятать",
                      "Hold L3: right stick to pick and change list, R3: mark, L3 + R3 to hide"),
    "mini_pad_found": ("Геймпад найден. В игре зажми L3 + R3 на полсекунды.",
                       "Gamepad found. In the game, hold L3 + R3 for half a second."),
    "mini_pad_none": ("Геймпад включён, но сейчас не найден: подключи его (Xbox или PlayStation).",
                      "Gamepad control is on, but none is found now: connect one (Xbox or PlayStation)."),
    "mini_pad_off": ("Управление с геймпада выключено.", "Gamepad control is off."),
    "tip_mini_pad": ("Управление окном с геймпада Xbox или PlayStation, пока игра на переднем плане.\n\n"
                     "Зажми оба стика (L3 + R3) на полсекунды: окно откроется или спрячется.\nПока зажат L3: правый стик "
                     "вверх и вниз — выбор, влево и вправо — другой список, короткое нажатие R3 — отметить.\n\n"
                     "Игра тоже видит эти нажатия, поэтому стой в безопасном месте.",
                     "Control the window with an Xbox or PlayStation gamepad while the game is in front.\n\n"
                     "Hold both sticks down (L3 + R3) for half a second to show or hide the window.\nWhile L3 is held: "
                     "right stick up and down to pick, left and right for another list, a short press of R3 to mark.\n\n"
                     "The game sees these presses too, so stand somewhere safe."),
    "tip_mini_arrows": ("Пока окно открыто поверх игры, оно управляется стрелками, а End добавляет предмет в «Хочу». "
                        "Игра в это время стрелок не видит. Выключи, если ходишь или играешь на стрелках.",
                        "While the window is open above the game, the arrow keys control it and End puts an item on the "
                        "wish list. The game does not see these keys meanwhile. Switch it off if you play with the "
                        "arrow keys."),
    "wl_filter": ("Хочу (%d)", "Wish list (%d)"),
    "tip_wl_filter": ("Только предметы из списка «Хочу». Добавить: кнопка справа или правый клик по предмету. Список "
                      "общий для всех персонажей.",
                      "Only items on your wish list. To add one: the button on the right, or right-click an item. The "
                      "list is shared by all characters."),
    "wl_only": ("Только «Хочу»", "Only wish list"),
    "tip_wl_only": ("Показать только то место, где в этом мире лежат предметы из списка «Хочу». Составить список можно в "
                    "«Коллекции».",
                    "Show only where this world has items from your wish list. Make the list in the Collection tab."),
    "wl_add": ("★ Хочу", "★ Add to wish list"),
    "wl_remove": ("Убрать из «Хочу»", "Remove from wish list"),
    "wl_btn_off": ("☆ Хочу", "☆ Wish list"),
    "wl_btn_on": ("★ Хочу", "★ Wish list"),
    "tip_wl_btn": ("Добавить в список «Хочу» или убрать из него. «Анализ мира» покажет, где предмет лежит в твоём мире.",
                   "Put it on the wish list or take it off. World analysis then shows where your world has it."),
    "wl_added": ("В списке «Хочу»: %s", "On the wish list: %s"),
    "wl_removed": ("Убрано из «Хочу»: %s", "Removed from the wish list: %s"),
    "wl_here": ("★ из «Хочу»: %d", "★ from the wish list: %d"),
    "wl_none_here": ("В этом мире нет ничего из списка «Хочу»", "This world has nothing from your wish list"),
    "wl_empty": ("Список пуст: правый клик по предмету → «★ Хочу»",
                 "The list is empty: right-click an item → “★ Add to wish list”"),
    "wl_no_write": ("Не удалось записать список «Хочу».\n%s", "The wish list could not be written.\n%s"),
    "mb_btn": ("Мои сборки…", "My builds…"),
    "tip_mb": ("Сохранить сборку под своим именем и надеть её позже в пару кликов",
               "Save a build under a name and put it on again later in a few clicks"),
    "mb_title": ("Мои сборки", "My builds"),
    "mb_save_now": ("Сохранить текущую…", "Save what I wear…"),
    "mb_note": ("Сохранённые сборки общие для всех персонажей и не пропадают при обновлении редактора.",
                "Saved builds are shared by all characters and stay when the editor is updated."),
    "mb_col_name": ("Название", "Name"),
    "mb_col_arch": ("Архетипы", "Archetypes"),
    "mb_col_have": ("Есть", "Owned"),
    "mb_have": ("%d из %d", "%d of %d"),
    "mb_on": ("надета", "worn"),
    "mb_none": ("Пока пусто: нажми «Сохранить текущую…»", "Nothing yet: press “Save what I wear…”"),
    "mb_keep": ("В мои сборки…", "Add to my builds…"),
    "mb_name": ("Название сборки:", "Name of the build:"),
    "mb_replace": ("Сборка «%s» уже есть. Заменить её?", "There is a build named “%s” already. Replace it?"),
    "mb_taken": ("Сборка «%s» уже есть, выбери другое название.", "There is a build named “%s” already, pick another name."),
    "mb_full": ("Сохранено уже %d сборок, удали лишние.", "There are %d builds already, delete some first."),
    "mb_saved": ("Сборка сохранена: %s", "Build saved: %s"),
    "mb_copied": ("Код сборки скопирован: %s", "Build code copied: %s"),
    "mb_no_write": ("Не удалось записать файл со сборками.\n%s", "The file with the builds could not be written.\n%s"),
    "mb_spread": ("Раздать и трейты", "Set the traits too"),
    "tip_mb_spread": ("Очки трейтов будут розданы как в сборке, остальные трейты сбросятся в 0. Лишних очков редактор не "
                      "потратит.",
                      "Trait points are spent as in the build, all other traits go back to 0. The editor never spends "
                      "more points than you have."),
    "mb_rename": ("Переименовать", "Rename"),
    "mb_copy": ("Скопировать код", "Copy code"),
    "mb_delete": ("Удалить", "Delete"),
    "mb_delete_ask": ("Удалить сборку «%s»? Предметы персонажа не затрагиваются.",
                      "Delete the build “%s”? The character's items are not touched."),
    "build_slot_arch1": ("Архетип 1", "Archetype 1"),
    "build_slot_arch2": ("Архетип 2", "Archetype 2"),
    "build_slot_skill1": ("Навык 1", "Skill 1"),
    "build_slot_skill2": ("Навык 2", "Skill 2"),
    "build_slot_long": ("Основное", "Long gun"),
    "build_slot_hand": ("Пистолет", "Handgun"),
    "build_slot_melee": ("Ближний бой", "Melee"),
    "build_slot_head": ("Голова", "Head"),
    "build_slot_body": ("Тело", "Body"),
    "build_slot_gloves": ("Руки", "Hands"),
    "build_slot_legs": ("Ноги", "Legs"),
    "build_slot_amulet": ("Амулет", "Amulet"),
    "build_slot_ring1": ("Кольцо 1", "Ring 1"),
    "build_slot_ring2": ("Кольцо 2", "Ring 2"),
    "build_slot_ring3": ("Кольцо 3", "Ring 3"),
    "build_slot_ring4": ("Кольцо 4", "Ring 4"),
    "build_slot_relic": ("Реликвия", "Relic"),
    "build_slot_trait": ("Трейт", "Trait"),
    # adding many items at once
    "add_selected_n": ("Добавить выбранные (%d)", "Add selected (%d)"),
    "cat_n_selected": ("Выбрано: %d, ещё нет у персонажа: %d. Добавятся одним изменением.",
                       "Selected: %d, not owned yet: %d. They are added as one change."),
    "col_n_selected": ("Выбрано: %d", "Selected: %d"),
    "col_n_addable": ("Можно добавить: %d", "Can be added: %d"),
    "col_all_btn": ("Добавить все недостающие (%d)…", "Add all missing (%d)…"),
    "many_confirm": ("Добавить персонажу (%d шт.)?", "Add to the character (%d)?"),
    "many_dlc": ("Из DLC: %d. Если этого DLC нет, такие предметы останутся заблокированными, пока его не купишь.",
                 "From DLCs: %d. Without that DLC these items stay locked until you buy it."),
    "many_arch": ("Пропущены трейты архетипов, которые ниже 10 уровня: %d. Игра убрала бы их при загрузке.",
                  "Skipped traits of archetypes below level 10: %d. The game would remove them on load."),
    "many_none": ("Всё выбранное у персонажа уже есть.", "The character already has everything selected."),
    "many_added": ("Добавлено предметов: %d", "Items added: %d"),
    "del_one_only": ("Удаляется по одному предмету — выбери одну строку.",
                     "Items are deleted one at a time: select a single row."),
    "ctype_weapon": ("Оружие", "Weapons"), "ctype_mod": ("Моды", "Mods"), "ctype_mutator": ("Мутаторы", "Mutators"),
    "ctype_ring": ("Кольца", "Rings"), "ctype_amulet": ("Амулеты", "Amulets"), "ctype_relic": ("Реликвии", "Relics"),
    "ctype_fragment": ("Фрагменты", "Fragments"), "ctype_armor": ("Броня", "Armor"), "ctype_trait": ("Трейты", "Traits"),
    "ctype_engram": ("Энграммы", "Engrams"),
    "col_only_missing": ("Только недостающее", "Only missing"),
    "col_only_roll": ("Есть в текущем ролле", "In the current roll"),
    "col_count": ("%d шт. · не хватает %d", "%d items · %d missing"),
    "col_view_tiles": ("Плитки", "Tiles"),
    "col_view_list": ("Список", "List"),
    "col_by_type": ("По типам", "By type"),
    "col_by_world": ("По мирам", "By world"),
    "col_in_roll": ("В текущем ролле", "In the current roll"),
    "col_pick": ("Выбери предмет", "Select an item"),
    "col_roll_hdr": ("Можно получить сейчас:", "Can be obtained now:"),
    "col_add_btn": ("Добавить в инвентарь", "Add to inventory"),
    "col_tp_btn": ("Телепорт к зоне…", "Teleport to the zone…"),
    "tp_view_table": ("Таблица", "Table"),
    "tp_view_map": ("Карта", "Map"),
    "map_legend": ("◆ камень мира   ● чекпоинт   △ переход   ◯ загрузка сейчас   ·   клик — выбрать, двойной клик — "
                   "телепорт, перетаскивание — двигать схему, колесо (+Shift) — прокрутка",
                   "◆ world stone   ● checkpoint   △ transition   ◯ loads into now   ·   click to select, double-click to "
                   "teleport, drag to move the map, wheel (+Shift) to scroll"),
    "tp_focus_none": ("⚠ В зоне «%s» нет доступного камня мира или чекпоинта — туда ведут только переходы "
                      "(галочка «Переходы между зонами»)",
                      "⚠ “%s” has no world stone or checkpoint to pick — only transitions lead there "
                      "(tick “Zone transitions”)"),
    "engram_label": ("Энграмма: %s", "Engram: %s"),
    "engram_hint": ("Энграмма открывает архетип: после сохранения выбери её в игре в списке энграмм "
                    "(меню архетипа). Искать предмет, из которого её делают, не нужно.",
                    "An engram unlocks the archetype: after saving, pick it in game from the engram list (archetype "
                    "menu). No need for the item it is normally made from."),
    "itype_weapon": ("Оружие", "Weapon"), "itype_mod": ("Мод", "Mod"), "itype_fragment": ("Фрагмент", "Fragment"),
    "itype_armorspecial": ("Броня", "Armor"), "itype_specialmod": ("Мод", "Mod"), "itype_prism": ("Призма", "Prism"),
    "itype_dream": ("Сон", "Dream"),
    "raw_source": ("Файл:", "File:"),
    # inventory: delete
    "level_prompt_special": ("Боссовое (особое) оружие — максимум +%d.\nНовый уровень:",
                             "Special (boss) weapon — max +%d.\nNew level:"),
    "level_prompt_max": ("Максимум +%d.\nНовый уровень:", "Max +%d.\nNew level:"),
    "remove_selected": ("Удалить из инвентаря…", "Remove from inventory…"),
    "not_owned": ("«%s» нет в инвентаре, удалять нечего.", "You do not have \u201c%s\u201d, nothing to remove."),
    "del_btn": ("Удалить…", "Delete…"),
    "del_confirm": ("Удалить «%s» из инвентаря?\n\nДо сохранения это можно вернуть кнопкой «Отменить», а потом добавить "
                    "предмет заново в «Инвентаре» (уже без уровня улучшения).",
                    "Remove “%s” from the inventory?\n\nUntil you save, Undo brings it back. Later you can add the item "
                    "again on the Inventory tab, without its upgrade level."),
    "del_back": ("Вернётся в инвентарь: %s", "Goes back to the inventory: %s"),
    "del_out_of": ("«%s» сейчас стоит в «%s», слот станет пустым.", "“%s” is in “%s” now, the slot becomes empty."),
    "del_change": ("Удалён: %s", "Deleted: %s"),
    "del_blocked": ("«%s» нельзя удалить:", "“%s” can't be deleted:"),
    "del_why_type": ("этот вид предметов (%s) редактор не удаляет: реликвии, фрагменты, предметы архетипов, валюты и "
                     "квестовые предметы связаны с другими данными",
                     "the editor doesn't delete this kind of item (%s): relics, fragments, archetype items, currencies "
                     "and quest items are linked to other data"),
    "del_why_equipped": ("он надет (слот %s). Сначала надень другой на вкладке Loadout",
                         "it is equipped (slot %s). Put on another one on the Loadout tab first"),
    "del_why_radial": ("он назначен в радиальном меню расходников — уберите его оттуда в игре",
                       "it is bound in the consumables radial menu — unbind it in the game first"),
    # quest items (world inventory)
    "qi_btn": ("Квестовые предметы…", "Quest items…"),
    "qi_title": ("Квестовые предметы", "Quest items"),
    "qi_note": ("Ключи, монеты и прочие квестовые предметы игра хранит не у персонажа, а в сейве мира (save_N.sav) — "
                "у каждого приключения свои. Дублировать можно только Crimson King Coin, остальные показаны для "
                "справки. Игра должна быть закрыта.",
                "Keys, coins and other quest items are stored in the world save (save_N.sav), per adventure — not "
                "in the character. Only Crimson King Coins can be duplicated; the rest is shown for reference. "
                "The game must be closed."),
    "qi_no_world": ("Сейв мира не загружен.", "No world save is loaded."),
    "qi_empty": ("Квестовых предметов нет", "No quest items"),
    "qi_pick": ("Выбери предмет в таблице", "Select an item in the table"),
    "qi_not_dup": ("«%s» дублировать нельзя: копии квестовых ключей и сюжетных предметов могут сломать квест.",
                   "“%s” can't be duplicated: copies of quest keys and story items could break the quest."),
    "qi_copies": ("Сколько копий добавить?", "How many copies to add?"),
    "qi_dup_btn": ("Дублировать…", "Duplicate…"),
    "qi_add_btn": ("Добавить Override Pin…", "Add Override Pin…"),
    "qi_add_confirm": ("Добавить «%s» в мир «%s»?\n\nЭкспериментально. Пин нужен на N'Erud: вставить в терминал "
                       "перед боем с Sha'Hala, скормить паутине Nightweaver в The Tormented Asylum или отдать Spark "
                       "в Ward 13. Если квест уже пройден другим путём, игра может его не принять.\n\n"
                       "(Мир берётся из выбранной строки, без выбора — активный.)",
                       "Add \"%s\" to the world \"%s\"?\n\nExperimental. The pin is used on N'Erud: in the terminal "
                       "before the Sha'Hala fight, fed to the Nightweaver's Web in The Tormented Asylum, or given to "
                       "Spark in Ward 13. If that quest was already finished another way, the game may not accept "
                       "it.\n\n(The world of the selected row is used, the active world if none is selected.)"),
    "qi_add_have": ("«%s» уже есть в мире «%s».", "\"%s\" is already in the world \"%s\"."),
    "qi_added": ("%s добавлен в мир «%s»", "%s added to the world \"%s\""),
    "qi_done": ("%s: +%d", "%s: +%d"),
    # unreadable / unknown save format (e.g. after a game update)
    "err_corrupt": ("Файл %s повреждён или ещё записывается игрой: не сошлась контрольная сумма.\n\n"
                    "Подожди пару секунд и нажми «Перезагрузить». Если повторяется — восстанови бэкап "
                    "через «Бэкапы…».",
                    "%s is damaged or the game is still writing it: the checksum does not match.\n\n"
                    "Wait a few seconds and press Reload. If it keeps happening, restore a backup via Backups…."),
    "err_format": ("Редактор не смог разобрать %s.\n\nСкорее всего, после обновления игры изменился формат "
                   "сохранений (версия формата: %s, сборка игры: %s; проверено на версии %s). Файл не изменён.\n\n"
                   "Сообщи об этом на GitHub (Issues) или на странице мода на Nexus Mods и приложи файл\n%s\n\n"
                   "Техническая причина: %s",
                   "The editor could not read %s.\n\nMost likely a game update changed the save format (format "
                   "version: %s, game build: %s; tested with version %s). The file was not changed.\n\n"
                   "Please report it on GitHub (Issues) or on the Nexus Mods page and attach\n%s\n\n"
                   "Technical reason: %s"),
    "ro_format": ("%s открыт только для просмотра.\n\nВ файле есть данные, которые редактор пока не умеет "
                  "записывать без потерь — скорее всего, после обновления игры (версия формата %s, сборка %s). "
                  "Смотреть и анализировать можно, сохранять — нет, файл не изменится.\n\n"
                  "Сообщи об этом на GitHub или Nexus Mods и приложи\n%s",
                  "%s is open read-only.\n\nIt contains data the editor cannot write back without loss yet — most "
                  "likely after a game update (format version %s, game build %s). You can view and analyze it, "
                  "but not save it; the file will not change.\n\nPlease report it on GitHub or Nexus Mods and "
                  "attach\n%s"),
    "ro_version": ("%s открыт только для просмотра.\n\nУ файла новая версия формата (%s, проверены: %s; сборка "
                   "игры %s) — скорее всего, после обновления игры. Редактор ещё не проверен на ней, и правка могла "
                   "бы попасть не в то поле. Смотреть и анализировать можно, сохранять — нет, файл не изменится.\n\n"
                   "Проверь обновление редактора или сообщи об этом на GitHub или Nexus Mods и приложи\n%s",
                   "%s is open read-only.\n\nThe file has a new format version (%s, tested: %s; game build %s), most "
                   "likely after a game update. The editor has not been tested with it yet, and an edit could end "
                   "up in the wrong field. You can view and analyze it, but not save it; the file will not "
                   "change.\n\nCheck for an editor update, or report it on GitHub or Nexus Mods and attach\n%s"),
    "ro_status": ("⚠ %s: только просмотр (формат не поддерживается полностью)",
                  "⚠ %s: read-only (format not fully supported)"),
    "ro_edit": ("%s открыт только для просмотра: его формат после обновления игры поддерживается не полностью, "
                "поэтому менять его редактор не даёт.",
                "%s is open read-only: its format (after a game update) is not fully supported, so the editor does "
                "not change it."),
    "err_ro_save": ("Сохранение отменено: %s открыт только для просмотра — его формат после обновления игры "
                    "поддерживается не полностью. Твой файл не тронут.",
                    "Not saved: %s is open read-only — its format (after a game update) is not fully supported. "
                    "Your file was not touched."),
    "err_verify": ("Сохранение отменено: проверка перед записью не прошла, и редактор не может гарантировать, что "
                   "запишет файл без потерь. Твой файл не тронут.\n\nСообщи об этом на GitHub или Nexus Mods и "
                   "приложи\n%s\n\nТехническая причина: %s",
                   "Not saved: the check before writing failed, so the editor cannot guarantee the file would be "
                   "written without loss. Your file was not touched.\n\nPlease report it on GitHub or Nexus Mods "
                   "and attach\n%s\n\nTechnical reason: %s"),
    "world_read_fail": ("⚠ Не удалось прочитать %s — телепорт и анализ мира недоступны. Подробности: %s",
                        "⚠ Could not read %s — teleport and world analysis are unavailable. Details: %s"),
    "dlc_confirm": ("«%s» — предмет из %s.\n\nЕсли этого DLC у тебя нет, предмет появится в инвентаре, но останется "
                    "заблокированным, пока DLC не куплено: так игра обращается с DLC-предметами, полученными в "
                    "кооперативе, так что сейв это ломать не должно (без DLC не проверялось).\n\nДобавить? "
                    "(Больше в этой сессии не спрошу.)",
                    "“%s” comes from %s.\n\nIf you don't own that DLC, the item will be in your inventory but stays "
                    "locked until you buy it — that is how the game treats DLC items received in co-op, so it should "
                    "not break the save (not tested without the DLC).\n\nAdd it? (Asked once per session.)"),
    # about
    # settings
    "set_title": ("Настройки", "Settings"),
    "set_head": ("НАСТРОЙКИ", "SETTINGS"),
    "set_theme": ("Тема:", "Theme:"),
    "theme_winter": ("Зимняя", "Winter"),
    "theme_dark": ("Тёмная", "Dark"),
    "theme_light": ("Светлая", "Light"),
    "about_version": ("Версия %s", "Version %s"),
    "about_tagline": ("Неофициальный редактор сохранений Remnant 2", "Unofficial save editor for Remnant 2"),
    "about_author": ("АВТОР И ЛИЦЕНЗИЯ", "AUTHOR & LICENSE"),
    "about_credits": ("ИСПОЛЬЗУЕТ", "BUILT ON"),
    "about_files": ("ФАЙЛЫ", "FILES"),
    "about_settings": ("Настройки: %s", "Settings: %s"),
    "about_log": ("Лог ошибок: %s", "Error log: %s"),
    "upd_check_box": ("Проверять обновления при запуске (раз в сутки, запрос к GitHub)",
                      "Check for updates at startup (once a day, one request to GitHub)"),
    "upd_check_now": ("Проверить сейчас", "Check now"),
    "upd_available": ("Вышла новая версия %s (у тебя %s).\nОткрыть страницу загрузки?",
                      "Version %s is available (you have %s).\nOpen the download page?"),
    "upd_title": ("Обновление", "Update"),
    "upd_head": ("Вышла версия %s", "Version %s is out"),
    "upd_have": ("У тебя %s", "You have %s"),
    "upd_changes": ("ЧТО ИЗМЕНИЛОСЬ (ИЗ ЗАМЕТОК РЕЛИЗА)", "WHAT CHANGED (FROM THE RELEASE NOTES)"),
    "upd_open": ("Открыть страницу загрузки", "Open the download page"),
    "upd_later": ("Позже", "Later"),
    "upd_skip": ("Пропустить эту версию", "Skip this version"),
    "upd_note": ("Редактор ничего не скачивает сам: кнопка открывает страницу релиза на GitHub. «Позже» — напомню "
                 "завтра, «Пропустить» — не напоминать об этой версии.",
                 "The editor never downloads anything itself: the button opens the release page on GitHub. "
                 "“Later” reminds you tomorrow, “Skip” stops asking about this version."),
    "upd_install": ("Обновить сейчас", "Update now"),
    "upd_page": ("Страница релиза", "Release page"),
    "upd_note_install": ("«Обновить сейчас» скачает новую версию с GitHub, проверит контрольную сумму, заменит файлы "
                         "редактора и перезапустит его. Сейвы, бэкапы и настройки не затрагиваются. «Позже» — напомню "
                         "завтра, «Пропустить» — не напоминать об этой версии.",
                         "“Update now” downloads the new version from GitHub, checks its checksum, replaces the "
                         "editor's files and restarts it. Saves, backups and settings are not touched. “Later” "
                         "reminds you tomorrow, “Skip” stops asking about this version."),
    "upd_loading": ("Скачиваю…", "Downloading…"),
    "upd_loaded": ("Скачано %.1f из %.1f МБ", "Downloaded %.1f of %.1f MB"),
    "upd_swapping": ("Заменяю файлы, редактор сейчас перезапустится…", "Replacing the files, the editor is about to restart…"),
    "upd_cancelled": ("Обновление отменено", "Update cancelled"),
    "upd_install_failed": ("Обновиться не удалось: %s.\nРедактор остался прежним и работает как раньше.\n\n%s\n\n"
                           "Открыть страницу загрузки?",
                           "The update failed: %s.\nThe editor was left as it was and keeps working.\n\n%s\n\n"
                           "Open the download page?"),
    "upd_broken": ("Обновление прервалось: %s, и вернуть прежние файлы не удалось. Скачай архив со страницы релиза и "
                   "распакуй его заново. Сейвы и настройки целы.\n\n%s\n\nОткрыть страницу загрузки?",
                   "The update broke off: %s, and the old files could not be put back. Download the archive from the "
                   "release page and extract it again. Saves and settings are fine.\n\n%s\n\nOpen the download page?"),
    "upd_err_broken": ("не получилось заменить файлы", "the files could not be replaced"),
    "upd_err_network": ("нет связи с GitHub", "no connection to GitHub"),
    "upd_err_asset": ("в релизе нет подходящего архива", "the release has no suitable archive"),
    "upd_err_hash": ("скачанный файл не прошёл проверку", "the downloaded file did not pass the check"),
    "upd_err_archive": ("не получилось распаковать архив", "the archive could not be unpacked"),
    "upd_err_swap": ("не получилось заменить файлы", "the files could not be replaced"),
    "upd_uptodate": ("У тебя последняя версия (%s).", "You have the latest version (%s)."),
    "upd_failed": ("Не удалось проверить обновления (нет сети или GitHub недоступен).\n%s",
                   "Could not check for updates (no network, or GitHub is unreachable).\n%s"),
    "about_open_log": ("Открыть папку с логом", "Open log folder"),
    "anim_box": ("Анимации (заставка при запуске, переходы между вкладками, отклик на клики)",
                 "Animations (startup splash, tab transitions, answers to clicks)"),
    "sp_ui": ("Готовлю интерфейс…", "Preparing the interface…"),
    "sp_db": ("Загружаю базу предметов…", "Loading the item database…"),
    "sp_save": ("Читаю профиль…", "Reading the profile…"),
    "sp_world": ("Читаю сейв мира…", "Reading the world save…"),
    "sp_ready": ("Готово", "Ready"),
    "wn_title": ("Что нового в %s", "What's new in %s"),
    "wn_head": ("Что нового", "What's new"),
    "wn_section": ("В ЭТОЙ ВЕРСИИ", "IN THIS VERSION"),
    "wn_full": ("Полный список изменений", "Full changelog"),
    "wn_btn": ("Что нового", "What's new"),
    "wn_none": ("Для версии %s заметок нет.", "No notes for version %s."),
    "game_banner": ("⚠ Remnant 2 запущена. Закрой игру полностью: пока она открыта, редактор не сохранит файл, "
                    "а игра может перезаписать твои изменения.",
                    "⚠ Remnant 2 is running. Close the game completely: while it is open the editor will not save, "
                    "and the game may overwrite your changes."),
    "about_disclaimer": ("Remnant и Remnant II — товарные знаки их владельцев. Проект не связан с Gunfire Games и "
                         "Gearbox Publishing и не содержит файлов игры.",
                         "Remnant and Remnant II are trademarks of their respective owners. This project is not "
                         "affiliated with Gunfire Games or Gearbox Publishing and contains no game assets."),
    # dialogs / messages
    "open_title": ("Открыть сохранение", "Open save"),
    "all_files": ("Все файлы", "All files"),
    "read_fail": ("Не удалось прочитать файл:\n%s\n\n%s", "Could not read the file:\n%s\n\n%s"),
    "loaded": ("Загружено: %s (%d объектов)", "Loaded: %s (%d objects)"),
    "unsaved": ("не сохранено", "not saved"),
    "pick_arch": ("Выбери архетип в таблице", "Select an archetype in the table"),
    "arch_xp_title": ("XP архетипа", "Archetype XP"),
    "arch_xp_prompt": ("%s: новое значение XP\n%d = 10 уровень", "%s: new XP value\n%d = level 10"),
    "new_qty": ("Новое количество", "New quantity"),
    "none": ("нет", "none"),
    "no_instance": ("У предмета нет данных экземпляра", "This item has no instance data"),
    "not_stackable": ("%s — не складываемый предмет (%s). Количество тут скорее всего бессмысленно.\n"
                      "Всё равно изменить?",
                      "%s is not a stackable item (%s). A quantity probably means nothing here.\n"
                      "Change it anyway?"),
    "not_levelable": ("%s не улучшается (тип %s)", "%s cannot be upgraded (type %s)"),
    "level_prompt": ("Уровень улучшения\nОбычное оружие: макс. +20, босс-оружие: +10, мутаторы: 10.\n"
                     "Значение выше максимума игра может обрезать или повести себя странно.",
                     "Upgrade level\nRegular weapons: max +20, boss weapons: +10, mutators: 10.\n"
                     "Above the maximum the game may clamp it or behave oddly."),
    "trait_prompt": ("Уровень трейта", "Trait level"),
    "qty_int": ("Количество — целое число ≥ 1", "Quantity must be a whole number ≥ 1"),
    "add_set": ("Добавить весь сет…", "Add whole set…"),
    "set_pick_armor": ("Выбери любую часть брони из сета", "Select any armor piece of the set"),
    "set_single": ("«%s» не входит в сет из нескольких частей, добавь её кнопкой «Добавить».",
                   "\u201c%s\u201d is not part of a multi-piece set, use the normal Add button."),
    "set_all_owned": ("Весь сет «%s» у тебя уже есть.", "You already have the whole set (\u201c%s\u201d)."),
    "set_confirm": ("Добавить в инвентарь недостающие части сета (%d шт.)?\n\n%s",
                    "Add the missing pieces of this set (%d)?\n\n%s"),
    "set_added": ("Добавлен сет: %s", "Added set pieces: %s"),
    "added": ("Добавлено: %s", "Added: %s"),
    "not_editable": ("Тип %s здесь не редактируется", "Type %s can't be edited here"),
    "no_changes": ("Изменений нет. Всё равно перезаписать файл?", "No changes. Overwrite the file anyway?"),
    "game_running": ("Remnant 2 запущен. Полностью закрой игру и попробуй снова.\n"
                     "Иначе игра перезапишет файл своими данными.",
                     "Remnant 2 is running. Close the game completely and try again.\n"
                     "Otherwise the game will overwrite the file with its own data."),
    "not_saved": ("Не сохранено:\n%s", "Not saved:\n%s"),
    "partial_saved": ("Записано: %s (бэкап: %s).\nОстальные файлы не записаны — их правки остались в списке "
                      "изменений, можно попробовать сохранить ещё раз.",
                      "Written: %s (backup: %s).\nThe other files were not written — their edits are still in the "
                      "change list, you can try saving again."),
    "partial_status": ("⚠ Записано только: %s — остальные правки не сохранены",
                       "⚠ Only %s was written — the other edits are not saved"),
    "saved_status": ("Сохранено. Бэкап: %s", "Saved. Backup: %s"),
    "saved_msg": ("Сохранено.\nБэкап оригинала:\n%s", "Saved.\nBackup of the original:\n%s"),
    "discard": ("Есть несохранённые изменения. Отбросить их?", "You have unsaved changes. Discard them?"),
    # theme dialogs
    "yes": ("Да", "Yes"),
    "no": ("Нет", "No"),
    "cancel": ("Отмена", "Cancel"),
    "need_int": ("Нужно целое число", "A whole number is required"),
    "need_num": ("Нужно число", "A number is required"),
    "range": ("Допустимо: %s … %s", "Allowed: %s … %s"),
    # new polish & UX strings
    "copy_btn": ("Копировать", "Copy"),
    "redo": ("Вернуть", "Redo"),
    "tip_redo": ("Повторить отменённое изменение (Ctrl+Y / Ctrl+Shift+Z)",
                 "Redo the last undone change (Ctrl+Y / Ctrl+Shift+Z)"),
    "nothing_to_redo": ("Нечего повторять", "Nothing to redo"),
    "merged_changes": ("Первые изменения одним шагом: %d", "The first %d changes as one step"),
    "redone": ("Возвращено: %s", "Redone: %s"),
    "discard_3way": ("Есть несохранённые изменения (%d). Сохранить перед продолжением?",
                     "You have %d unsaved change(s). Save before continuing?"),
    "discard_btn": ("Не сохранять", "Don't save"),
    "empty_title": ("Сохранение не открыто", "No save file open"),
    "empty_hint": ("Автоматически найти profile.sav не удалось.\n"
                   "Нажми «Открыть…» (Ctrl+O) и выбери profile.sav или save_0.sav в папке сохранений Remnant 2.",
                   "Could not find profile.sav automatically.\n"
                   "Click \u201cOpen…\u201d (Ctrl+O) and choose profile.sav or save_0.sav from your Remnant 2 save folder."),
    "empty_status": ("Файл не открыт — нажми «Открыть…» или Ctrl+O", "No file open — click Open… or press Ctrl+O"),
    "cat_CraftingMaterial": ("Материалы крафта", "Crafting materials"),
    "max_all_arch": ("Все на 10", "Max all (10)"),
    "max_all_arch_none": ("Все архетипы уже на максимальном 10 уровне.", "All archetypes are already at level 10."),
    "max_all_arch_confirm": ("Повысить XP до 10 уровня у %d архетипов?\n\nСам уровень поднимет игра, когда ты наденешь архетип и "
                             "убьёшь любого врага. У ненадетых он останется прежним.",
                             "Set XP to level 10 for %d archetypes?\n\nThe game raises the level itself once you wear the "
                             "archetype and kill any enemy. Until then it stays as it is."),
    "max_all_arch_done": ("Максимум XP для %d архетипов", "Maxed XP for %d archetypes"),
    "tr_hide_sys": ("Скрыть архетипы и перки", "Hide archetypes & perks"),
    "tr_sec_core": ("Базовые", "Base"),
    "tr_sec_own": ("Открытые", "Unlocked"),
    "tr_sec_missing": ("Ещё не открыты", "Not unlocked yet"),
    "tr_sec_fixed": ("Архетипы: ими управляет игра, очки не тратят", "Archetypes: managed by the game, cost no points"),
    "tr_unlock": ("Открыть", "Unlock"),
    "tr_unlock_menu": ("Открыть трейт…", "Unlock this trait…"),
    "tr_to_zero": ("Сбросить до 0", "Reset to 0"),
    "tr_full": ("%s: уровень уже максимальный", "%s is at its maximum already"),
    "tr_capped": ("%s: своих очков помещается %d, ещё %d даёт %s",
                  "%s: room for %d points of your own, %d more come from %s"),
    "tr_by_arch": ("%s: пока надет этот архетип (%s), уровень даёт он сам, свои очки сюда не вкладываются",
                   "%s: while its archetype (%s) is worn, the archetype sets the level; own points do not go in"),
    "tr_no_points": ("Свободных очков трейтов нет: сначала убери их у другого трейта",
                     "No free trait points: take some from another trait first"),
    "tr_points_enough": ("%s: свободных очков хватило только до уровня %d — не сохранено",
                         "%s: the free points were enough for level %d only — not saved"),
    "tr_points_btn": ("Очки трейтов…", "Trait points…"),
    "tip_tr_points": ("Сколько всего очков трейтов у персонажа. Можно больше, чем даёт игра.",
                      "How many trait points the character has in total. It can be more than the game gives."),
    "tr_points_prompt": ("Сколько всего очков трейтов у персонажа. Сама игра даёт не больше %d.",
                         "How many trait points the character has in total. The game itself gives %d at most."),
    "tr_points_spent": ("Уже потрачено: %d. Чтобы поставить меньше, сначала убери лишние очки или нажми «Сбросить все».",
                        "Already spent: %d. To go lower, take points back first or use “Reset all”."),
    "tr_points_confirm": ("Поставить %d очков трейтов? Это больше предела игры (%d).\n\nВ нашей проверке игра это приняла, "
                          "но за долгое время не проверено: трейты могут сброситься. Не играй так в кооперативе с другими.",
                          "Set %d trait points? That is above the game's limit (%d).\n\nThe game accepted it in our test, "
                          "but not over a long time: your traits may get reset. Please don't play co-op with others like this."),
    "tr_points_done": ("Очки трейтов: %d → %d", "Trait points: %d → %d"),
    "tr_points_unknown": ("В этом сейве число очков трейтов не найдено.", "No trait points were found in this save."),
    "tr_respec_btn": ("Сбросить все", "Reset all"),
    "tr_respec_none": ("Нет распределённых очков трейтов для сброса.", "No spent trait points to reset."),
    "tr_respec_confirm": ("Сбросить в 0 уровень у %d трейтов (вернётся %d очков)?",
                          "Reset %d traits to level 0 (refunding %d points)?"),
    "tr_respec_done": ("Сброс трейтов (-%d очков)", "Trait respec (-%d points)"),
    "tr_sys_confirm": ("«%s» — системная запись (архетип или перк), которой управляет игра.\n"
                       "Изменение может быть перезаписано или сломать персонажа. Всё равно изменить?",
                       "\u201c%s\u201d is managed by the game (archetype or perk).\n"
                       "Editing it may be overwritten or break the character. Change anyway?"),
    "lo_more_traits": ("… ещё +%d", "… +%d more"),
    "inv_reset_cat": ("Показать все категории", "Show all categories"),
    "del_many_none": ("Ни один из выбранных предметов (%d) нельзя безопасно удалить.",
                      "None of the %d selected items can be safely deleted."),
    "del_many_confirm": ("Удалить выбранные предметы (%d шт.) из инвентаря?",
                         "Delete %d selected items from the inventory?"),
    "del_many_skipped": ("Пропущено защищённых/надетых предметов: %d", "Skipped protected/equipped items: %d"),
    "del_many_change": ("Удалено предметов: %d", "Deleted %d items"),
    "manual_confirm": ("Добавить предмет вручную по пути?\n\n%s\n\nНеверный путь может создать пустышку или вызвать вылет.",
                       "Add item manually by blueprint path?\n\n%s\n\nA wrong path can create a dummy item or crash the game."),
    "col_diamond_hint": ("✓ — есть у персонажа   ·   ◆ — можно выбить в текущем ролле мира   ·   ★ — в списке «Хочу»   ·   клик по кольцу сбрасывает фильтр",
                         "✓ — owned   ·   ◆ — available in the current world roll   ·   ★ — on your wish list   ·   click the ring to clear filter"),
    "tp_already_here": ("Точка уже выбрана как текущий спавн", "This point is already the current spawn point"),
    "bm_reset_confirm": ("Сбросить шанс Кровавой луны до 5%?", "Reset Blood Moon chance back to 5%?"),
    "map_center": ("В центр", "Center"),
    "an_expand_all": ("Развернуть все", "Expand all"),
    "an_collapse_all": ("Свернуть все", "Collapse all"),
    "an_no_profile": ("без profile.sav статус владения неизвестен", "without profile.sav ownership is unknown"),
    "an_pick_row": ("Выбери строку в таблице анализа", "Select a row in the analysis table"),
    "an_error": ("Ошибка анализа мира (подробности в editor.log)", "World analysis failed (see editor.log)"),
    "raw_only_edit": ("Только редактируемые", "Editable only"),
    "tip_raw_edit": ("Изменить выбранное сырое поле сейва (только для продвинутых пользователей)",
                     "Edit the selected raw save property (advanced users only)"),
    "raw_confirm": ("Изменить сырое поле сейва?\n\n%s\n%s → %s",
                    "Modify raw save property?\n\n%s\n%s → %s"),
    "raw_bool_confirm": ("Переключить булево поле?\n\n%s\n%s → %s",
                         "Toggle boolean property?\n\n%s\n%s → %s"),
}


def lang_file(kind=""):
    """The texts of the current language ("" or ".names" for the item names), {} for English and Russian."""
    if _lang in ("en", "ru"):
        return {}
    name = _lang + kind + ".json"
    if name not in _files:
        try:
            with open(os.path.join(LANG_DIR, name), encoding="utf-8") as f:
                _files[name] = json.load(f)
        except (OSError, ValueError):
            _files[name] = {}
    return _files[name]


def t(key, *args):
    pair = S.get(key)
    if pair is None:
        return key
    s = pair[0] if _lang == "ru" else lang_file().get("ui", {}).get(key) or pair[1]
    return s % args if args else s


def get_lang():
    return _lang


def set_lang(lang, persist=True):
    global _lang
    if lang not in LANGS:
        return
    _lang = lang
    if persist:
        from . import settings
        settings.set("language", lang)


def load_lang():
    from . import settings
    set_lang(settings.get("language") or "en", persist=False)
    return _lang
