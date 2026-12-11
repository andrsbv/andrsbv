from pathlib import Path
import tempfile
import unittest

from scripts.build_demos import source_demo


class DemoGenerationTests(unittest.TestCase):
    def test_build_caches_and_untracked_files_do_not_change_published_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture=Path(directory)
            for name in ('pq_candidate.py', 'service.py', 'session.ts'):
                (fixture/name).write_text('# synthetic\n' if name.endswith('.py') else '// synthetic\n')
            expected=source_demo(fixture)
            (fixture/'__pycache__').mkdir()
            (fixture/'__pycache__'/'cache.pyc').write_bytes(b'not source')
            (fixture/'editor-note.py').write_text('this is not valid Python!')
            self.assertEqual(source_demo(fixture),expected)
            self.assertEqual(expected['coverage']['scanned_files'],3)

    def test_missing_declared_fixture_does_not_silently_reduce_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                source_demo(Path(directory))
