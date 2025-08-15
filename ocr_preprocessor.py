from PIL import Image, ImageFilter
import numpy as np
from difflib import get_close_matches

class OCRPreprocessor:
    def __init__(self):
        self.compliance_terms = [
            "confidentiality", "whistleblowing", "retaliation", "coercion", "harassment",
            "bribery", "corruption", "laundering", "authority", "misconduct", "unethical",
            "code", "policy", "fraud", "interest", "speak", "up", "conduct", "privacy"
        ]

    def preprocess_image(self, image: Image.Image) -> np.ndarray:
        image = image.convert("L")  # grayscale
        image = image.resize((image.width * 2, image.height * 2))  # upscale
        image = image.point(lambda x: 0 if x < 140 else 255, '1')  # threshold
        image = image.filter(ImageFilter.SHARPEN)  # enhance edges
        return np.array(image.convert("RGB"))  # ensure RGB for PaddleOCR

    def autocorrect(self, text: str) -> str:
        words = text.split()
        corrected = [
            get_close_matches(word.lower(), self.compliance_terms, n=1, cutoff=0.8)[0]
            if get_close_matches(word.lower(), self.compliance_terms, n=1, cutoff=0.8)
            else word
            for word in words
        ]
        return " ".join(corrected)

    def is_garbage(self, line: str) -> bool:
        return (
            sum(1 for c in line if c.isupper()) > len(line) * 0.6 and
            len(line) > 15 and
            not any(char.isdigit() for char in line)
        )
