"""Regression tests for local audio reference duration badges."""
import tempfile
import unittest
import subprocess
from pathlib import Path
from unittest.mock import patch
from continuation import ffmpeg
from reference_thumbnails import reference_key, read_audio_reference, duration_label


class AudioReferenceDurationTests(unittest.TestCase):
    def test_real_audio_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            for ext, codec, tolerance in [('wav', 'pcm_s16le', 0.01), ('mp3', 'libmp3lame', 0.1), ('m4a', 'aac', 0.1), ('aac', 'aac', 0.4), ('ogg', 'libvorbis', 0.1)]:
                with self.subTest(ext=ext):
                    path = Path(tmp) / ('audio with spaces.' + ext)
                    subprocess.run([ffmpeg(), '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=44100', '-t', '12.35', '-c:a', codec, str(path)], check=True, timeout=15)
                    original = path.read_bytes()
                    image, duration = read_audio_reference(reference_key(path))
                    self.assertEqual(image, b'')
                    self.assertIsNotNone(duration)
                    self.assertAlmostEqual(duration, 12.35, delta=tolerance)
                    self.assertTrue(duration_label(duration).endswith('s'))
                    self.assertEqual(path.read_bytes(), original)

    def test_corrupt_missing_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.wav'
            path.write_bytes(b'not a media file')
            self.assertEqual(read_audio_reference(reference_key(path)), (b'', None))
            path.unlink()
            self.assertEqual(read_audio_reference((str(path), 0, 0)), (b'', None))

    def test_timeout_with_partial_metadata(self):
        stderr = b'Duration: 00:00:39.71, start: 0.0\n Stream #0:0: Audio: aac\n'
        with patch('reference_thumbnails.subprocess.run', side_effect=subprocess.TimeoutExpired('ffmpeg', 12, stderr=stderr)):
            self.assertEqual(read_audio_reference(('fake.m4a', 0, 0)), (b'', 39.71))

    def test_unknown_length(self):
        result = subprocess.CompletedProcess([], 1, b'', b'Duration: N/A\n Stream #0:0: Audio: aac\n')
        with patch('reference_thumbnails.subprocess.run', return_value=result):
            self.assertEqual(read_audio_reference(('fake.aac', 0, 0)), (b'', None))
            self.assertEqual(duration_label(None), '— s')

if __name__ == '__main__':
    unittest.main()
