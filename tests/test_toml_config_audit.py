import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from toml_config_audit import audit_bytes, audit_file

ROOT = Path(__file__).resolve().parents[1]

class TomlAuditTests(unittest.TestCase):
    def test_valid_tables_arrays_datetime_and_unicode(self):
        data = b'title = "\xe9\x9b\xaa"\ndate = 1979-05-27T07:32:00Z\n[owner]\nname = "Ada"\n[servers.alpha]\nroles = ["web", "db"]\n'
        self.assertTrue(audit_bytes(data).valid)

    def test_duplicate_key_classified_without_raw_message(self):
        r = audit_bytes(b'credential = "TOP-SECRET"\ncredential = "OTHER"\n')
        self.assertEqual(r.issues[0].code, 'duplicate_declaration')
        output = json.dumps(r.__dict__, default=lambda x: x.__dict__)
        self.assertNotIn('TOP-SECRET', output)

    def test_duplicate_table_detected(self):
        self.assertEqual(audit_bytes(b'[app]\nx=1\n[app]\ny=2').issues[0].code, 'duplicate_declaration')

    def test_invalid_syntax_position_is_reported_when_available(self):
        r = audit_bytes(b'broken = [1, 2\n')
        self.assertEqual(r.issues[0].code, 'invalid_toml')
        self.assertTrue(r.issues[0].line is None or r.issues[0].line >= 1)

    def test_utf8_bom_accepted(self):
        self.assertTrue(audit_bytes(b'\xef\xbb\xbfx = 1').valid)

    def test_invalid_utf8_sanitized(self):
        r = audit_bytes(b'token = \xff')
        self.assertEqual(r.issues[0].code, 'invalid_utf8')

    def test_excessively_nested_input_returns_sanitized_parser_limit(self):
        data = b'private_value = ' + b'[' * 2000 + b'0' + b']' * 2000
        r = audit_bytes(data)
        self.assertFalse(r.valid)
        self.assertEqual(r.issues[0].code, 'parser_limit')
        self.assertIsNone(r.issues[0].line)
        self.assertIsNone(r.issues[0].column)

        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'deep.toml'
            p.write_bytes(data)
            result = subprocess.run(
                [sys.executable, str(ROOT / 'toml_config_audit.py'), str(p)],
                capture_output=True, text=True, errors='replace'
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)['issues'][0]['code'], 'parser_limit')
            self.assertNotIn('RecursionError', result.stderr)
            self.assertNotIn('Traceback', result.stderr)
            self.assertNotIn('private_value', result.stdout)

    def test_file_read_only(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'config.toml'; data = b'x = 1\n'
            p.write_bytes(data); audit_file(p); self.assertEqual(p.read_bytes(), data)

    def test_cli_status_and_no_values(self):
        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / 'good.toml'; bad = Path(td) / 'bad.toml'
            good.write_text('x = 1', encoding='utf-8')
            bad.write_text('secret = "DONT-LEAK"\nsecret = "hidden"', encoding='utf-8')
            g = subprocess.run([sys.executable, str(ROOT / 'toml_config_audit.py'), str(good)], capture_output=True, text=True, errors='replace')
            b = subprocess.run([sys.executable, str(ROOT / 'toml_config_audit.py'), str(bad)], capture_output=True, text=True, errors='replace')
            self.assertEqual((g.returncode, b.returncode), (0, 1))
            self.assertNotIn('DONT-LEAK', b.stdout)

if __name__ == '__main__':
    unittest.main()
