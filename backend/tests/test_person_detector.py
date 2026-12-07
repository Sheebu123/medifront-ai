import pathlib
import unittest
from app.vision.person_detector import detect_persons

class TestPersonDetector(unittest.TestCase):
    def test_detect_on_placeholder(self):
        # Path to a sample image included in the repo
        img_path = pathlib.Path(__file__).parents[2] / "frontend" / "public" / "placeholder-user.jpg"
        self.assertTrue(img_path.is_file(), f"Placeholder image not found: {img_path}")
        detections = detect_persons(str(img_path))
        # Should return a list (could be empty if detection fails, but still a list)
        self.assertIsInstance(detections, list)
        # If any detections, ensure required keys exist
        if detections:
            for d in detections:
                self.assertIn("label", d)
                self.assertEqual(d["label"], "person")
                self.assertIn("confidence", d)
                self.assertIn("box_xyxy", d)

if __name__ == "__main__":
    unittest.main()
