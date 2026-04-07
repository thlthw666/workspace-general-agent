import subprocess
import unittest
from pathlib import Path

BACKUP_SCRIPT = Path('/root/.openclaw/scripts/openclaw-backup.sh')
RESTORE_SCRIPT = Path('/root/.openclaw/scripts/openclaw-restore.sh')


class OpenClawBackupScriptTests(unittest.TestCase):
    def test_backup_script_includes_manifest_generation_and_systemd_backup_targets(self):
        text = BACKUP_SCRIPT.read_text(encoding='utf-8')
        self.assertIn('backup-manifests', text)
        self.assertRegex(text, r'openclaw\*\.service|openclaw.*service')
        self.assertRegex(text, r'openclaw\*\.timer|openclaw.*timer')

    def test_restore_script_exists_and_has_valid_bash_syntax(self):
        self.assertTrue(RESTORE_SCRIPT.exists())
        completed = subprocess.run(['bash', '-n', str(RESTORE_SCRIPT)], capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, msg=completed.stderr)


if __name__ == '__main__':
    unittest.main()
