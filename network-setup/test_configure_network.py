import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import configure_network as setup


UUID = '06328f39-3b7e-44bb-bc9c-4ba9341ad10f'


class NetworkSetupTests(unittest.TestCase):
    def test_workstation_cannot_change_its_live_network(self):
        with patch.object(setup, 'on_pi', return_value=False), patch.object(setup, 'run') as run:
            with self.assertRaises(setup.SetupError):
                setup.configure_pi()
            run.assert_not_called()

    def test_live_filesystem_cannot_be_used_as_sd_card(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(setup.SetupError):
                setup.validate_sd_root(folder)
        with self.assertRaises(setup.SetupError):
            setup.validate_sd_root('/')

    def test_ssid_limits_count_utf8_bytes_and_reject_injection(self):
        for ssid in ('', 'x' * 33, 'é' * 17, 'name\n[connection]'):
            with self.subTest(ssid=ssid), self.assertRaises(setup.SetupError):
                setup.make_profile(ssid, 'test-password', False, UUID)

    def test_invalid_password_does_not_create_a_profile(self):
        for password in ('short', 'x' * 64, 'password\n[connection]', 'é' * 8):
            with self.subTest(password=password), self.assertRaises(setup.SetupError):
                setup.make_profile('Test', password, False, UUID)

    def test_private_file_preserves_existing_profiles_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            existing = directory / 'existing.nmconnection'
            existing.write_text('existing settings')
            destination = setup.save_profile(directory, 'test settings', UUID)
            self.assertEqual(stat.S_IMODE(destination.stat().st_mode), 0o600)
            self.assertEqual(destination.stat().st_uid, os.geteuid())
            self.assertEqual(existing.read_text(), 'existing settings')
            with self.assertRaises(FileExistsError):
                setup.save_profile(directory, 'replacement', UUID)
            self.assertEqual(destination.read_text(), 'test settings')

    def test_network_command_failure_does_not_echo_arguments(self):
        result = subprocess.CompletedProcess([], 1, '', 'private failure')
        with patch.object(setup.subprocess, 'run', return_value=result):
            with self.assertRaises(setup.SetupError) as caught:
                setup.run(['nmcli', 'private-argument'])
        self.assertNotIn('private', str(caught.exception))

    def test_pi_password_prompt_is_delegated_to_nmcli(self):
        answers = iter(['', '', 'MediBox test', 'n'])
        with patch.object(setup, 'on_pi', return_value=True), \
                patch.object(setup.shutil, 'which', return_value='/usr/bin/nmcli'), \
                patch.object(setup, 'run') as run, \
                patch.dict(os.environ, {}, clear=True), \
                patch('builtins.input', side_effect=lambda _: next(answers)):
            setup.configure_pi()
        calls = [call.args[0] for call in run.call_args_list]
        connect = next(command for command in calls if 'connect' in command)
        self.assertIn('--ask', connect)
        self.assertNotIn('password', connect)
        self.assertFalse(any('MOVE' in command for command in calls))

    @unittest.skipUnless(shutil.which('nmcli'), 'nmcli is unavailable')
    def test_profiles_are_accepted_by_real_offline_networkmanager_parser(self):
        # --offline only parses keyfiles; it never contacts the network service.
        for ssid, password in [(' MediBox; \\ test ', ' test\\password; '), ('Café', 'a' * 64)]:
            with self.subTest(ssid=ssid):
                profile = setup.make_profile(ssid, password, True, UUID)
                result = subprocess.run(
                    ['nmcli', '--offline', 'connection', 'modify', 'connection.autoconnect', 'true'],
                    input=profile, capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('hidden=true', result.stdout)
                self.assertIn(UUID, result.stdout)


if __name__ == '__main__':
    unittest.main()
