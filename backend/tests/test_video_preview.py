import unittest
from unittest.mock import patch
from fastapi import HTTPException
from fastapi.testclient import TestClient
from main import app
import video_preview as video


class VideoPreviewTests(unittest.TestCase):
    def test_canonical_posts(self):
        cases = [
            (
                "https://youtu.be/abcdefghij1?t=4",
                "https://www.youtube.com/watch?v=abcdefghij1",
            ),
            (
                "https://www.youtube.com/shorts/abcdefghij1",
                "https://www.youtube.com/watch?v=abcdefghij1",
            ),
            (
                "https://www.instagram.com/reel/ABC123/?igsh=example",
                "https://www.instagram.com/reel/ABC123/",
            ),
            (
                "https://twitter.com/test/status/123456?s=1",
                "https://x.com/i/status/123456",
            ),
        ]
        for value, expected in cases:
            self.assertEqual(video.canonical(value)[1], expected)

    def test_invalid_links(self):
        for value in [
            "https://example.com",
            "https://youtube.com/",
            "https://instagram.com.example.org/reel/ABC123/",
            "https://user@instagram.com/p/ABC123/",
            "http://x.com/user/status/123456",
            "file:///unknown",
        ]:
            with self.assertRaises(HTTPException):
                video.canonical(value)

    @patch("video_preview.subprocess.run")
    def test_non_platform_stream(self, run):
        run.return_value.stdout = b'{"url":"https://example.com/movie.mp4"}'
        with self.assertRaises(ValueError):
            video.resolve("instagram", "https://www.instagram.com/reel/ABCDE/")

    @patch.dict("os.environ", {"TRUSTCHECK_VIDEO_LOCAL": "1"})
    @patch("video_preview.resolve")
    @patch("video_preview.retrieve")
    def test_same_origin_only(self, retrieve, resolve):
        client = TestClient(
            app, base_url="http://127.0.0.1:8108", client=("127.0.0.1", 1234)
        )
        endpoint = "/analyze/public-video"
        data = {"url": "https://www.instagram.com/p/ABC123/"}
        self.assertEqual(client.post(endpoint, data=data).status_code, 403)
        resolve.assert_not_called()
        retrieve.return_value = b"video"
        headers = {"Origin": "http://127.0.0.1:8108", "X-TrustCheck": "video"}
        response = client.post(endpoint, data=data, headers=headers)
        self.assertEqual(response.content, b"video")
        self.assertEqual(response.headers["cache-control"], "no-store")
        resolve.side_effect = ValueError("internal")
        error = client.post(endpoint, data=data, headers=headers)
        self.assertEqual(error.status_code, 422)
        self.assertNotIn("internal", error.text)
