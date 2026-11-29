"""SPEC.md 3.1의 규칙: src/ 안에서 dict, set, 내장 hash() 를 쓰지 않는다.

grep "dict\\|set(\\|hash(" 은 {} 나 {"a", "b"} 같은 리터럴을 못 잡는다.
그래서 파이썬 문법 트리(ast)로 검사한다.
"""

import ast
import os
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
FORBIDDEN_CALLS = ("dict", "set", "frozenset", "hash")


def violations(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    found = []
    for node in ast.walk(tree):
        what = None
        if isinstance(node, (ast.Dict, ast.DictComp)):
            what = "dict 리터럴/컴프리헨션"
        elif isinstance(node, (ast.Set, ast.SetComp)):
            what = "set 리터럴/컴프리헨션"
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in FORBIDDEN_CALLS:
            what = "%s() 호출" % node.func.id
        if what:
            found.append("%s:%d %s" % (os.path.basename(path), node.lineno, what))
    return found


class TestNoBuiltinHashing(unittest.TestCase):
    def test_src_has_no_dict_set_or_hash(self):
        found = []
        for name in sorted(os.listdir(SRC)):
            if name.endswith(".py"):
                found.extend(violations(os.path.join(SRC, name)))
        self.assertEqual(found, [], "규칙 위반:\n" + "\n".join(found))

    def test_checker_catches_literals(self):
        # 검사기 자체가 리터럴을 잡는지 확인
        tree_src = 'a = {}\nb = {"http", "https"}\nc = hash("x")\n'
        tmp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_rules_probe.py")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(tree_src)
        try:
            self.assertEqual(len(violations(tmp)), 3)
        finally:
            os.remove(tmp)


if __name__ == "__main__":
    unittest.main()
