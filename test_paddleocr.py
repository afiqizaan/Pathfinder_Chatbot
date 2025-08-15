from paddleocr import PaddleOCR
from PIL import Image
from ocr_preprocessor import OCRPreprocessor
from langchain_community.chat_models import AzureChatOpenAI
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Load image
img_path = "July Newsletter - Speak Up.V2.jpg"
image = Image.open(img_path)

# Step 1: Preprocess image
pre = OCRPreprocessor()
processed_image = pre.preprocess_image(image)

# Step 2: Run OCR
ocr = PaddleOCR(use_angle_cls=True, lang='en')
ocr_result = ocr.ocr(processed_image)

# Step 3: Extract lines
text_lines = []
if isinstance(ocr_result, list) and len(ocr_result) > 0:
    if isinstance(ocr_result[0], dict) and "rec_texts" in ocr_result[0]:
        text_lines = ocr_result[0]["rec_texts"]
    elif isinstance(ocr_result[0], list):
        text_lines = [line[1][0] for line in ocr_result[0] if line and len(line) >= 2]

# Step 4: Combine and clean text
clean_text = "\n".join(pre.autocorrect(line) for line in text_lines)

# Step 5: Query Azure OpenAI to summarize the content
llm = AzureChatOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    api_key=os.environ["AZURE_OPENAI_API_KEY"]
)

# Prompt to extract relevant data
prompt = f"""
The following text was extracted from a compliance poster:

\"\"\"{clean_text}\"\"\"

Please extract and summarize the following in bullet points:
1. What types of misconduct can be reported?
2. How or where can they be reported?
3. Any important contact info or hotline?
4. Any company policies mentioned?
"""

# Step 6: Get and print LLM response
response = llm.invoke(prompt)
print("\n📋 Azure OpenAI Summary:")
print(response)