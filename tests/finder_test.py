"""The search across the editor: python tests/finder_test.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from r2save import finder  # noqa: E402
from r2save.finder import Found, search  # noqa: E402

THINGS = [Found(finder.ITEM, "Кольцо Чёрной кошки", ["Black Cat Band"], 1),
          Found(finder.ITEM, "Cat", ["Cat"], 2),
          Found(finder.GOAL, "Pet the cat", ["Pet the cat", "", "Black Cat Band"], 3),
          Found(finder.ITEM, "Nimue\u2019s Ribbon", ["Nimue\u2019s Ribbon"], 4),
          Found(finder.PLACE, "Concatenation", ["Concatenation"], 5)]


def refs(q):
    return [f.ref for f in search(THINGS, q)]


assert refs("") == refs("   ") == [] and refs("zzz") == []
assert refs("cat")[0] == 2 and refs("CAT")[-1] == 5          # the whole name first, inside a word last
assert refs("черной")[0] == 1                                # ё and е are the same
assert refs("nimue's") == [4]                                # so are the apostrophes
assert refs("band cat") == [1, 3]                            # words in any order; a mention comes after a name
print("finder OK")
