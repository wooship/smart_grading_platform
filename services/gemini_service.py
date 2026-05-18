import os
import json
import logging
import base64
from PIL import Image
import io
from config import GOOGLE_API_KEYS, GEMINI_MODEL_NAME, GEMINI_TEMPERATURE, GEMINI_MAX_TOKENS
from utils.network import setup_proxy, with_retry, configure_network_settings

# 尝试导入新的google.genai包，如果失败则使用模拟模式
try:
    import google.genai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("警告: google.genai 包未安装，将使用模拟模式")
    print("安装命令: pip install google-genai")

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self):
        self.models = []
        self.current_key_index = 0
        # 初始化网络配置
        try:
            setup_proxy()  # 自动从环境变量配置代理
            configure_network_settings(timeout=60)  # 设置更长的超时时间（60秒）
        except Exception as e:
            logger.warning(f"网络配置初始化失败: {e}")
        self.initialize_models()
    
    @with_retry(max_retries=2, delay=5)  # 初始化重试2次，延迟5秒
    def initialize_models(self):
        """初始化Gemini模型（支持多个API密钥负载均衡）"""
        try:
            if not GOOGLE_API_KEYS:
                raise ValueError("没有可用的Google API密钥")
            
            if not GEMINI_AVAILABLE:
                raise ImportError("google.genai 包未安装，无法使用真实Gemini API")
            
            self.models = []
            for api_key in GOOGLE_API_KEYS:
                # 使用新的google.genai API
                client = genai.Client(api_key=api_key)
                self.models.append(client)
            
            logger.info(f"Gemini模型初始化成功，共 {len(self.models)} 个API密钥")
        except Exception as e:
            logger.error(f"Gemini模型初始化失败: {e}")
            # 如果初始化失败，使用模拟模式
            self.models = []
            print(f"Gemini API初始化失败，将使用模拟模式: {e}")
    
    def get_next_model(self):
        """获取下一个模型（负载均衡）"""
        if not self.models:
            raise ValueError("没有可用的模型")
        
        model = self.models[self.current_key_index]
        self.current_key_index = (self.current_key_index + 1) % len(self.models)
        return model

    @with_retry(max_retries=3, delay=3)  # 图像处理重试3次，延迟3秒
    def split_exam_image(self, image_input, output_dir, exam_id):
        """
        Analyzes an exam page, identifies question regions, crops them, and saves them.
        image_input: PIL Image or path
        output_dir: Directory to save cropped images
        exam_id: ID of the exam for file naming
        
        Returns: List of dicts {
            'question_number': int, 
            'student_answer_image_path': str, 
            'student_answer_text': None, # Placeholder for text
            'score': None, 
            'comments': None, 
            'confidence': None
        }
        """
        # 如果没有可用的Gemini模型，抛出异常
        if not self.models:
            raise RuntimeError("Gemini模型未初始化或不可用")
        
        prompt = """
        Analyze this image of an exam answer sheet. 
        Your task is to identify and segment EVERY individual question area.
        
        **Important Instructions**:
        1.  **Multiple Choice Questions**: These are often in a grid or table (e.g., questions 1, 3, 7, 9...). You must create a separate bounding box for EACH individual question in the grid (e.g., Question 1 should have its own box containing its options and the student's marking).
        2.  **Handwritten Questions**: Identify the area containing the question number, the prompt, and the student's handwritten response.
        3.  **Completeness**: Ensure NO questions are missed. Look for question numbers sequentially (1, 2, 3, 4, 5...). If a question is present but small (like a single line for Q5), it still must still be segmented.
        4.  **Bounding Box**: The "box_2d" [ymin, xmin, ymax, xmax] must precisely enclose the question number and the entire answer area (including any student markings/handwriting).
        
        Return a **pure JSON list** of objects:
        [
            {"question_number": 1, "box_2d": [ymin, xmin, ymax, xmax]},
            ...
        ]
        """
        
        try:
            # We need to load image if it's a path
            if isinstance(image_input, str):
                img = Image.open(image_input)
            else:
                img = image_input

            client = self.get_next_model()
            
            # 将图片转换为base64
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG")
            img_base64 = base64.b64encode(buffered.getvalue()).decode()
            
            # 使用新的API调用
            response = client.models.generate_content(
                model=GEMINI_MODEL_NAME,
                contents=[
                    {
                        "role": "user",
                        "parts": [
                            {"text": prompt},
                            {
                                "inline_data": {
                                    "mime_type": "image/jpeg",
                                    "data": img_base64
                                }
                            }
                        ]
                    }
                ],
                config={
                    "temperature": GEMINI_TEMPERATURE,
                    "max_output_tokens": GEMINI_MAX_TOKENS
                }
            )
            
            # 解析响应
            response_text = response.text
            
            # Parse JSON
            try:
                split_results = json.loads(response_text)
            except json.JSONDecodeError:
                # Fallback extraction
                split_results = self._extract_json(response_text)
            
            if not split_results:
                logger.warning("No questions detected or JSON parse failed.")
                return []
                
            structured_results = []
            width, height = img.size
            
            # Ensure output directory exists
            os.makedirs(output_dir, exist_ok=True)
            
            for item in split_results:
                try:
                    q_num = item.get('question_number', 0)
                    box = item.get('box_2d') # [ymin, xmin, ymax, xmax]
                    
                    if not box or len(box) != 4:
                        continue
                        
                    ymin, xmin, ymax, xmax = box
                    left = xmin / 1000 * width
                    top = ymin / 1000 * height
                    right = xmax / 1000 * width
                    bottom = ymax / 1000 * height
                    
                    # Ensure valid crop box
                    if left >= right or top >= bottom:
                        continue
                        
                    crop = img.crop((left, top, right, bottom))
                    
                    crop_filename = f"exam_{exam_id}_q_{q_num}.jpg"
                    crop_path = os.path.join(output_dir, crop_filename)
                    crop.save(crop_path)
                    
                    # The user requested specific keys in the JSON structure
                    structured_results.append({
                        "question_number": q_num,
                        "image_path": crop_path,
                        "score": None,
                        "comments": None,
                        "confidence": None
                    })
                    
                except Exception as e:
                    logger.error(f"Error processing split item {item}: {e}")
            
            # Sort results by question number to ensure logical order
            structured_results.sort(key=lambda x: x['question_number'])
            
            return structured_results
                
        except Exception as e:
            logger.error(f"Error in split_exam_image: {e}")
            raise e

    @with_retry(max_retries=3, delay=2)  # 评分重试3次，延迟2秒
    def grade_question(self, question_image, standard_answer, rubric, max_score):
        """
        Grades a single question image.
        """
        
        prompt = f"""
        You are an expert teacher and grader.
        
        Task: Grade the student's answer in the provided image.
        
        Context:
        - Standard Answer: {standard_answer}
        - Grading Criteria/Rubric: {rubric}
        - Maximum Score: {max_score}
        
        Instructions:
        1. Transcribe the student's handwritten or printed answer from the image.
        2. Compare it carefully with the Standard Answer and Rubric.
        3. Assign a score between 0 and {max_score}.
        4. Provide constructive feedback explaining the score in Chinese (简体中文). The feedback must be helpful and specific.
        5. Assess your confidence in this grading (0.0 to 1.0). 
           - **CRITICAL**: Be extremely conservative with confidence scores.
           - **Objective Questions (MCQ, Math)**: High confidence (>0.9) is acceptable if the answer is clear.
           - **Subjective/Open-ended Questions**: Confidence should generally stay below 0.9. Only assign >0.9 if the answer matches the key almost verbatim or is undeniably perfect.
           - **Handwriting**: If handwriting is even slightly ambiguous, drop confidence to <0.8.
        
        Return JSON format:
        {{
            "student_answer_text": "transcription here",
            "score": float,
            "feedback": "string (in Chinese)",
            "confidence": float (0.0-1.0)
        }}
        """
        
        try:
            if isinstance(question_image, str):
                img = Image.open(question_image)
            else:
                img = question_image
            
            client = self.get_next_model()
            
            # 将图片转换为base64
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG")
            img_base64 = base64.b64encode(buffered.getvalue()).decode()
            
            # 使用新的API调用
            response = client.models.generate_content(
                model=GEMINI_MODEL_NAME,
                contents=[
                    {
                        "role": "user",
                        "parts": [
                            {"text": prompt},
                            {
                                "inline_data": {
                                    "mime_type": "image/jpeg",
                                    "data": img_base64
                                }
                            }
                        ]
                    }
                ],
                config={
                    "temperature": GEMINI_TEMPERATURE,
                    "max_output_tokens": GEMINI_MAX_TOKENS
                }
            )
            
            # 解析响应
            response_text = response.text
            
            try:
                result = json.loads(response_text)
                return result
            except json.JSONDecodeError:
                return self._extract_json(response_text)

        except Exception as e:
            logger.error(f"Error in grade_question: {e}")
            raise e

    @with_retry(max_retries=2, delay=2)
    def generate_report(self, exam_results):
        """
        Generates a final report string based on all results.
        """
        prompt = f"""
        Generate a comprehensive grading report based on the following results:
        {json.dumps(exam_results, indent=2)}
        
        The report should include:
        1. Overall Summary (Total Score, Average Confidence).
        2. Key Strengths (Questions answered well).
        3. Areas for Improvement (Questions with low scores).
        4. Specific advice for the student.
        
        Return the report as a JSON object with a "html_content" field containing formatted HTML for display.
        """
        
        try:
            model = self.get_next_model()
            response = model.generate_content(prompt)
            try:
                result = json.loads(response.text)
                return result.get("html_content", response.text)
            except Exception:
                return response.text
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            return "<p>Error generating report.</p>"

    @with_retry(max_retries=3, delay=2)
    def extract_answer_key(self, file_path, expected_question_numbers=None):
        """
        Extracts standard answers from a PDF or text file.
        
        Args:
            file_path: Path to the answer key file (PDF, TXT, etc.)
            expected_question_numbers: Optional list of integers or a single integer representing question numbers to specifically extract.
            
        Returns:
            List of dicts: [{'question_number': int, 'standard_answer': str, 'max_score': float (optional)}]
        """
        # Add a guard clause to handle invalid file_path input
        if not file_path or not isinstance(file_path, str):
            logger.warning(f"Invalid or missing file_path provided to extract_answer_key: {file_path}. Returning empty list.")
            return []

        if not self.models:
            logger.warning("No Gemini models available for answer extraction.")
            return []

        # Ensure expected_question_numbers is a list if provided as a single int
        if expected_question_numbers is not None and isinstance(expected_question_numbers, int):
            expected_question_numbers = [expected_question_numbers]

        prompt = """
        Analyze the provided answer key document and extract the standard answer and maximum score for each question.
        
        **Instructions**:
        - **Standard Answer**:
            1. **Remove Special Characters**: Delete symbols like ①, ②, ●, ※, or any decorative numbering and bullet points.
            2. **JSON Safety**: Do NOT use unescaped double quotes (") inside the standard_answer string. Use single quotes or escape them if necessary. Ensure the text does not contain characters that could corrupt the JSON structure.
            3. **Simplify & Condense**: Provide a highly condensed version of the answer. Retain only the essential keywords and core points required for grading. Remove conversational filler and redundant explanations.
            4. **Combine Parts**: If a question has multiple sub-parts, merge them into one concise paragraph.
        - **Max Score**: Identify the maximum points (e.g., "(2分)" -> 2.0).
        - **Question Number**: Must be a valid integer.
        """
        
        if expected_question_numbers:
            prompt += f"\n- Focus ONLY on extracting these specific question numbers: {expected_question_numbers}. Skip all other questions."

        # Define the schema for the response
        response_schema = {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "question_number": {"type": "INTEGER"},
                    "standard_answer": {"type": "STRING"},
                    "max_score": {"type": "NUMBER"}
                },
                "required": ["question_number", "standard_answer", "max_score"]
            }
        }
        
        client = self.get_next_model()
        
        # For answer extraction, we prefer sending the binary directly to let Gemini's 
        # native PDF understanding handle it, which is often more robust than pre-extracted text.
        if file_path.lower().endswith('.pdf'):
            logger.info(f"Sending PDF binary directly to Gemini: {file_path}")
            with open(file_path, "rb") as f:
                file_content = f.read()
            contents = [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": "application/pdf",
                                "data": base64.b64encode(file_content).decode('utf-8')
                            }
                        }
                    ]
                }
            ]
        else:
            mime_type = "image/jpeg" if file_path.lower().endswith(('.jpg', '.jpeg', '.png')) else "text/plain"
            with open(file_path, "rb") as f:
                file_content = f.read()
            contents = [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": base64.b64encode(file_content).decode('utf-8')
                            }
                        }
                    ]
                }
            ]
        
        response = client.models.generate_content(
            model=GEMINI_MODEL_NAME,
            contents=contents,
            config={
                "temperature": GEMINI_TEMPERATURE,
                "max_output_tokens": GEMINI_MAX_TOKENS,
                "response_mime_type": "application/json",
                "response_schema": response_schema
            }
        )
        
        response_text = response.text
        
        try:
            answers = json.loads(response_text)
            
            # Deduplicate by question_number, keeping the last (often more complete) one
            unique_answers = {}
            for a in answers:
                q_num = a.get('question_number')
                if q_num:
                    unique_answers[q_num] = a
            
            final_answers = list(unique_answers.values())
            final_answers.sort(key=lambda x: x['question_number'])
            
            if expected_question_numbers:
                final_answers = [a for a in final_answers if a.get('question_number') in expected_question_numbers]
            return final_answers
        except json.JSONDecodeError as json_err:
            logger.error(f"JSON Decode Error with schema: {json_err}. Raw: {response_text}")
            raise # Re-raise to trigger retry

    def _extract_json(self, text):
        # ... (reuse the extraction logic from example if needed, or simple implementation)
        text = text.strip()
        if text.startswith('```json'):
            text = text[7:]
        if text.endswith('```'):
            text = text[:-3]
        return json.loads(text)

