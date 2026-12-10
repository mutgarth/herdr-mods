import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("media", ROOT / "mods/media-viewer/helper.py")
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)


class MediaTests(unittest.TestCase):
    def test_media_shelf_is_recent_deduplicated_and_hides_missing_files(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(media.os.environ, {"HERDR_APP_HOME": folder}):
            first = Path(folder) / "one.mp4"
            second = Path(folder) / "two.pdf"
            first.touch(); second.touch()
            media.remember(first, "Native test video")
            media.remember(second)
            media.remember(first)
            rows = media.recent_items()
            self.assertEqual([r["file"] for r in rows], [str(first.resolve()), str(second.resolve())])
            self.assertEqual(rows[0]["name"], "Native test video")
            first.unlink()
            self.assertEqual([r["file"] for r in media.recent_items()], [str(second.resolve())])

    def test_media_shelf_is_bounded_and_registration_does_not_launch_a_player(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(media.os.environ, {"HERDR_APP_HOME": folder}), patch.object(media, "app_command") as launch:
            for i in range(25):
                path = Path(folder) / (str(i) + ".mp4")
                path.touch()
                media.remember(path)
            self.assertEqual(len(media.recent_items()), 20)
            launch.assert_not_called()

    def test_paths_remain_data_in_player_command(self):
        path = Path('/tmp/a space; $(touch NEVER).MP4')
        with patch.object(media, "executable", return_value="/usr/local/bin/mpv"):
            args = media.player_args(path)
        self.assertEqual(args[-2:], ["--", str(path)])
        self.assertIn("--vo=kitty", args)
        self.assertIn("--pause", args)
        self.assertIn("--load-scripts=no", args)

    def test_audio_has_no_separate_video_window(self):
        with patch.object(media, "executable", return_value="mpv"):
            args = media.player_args(Path("/tmp/audio.WAV"))
        self.assertIn("--vo=null", args)
        self.assertIn("--vid=no", args)
        self.assertNotIn("--pause", args)

    def test_routes_and_preserves_space(self):
        with patch.object(media, "executable", return_value="mpv"), patch.object(media, "app_command") as command:
            media.open_file(Path("/tmp/a.wav"), "sp-local")
            args = command.call_args.args[1]
            self.assertEqual(args["space"], "sp-local")
            self.assertEqual(args["argv"][-1], "/tmp/a.wav")
            self.assertNotIn("mod", args)
            media.open_file(Path("/tmp/a.pdf"), "sp-local")
            self.assertEqual(command.call_args.args[1]["mod"], "media-viewer")

    def test_video_opens_quicktime_directly_without_a_terminal_player(self):
        path = Path('/tmp/clip one; $(literal).MP4')
        with patch.object(media, "call") as launch, patch.object(media, "app_command") as tab:
            result = media.open_file(path)
        launch.assert_called_once_with(["/usr/bin/open", "-a", "QuickTime Player", path])
        tab.assert_not_called()
        self.assertEqual(result["viewer"], "QuickTime Player")

    def test_reject_remote_space_urls_and_control_characters(self):
        with self.assertRaises(ValueError):
            media.open_file(Path("/tmp/video.mp4"), "remote/sp1")
        for value in ["https://example.com/video.mp4", "/tmp/line\nbreak", "/tmp/nul\0"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                media.local_file(value)

    def test_local_media_does_not_launch_on_the_selected_remote_machine(self):
        state = '{"spaces":[{"id":"remote/sp1","machine":"remote","active":true},{"id":"sp2","machine":null,"active":false}]}'
        with patch.object(media, "executable", return_value="herdr-app"), patch.object(media, "call", return_value=state):
            self.assertEqual(media.local_space(), "sp2")

    def test_text_preview_is_bounded_and_binary_is_not_text(self):
        with tempfile.TemporaryDirectory() as folder:
            text = Path(folder) / "file.txt"
            text.write_text("a" * (media.TEXT_LIMIT + 1))
            result = media.inspect(text)
            self.assertEqual(result["kind"], "text")
            self.assertLess(len(result["text"]), media.TEXT_LIMIT + 100)
            binary = Path(folder) / "data.bin"
            binary.write_bytes(b"abc\0def")
            self.assertNotIn("text", media.inspect(binary))

    def test_utf8_truncation_does_not_turn_text_into_binary(self):
        with tempfile.TemporaryDirectory() as folder:
            text = Path(folder) / "unicode.txt"
            text.write_text("a" * (media.TEXT_LIMIT - 1) + "ção")
            result = media.inspect(text)
            self.assertEqual(result["kind"], "text")
            self.assertIn("truncated", result["text"])

    def test_missing_files_and_directories_fail(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                media.local_file(folder)
            with self.assertRaises(FileNotFoundError):
                media.local_file(str(Path(folder) / "missing.mp4"))


if __name__ == "__main__":
    unittest.main()
