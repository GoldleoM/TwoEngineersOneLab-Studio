"""Exercise the local MP4 checker without channel credentials or uploads."""
import io
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import reel_check


def atom(name, data):
    return struct.pack('>I4s', 8 + len(data), name) + data


class ReelCheck(TestCase):
    def test_edit_list_must_be_in_track(self):
        elst = atom(b'elst', b'')
        path = (b'moov', b'trak', b'edts', b'elst')
        sample = atom(b'mdat', elst)
        self.assertNotIn(path, list(reel_check.boxes(io.BytesIO(sample), 0, len(sample))))
        sample += atom(b'moov', atom(b'trak', atom(b'edts', elst)))
        self.assertIn(path, list(reel_check.boxes(io.BytesIO(sample), 0, len(sample))))

    def test_truncated_header(self):
        with self.assertRaises(ValueError):
            list(reel_check.boxes(io.BytesIO(b'bad'), 0, 3))

    @patch('builtins.print')
    def test_local_copy_preserves_original_and_refuses_overwrite(self, _):
        with TemporaryDirectory() as temp:
            source = Path(temp) / 'input file.mp4'
            dest = Path(temp) / 'output.mp4'
            subprocess.run([reel_check.imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-v', 'error',
                            '-f', 'lavfi', '-i', 'color=size=180x320:rate=30',
                            '-f', 'lavfi', '-i', 'anullsrc', '-t', '0.5',
                            '-c:v', 'libx264', '-c:a', 'aac', '-use_editlist', '1', str(source)],
                           check=True)
            original = source.read_bytes()
            self.assertTrue(reel_check.report(source)['edit_list'])
            reel_check.inspect(source, dest)
            result = reel_check.report(dest)
            self.assertFalse(result['edit_list'])
            self.assertTrue(result['moov_first'])
            self.assertEqual((result['width'], result['height']), (1080, 1920))
            with self.assertRaisesRegex(ValueError, 'new .mp4'):
                reel_check.inspect(source, dest)
            self.assertEqual(source.read_bytes(), original)
