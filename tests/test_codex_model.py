"""生图模型闸门：不是 gpt-6-luna 就备份并改回，只动顶层 model 一行（2026-12-02 用户授权）。"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import codex_model as cm

SRC = '''model = "gpt-6.2-sol"
model_reasoning_effort = "medium"

# 注释要保留
[features]
js_repl = false

[model_providers.custom]
model = "should-not-be-touched"
'''


class CodexModelGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self._old = os.environ.get('CODEX_HOME')
        os.environ['CODEX_HOME'] = str(self.home)
        self.cfg = self.home / 'config.toml'

    def tearDown(self):
        if self._old is None:
            os.environ.pop('CODEX_HOME', None)
        else:
            os.environ['CODEX_HOME'] = self._old
        self.tmp.cleanup()

    def test_reads_top_level_only(self):
        self.cfg.write_text(SRC, encoding='utf-8')
        self.assertEqual(cm.read_default_model(), 'gpt-6.2-sol')

    def test_fixes_non_luna_and_keeps_other_lines(self):
        self.cfg.write_bytes(b'\xef\xbb\xbf' + SRC.encode('utf-8'))
        info = cm.ensure_default_model()
        self.assertEqual(info['action'], 'fixed')
        self.assertEqual(info['before'], 'gpt-6.2-sol')
        self.assertEqual(info['after'], 'gpt-6-luna')
        text = self.cfg.read_text(encoding='utf-8-sig')
        self.assertTrue(text.startswith('model = "gpt-6-luna"'))
        self.assertIn('model_reasoning_effort = "medium"', text)
        self.assertIn('# 注释要保留', text)
        self.assertIn('[model_providers.custom]\nmodel = "should-not-be-touched"', text)
        self.assertTrue(self.cfg.read_bytes().startswith(b'\xef\xbb\xbf'), 'BOM 必须保留')

    def test_backup_holds_original_bytes(self):
        self.cfg.write_text(SRC, encoding='utf-8')
        info = cm.ensure_default_model()
        backups = list(self.home.glob('config.toml.bak-*-before-luna*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding='utf-8'), SRC)
        self.assertEqual(info['backup'], str(backups[0]))

    def test_luna_is_left_untouched(self):
        text = 'model = "gpt-6-luna"\nmodel_reasoning_effort = "low"\n'
        self.cfg.write_text(text, encoding='utf-8')
        info = cm.ensure_default_model()
        self.assertEqual(info['action'], 'ok')
        self.assertEqual(self.cfg.read_text(encoding='utf-8'), text)

    def test_no_fix_refuses_instead_of_editing(self):
        self.cfg.write_text(SRC, encoding='utf-8')
        with self.assertRaises(cm.ModelGateError):
            cm.ensure_default_model(apply=False)
        self.assertEqual(cm.read_default_model(), 'gpt-6.2-sol')

    def test_missing_model_line_is_inserted(self):
        self.cfg.write_text('model_reasoning_effort = "low"\n[tui]\nx = 1\n', encoding='utf-8')
        info = cm.ensure_default_model()
        self.assertEqual(info['action'], 'fixed')
        self.assertEqual(cm.read_default_model(), 'gpt-6-luna')

    def test_missing_file_is_an_error_not_a_new_config(self):
        with self.assertRaises(cm.ModelGateError):
            cm.ensure_default_model()
        self.assertFalse(self.cfg.exists(), '不得凭空创建 config.toml')


if __name__ == '__main__':
    unittest.main()
