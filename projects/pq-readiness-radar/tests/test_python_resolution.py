"""Positive and negative lexical-resolution regressions, not a universal precision score."""
import unittest
from pqradar import scan_source


class PythonResolutionTests(unittest.TestCase):
    def lines(self, source):
        return [x.line for x in scan_source(source, 'sample.py')]

    def test_function_parameter_shadows_module_import(self):
        self.assertEqual(self.lines('import hashlib\ndef f(hashlib):\n return hashlib.sha256(x)\nhashlib.sha256(x)'), [4])

    def test_local_assignment_shadows_whole_function(self):
        self.assertEqual(self.lines('import hashlib\ndef f():\n hashlib.sha256(x)\n hashlib = other'), [])

    def test_reassignment_suppresses_ambiguous_module_name(self):
        self.assertEqual(self.lines('import hashlib\nhashlib.sha256(x)\nhashlib = other\nhashlib.sha256(x)'), [])

    def test_nested_import_does_not_leak(self):
        self.assertEqual(self.lines('def f():\n import hashlib\n hashlib.sha256(x)\nhashlib.sha256(x)'), [3])

    def test_sibling_import_does_not_leak(self):
        self.assertEqual(self.lines('def f():\n import hashlib\ndef g():\n hashlib.sha256(x)'), [])

    def test_stable_global_import_resolves_in_function(self):
        self.assertEqual(self.lines('import hashlib as h\ndef f():\n return h.sha256(x)'), [3])

    def test_import_after_direct_call_is_unresolved(self):
        self.assertEqual(self.lines('hashlib.sha256(x)\nimport hashlib'), [])

    def test_same_line_call_before_import_is_unresolved(self):
        self.assertEqual(self.lines('hashlib.sha256(x); import hashlib'), [])

    def test_same_line_import_before_call_resolves(self):
        self.assertEqual(self.lines('import hashlib; hashlib.sha256(x)'), [1])

    def test_stable_closure_import_resolves(self):
        self.assertEqual(self.lines('def f():\n import hashlib\n def g():\n  return hashlib.sha256(x)'), [4])

    def test_closure_reassignment_is_ambiguous(self):
        self.assertEqual(self.lines('def f():\n import hashlib\n def g():\n  return hashlib.sha256(x)\n hashlib = other'), [])

    def test_class_body_import_does_not_bind_method(self):
        self.assertEqual(self.lines('class C:\n import hashlib\n x = hashlib.sha256(b"x")\n def f(self):\n  return hashlib.sha256(x)'), [3])

    def test_method_skips_class_shadow_for_global_import(self):
        self.assertEqual(self.lines('import hashlib\nclass C:\n hashlib = other\n def f(self):\n  return hashlib.sha256(x)'), [5])

    def test_immediate_class_body_cannot_use_later_import(self):
        self.assertEqual(self.lines('class C:\n x = hashlib.sha256(b"x")\nimport hashlib'), [])

    def test_lambda_parameter_is_local(self):
        self.assertEqual(self.lines('import hashlib\nf = lambda hashlib: hashlib.sha256(x)\ng = lambda: hashlib.sha256(x)'), [3])

    def test_comprehension_target_is_local(self):
        self.assertEqual(self.lines('import hashlib\ny = [hashlib.sha256(x) for hashlib in items]\nhashlib.sha256(x)'), [3])

    def test_comprehension_first_iterable_uses_outer_scope(self):
        self.assertEqual(self.lines('import hashlib\ny = [x for hashlib in hashlib.sha256(x)]'), [2])

    def test_conditional_import_suppressed(self):
        self.assertEqual(self.lines('if enabled:\n import hashlib\nhashlib.sha256(x)'), [])

    def test_exception_alias_shadows_import(self):
        self.assertEqual(self.lines('import hashlib\ntry:\n pass\nexcept Exception as hashlib:\n hashlib.sha256(x)'), [])

    def test_delete_suppresses_alias(self):
        self.assertEqual(self.lines('import hashlib\ndel hashlib\nhashlib.sha256(x)'), [])

    def test_attribute_monkey_patch_suppresses_root(self):
        self.assertEqual(self.lines('import hashlib\nhashlib.sha256 = fake\nhashlib.sha256(x)'), [])

    def test_global_rebinding_in_another_function_suppresses_alias(self):
        self.assertEqual(self.lines('import hashlib\ndef reset():\n global hashlib\n hashlib = fake\ndef f():\n hashlib.sha256(x)'), [])

    def test_star_import_is_ambiguous(self):
        self.assertEqual(self.lines('import hashlib\nfrom unknown import *\nhashlib.sha256(x)'), [])

    def test_loop_target_suppresses_binding(self):
        self.assertEqual(self.lines('import hashlib\nfor hashlib in items:\n hashlib.sha256(x)'), [])

    def test_named_expression_inside_comprehension_taints_outer_binding(self):
        self.assertEqual(self.lines('import hashlib\ny = [(hashlib := x) for x in items]\nhashlib.sha256(x)'), [])

    def test_match_capture_suppresses_binding(self):
        self.assertEqual(self.lines('import hashlib\nmatch obj:\n case {"value": hashlib}:\n  hashlib.sha256(x)'), [])

    def test_default_argument_call_uses_defining_scope(self):
        self.assertEqual(self.lines('import hashlib\ndef f(hashlib=hashlib.sha256(x)):\n hashlib.sha256(x)'), [2])

    def test_async_local_import_and_alias(self):
        self.assertEqual(self.lines('async def f():\n from hashlib import sha256 as digest\n return digest(x)'), [3])
